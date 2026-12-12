//! The community reads as the `social/v1` profile's documents (cli-common
//! DESIGN.md §1.8): the signed-in account, its gallery posts, a post's
//! comments and what waits for an answer, in the shapes every social
//! platform's CLI emits, so one reader takes them all.
//!
//! Ids are strings, and a count Divoom does not send is `None` (`null`),
//! never 0. Divoom reports no saves.

use crate::community::{self as cm, num};
use pk_cli_core::{CliError, RangeArgs};
use pk_cli_social::{
    self as social, Account, Comment, FailedPost, Paged, Post, PostCounts, Unanswered,
};
use serde_json::{json, Value};

pub const PLATFORM: &str = social::platform::DIVOOM;

/// A count as Divoom sent it, or `None` when the field is missing.
fn count(v: &Value) -> Option<u64> {
    num(v).and_then(|n| u64::try_from(n).ok())
}

fn some_text(v: &Value) -> Option<String> {
    Some(cm::text(v)).filter(|t| !t.is_empty())
}

/// The account's posts in one `GetMyUploadListV3` page, newest first.
pub fn posts(v: &Value) -> Result<Vec<Post>, CliError> {
    const C: &str = "GetMyUploadListV3";
    cm::list(v, "FileList", C)?
        .iter()
        .map(|p| Ok(post(p, cm::id(p, "GalleryId", C)?)))
        .collect()
}

/// One post of the account's from `Cloud/GalleryInfo`, which answers the
/// upload list's fields without the `GalleryId`. `None` when the post is
/// someone else's or deleted.
pub fn gallery_post(v: &Value, me: i64, gallery_id: i64) -> Result<Option<Post>, CliError> {
    let owner = cm::id(v, "UserId", "Cloud/GalleryInfo")?;
    if owner != me || num(&v["IsDel"]).is_some_and(|d| d != 0) {
        return Ok(None);
    }
    Ok(Some(post(v, gallery_id)))
}

/// A post as the upload list and `Cloud/GalleryInfo` both give it.
fn post(p: &Value, gallery_id: i64) -> Post {
    let mut post = Post::new(PLATFORM, gallery_id.to_string());
    post.published_at = cm::date(&p["Date"]);
    post.kind = Some(social::kind::ANIMATION.into());
    post.title = some_text(&p["FileName"]);
    post.caption = some_text(&p["Content"]);
    post.visibility = Some(
        if num(&p["PrivateFlag"]) == Some(1) {
            "private"
        } else {
            "public"
        }
        .into(),
    );
    post.labels = p["FileTagArray"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(|t| t.as_str())
        .filter(|t| !t.is_empty())
        .map(str::to_string)
        .collect();
    post.counts = PostCounts {
        views: count(&p["WatchCnt"]),
        likes: count(&p["LikeCnt"]),
        comments: count(&p["CommentCnt"]),
        shares: count(&p["ShareCnt"]),
        saves: None,
    };
    post
}

/// Whether a post published at `at` (RFC 3339) falls within `--since` and
/// `--until`, compared by its day in UTC. A post with no time is outside
/// any range.
pub fn in_range(at: Option<&str>, range: &RangeArgs) -> bool {
    if range.since.is_none() && range.until.is_none() {
        return true;
    }
    let Some(day) = at.and_then(|t| t.get(..10)) else {
        return false;
    };
    range.since.as_deref().is_none_or(|s| day >= s)
        && range.until.as_deref().is_none_or(|u| day <= u)
}

/// How many posts `posts list` needs read: `--limit` alone stops the read
/// early; with a date range every post is read, since any page may match.
pub fn posts_needed(range: &RangeArgs) -> Option<usize> {
    if range.since.is_some() || range.until.is_some() {
        None
    } else {
        range.limit.map(|l| l as usize)
    }
}

/// The `post-list/v1` page of `posts list`: the posts read (newest first,
/// `cut` when the list stopped at 1000) within the range, at most
/// `--limit`. `total` is given only when every post was read, so the
/// count is known.
pub fn post_page(mut posts: Vec<Post>, cut: bool, range: &RangeArgs) -> Paged<Post> {
    let enough = posts_needed(range);
    posts.retain(|p| in_range(p.published_at.as_deref(), range));
    let matching = posts.len();
    if let Some(l) = range.limit {
        posts.truncate(l as usize);
    }
    let mut page = Paged::new("post", posts);
    if cut {
        page.warn("short-read", "only the first 1000 posts are read");
    } else if enough.is_none_or(|e| matching < e) {
        // A read stopped by `--limit` may have left posts unread.
        page.total = Some(matching as u64);
    }
    page
}

/// One comment or reply of a `Comment/GetCommentListV3` answer.
fn comment(c: &Value, me: i64, post_id: &str) -> Result<Comment, CliError> {
    const C: &str = "Comment/GetCommentListV3";
    let user_id = cm::id(c, "UserId", C)?;
    let mut out = Comment::new(
        PLATFORM,
        post_id,
        cm::id(c, "CommentId", C)?.to_string(),
        cm::text(&c["NickName"]),
        cm::text(&c["Comment"]),
    );
    out.author_id = Some(user_id.to_string());
    out.created_at = cm::date(&c["Date"]);
    out.likes = count(&c["LikeCnt"]);
    out.yours = user_id == me;
    // `IsLike` is the account's own like, on anyone's post; `AuthorLike` is
    // the post's author's.
    out.we_liked = num(&c["IsLike"]).map(|l| l == 1);
    if let Some(to) = some_text(&c["AckUserNickName"]) {
        out.extra.insert("to".into(), json!(to));
    }
    Ok(out)
}

/// A post's comments from `Comment/GetCommentListV3`: each thread with its
/// replies oldest first, `replies_cut` where Divoom counts more replies
/// (`SubNum`) than it sent, and `answered` / `our_reply` filled in. `me` is
/// the signed-in account. The order and the cut come from
/// `community::thread`, so this and the older documents read a thread the
/// same way.
pub fn thread(v: &Value, me: i64, post_id: i64) -> Result<Vec<Comment>, CliError> {
    const C: &str = "Comment/GetCommentListV3";
    let post_id = post_id.to_string();
    let read = cm::thread(v, me)?;
    cm::list(v, "CommentList", C)?
        .iter()
        .zip(read)
        .map(|(c, t)| {
            let mut root = comment(c, me, &post_id)?;
            let mut replies = c["CommentChildList"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|r| comment(r, me, &post_id))
                .collect::<Result<Vec<_>, CliError>>()?;
            let place = |r: &Comment| {
                t.replies
                    .iter()
                    .position(|o| o.comment_id.to_string() == r.comment_id)
            };
            replies.sort_by_key(place);
            root.replies_cut = t.replies_cut;
            root.replies = replies;
            social::mark_answered(&mut root);
            Ok(root)
        })
        .collect()
}

/// The signed-in account (`account/v1`) from `GetSomeoneInfoV2` on itself.
/// `posts` is how many uploads it has, when every one was counted.
pub fn account(me: i64, info: &Value, posts: Option<u64>) -> Account {
    let mut a = Account::new(PLATFORM, me.to_string(), cm::text(&info["NickName"]));
    a.url = some_text(&info["WebUrl"]);
    a.followers = count(&info["FansCnt"]);
    a.following = count(&info["FollowCnt"]);
    a.posts = posts;
    if let Some(likes) = count(&info["LikeCnt"]) {
        a.extra.insert("likes".into(), json!(likes));
    }
    a
}

/// What waits for an answer across the posts (`comment-unanswered/v1`):
/// per thread, the last comment by someone else after our last reply. Only
/// posts with comments are read. A post whose comments cannot be read is
/// listed in `failed_posts` and the others are still checked; the error
/// beside the document says so. An expired session ends it at once, since
/// every post would fail the same way.
pub fn unanswered_report(
    posts: &[Post],
    posts_cut: bool,
    thread: impl Fn(i64) -> Result<(Vec<Comment>, bool), CliError>,
) -> Result<(Unanswered, Option<CliError>), CliError> {
    let mut doc = Unanswered {
        truncated: posts_cut,
        ..Unanswered::default()
    };
    for p in posts.iter().filter(|p| p.counts.comments != Some(0)) {
        let Ok(gallery_id) = p.id.parse::<i64>() else {
            continue;
        };
        let (threads, cut) = match thread(gallery_id) {
            Ok(t) => t,
            Err(e) if e.is_auth() => return Err(e),
            Err(e) => {
                doc.failed_posts.push(FailedPost {
                    post_id: p.id.clone(),
                    error: e.message().to_string(),
                });
                continue;
            }
        };
        doc.posts_checked += 1;
        if cut {
            doc.cut_posts.push(p.id.clone());
            doc.truncated = true;
        }
        for t in &threads {
            if let Some(c) = social::unanswered(t) {
                doc.unanswered.push(social::Waiting::new(p, t, c));
            }
        }
    }
    let error = (!doc.failed_posts.is_empty()).then(|| {
        let ids: Vec<&str> = doc
            .failed_posts
            .iter()
            .map(|f| f.post_id.as_str())
            .collect();
        CliError::Upstream(format!(
            "the comments of post {} could not be read; the other posts are listed",
            ids.join(", ")
        ))
    });
    Ok((doc, error))
}

/// A gallery id given on the command line: a positive number.
pub fn gallery_id(arg: &str, what: &str) -> Result<i64, CliError> {
    arg.trim()
        .parse::<i64>()
        .ok()
        .filter(|n| *n > 0)
        .ok_or_else(|| {
            CliError::Usage(format!(
                "a {what} id is a positive number, not \"{}\"",
                cm::one_line(arg, 40)
            ))
        })
}

#[cfg(test)]
mod tests {
    use super::*;
    use pk_cli_social::{Document, Paged};

    const OWNER: i64 = 100000003;

    fn fixture(name: &str) -> Value {
        let path = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap()
    }

    #[test]
    fn we_liked_is_our_like_and_not_the_post_authors() {
        for ours in [0, 1] {
            let mut v = fixture("community-comments.json");
            for c in v["CommentList"].as_array_mut().unwrap() {
                c["IsLike"] = json!(ours);
                c["AuthorLike"] = json!(1 - ours);
                for r in c["CommentChildList"].as_array_mut().unwrap() {
                    r["IsLike"] = json!(ours);
                    r["AuthorLike"] = json!(1 - ours);
                }
            }
            let t = thread(&v, OWNER, 900001).unwrap();
            assert!(t.iter().any(|c| !c.replies.is_empty()));
            for c in t.iter().flat_map(|c| std::iter::once(c).chain(&c.replies)) {
                assert_eq!(c.we_liked, Some(ours == 1), "{}", c.text);
            }
        }
    }

    #[test]
    fn posts_carry_every_count_divoom_sends_and_null_for_saves() {
        let posts = posts(&fixture("community-uploads.json")).unwrap();
        let p = &posts[0];
        assert_eq!((p.platform.as_str(), p.id.as_str()), ("divoom", "900001"));
        assert_eq!(p.counts.views, Some(240));
        assert_eq!(p.counts.likes, Some(12));
        assert_eq!(p.counts.comments, Some(6));
        assert_eq!(
            p.counts.shares,
            Some(0),
            "Divoom reports shares: a zero is a zero"
        );
        assert_eq!(p.counts.saves, None);
        assert_eq!(p.labels, vec!["pixelart"]);
        assert_eq!(p.kind.as_deref(), Some("animation"));
        assert_eq!(posts[1].visibility.as_deref(), Some("private"));
        let v = serde_json::to_value(Paged::new("post", posts)).unwrap();
        assert_eq!(v["schema"], "post-list/v1");
        assert!(v["items"][0]["saves"].is_null());
        assert!(
            v["items"][0].get("url").is_none(),
            "Divoom gives a post no address"
        );
    }

    #[test]
    fn a_missing_count_is_null_not_zero() {
        let mut v = fixture("community-uploads.json");
        v["FileList"][0].as_object_mut().unwrap().remove("ShareCnt");
        assert_eq!(posts(&v).unwrap()[0].counts.shares, None);
    }

    #[test]
    fn threads_say_what_is_answered() {
        let t = thread(&fixture("community-comments.json"), OWNER, 900001).unwrap();
        let by_id = |id: &str| t.iter().find(|c| c.comment_id == id).unwrap();
        // 201: answered by our 211.
        let answered = by_id("201");
        assert_eq!(answered.answered, Some(true));
        assert_eq!(answered.our_reply.as_ref().unwrap().comment_id, "211");
        assert_eq!(answered.post_id, "900001");
        assert_eq!(answered.author_id.as_deref(), Some("100000011"));
        assert!(answered.replies[0].yours);
        // 202: nobody answered.
        assert_eq!(by_id("202").answered, Some(false));
        // 203: our reply, then a follow-up waiting.
        let follow_up = by_id("203");
        assert_eq!(follow_up.answered, Some(true));
        assert_eq!(follow_up.replies[1].answered, Some(false));
        // 204: our own comment.
        assert!(by_id("204").yours);
        assert_eq!(by_id("204").answered, None);
    }

    #[test]
    fn a_thread_divoom_cut_short_is_not_called_unanswered() {
        let mut v = fixture("community-comments.json");
        v["CommentList"][1]["SubNum"] = json!(3);
        let t = thread(&v, OWNER, 900001).unwrap();
        assert!(t[1].replies_cut);
        assert_eq!(t[1].answered, None);
    }

    #[test]
    fn what_waits_matches_the_old_report() {
        let fixture_posts = posts(&fixture("community-uploads.json")).unwrap();
        let comments = fixture("community-comments.json");
        let (doc, error) = unanswered_report(&fixture_posts, false, |g| {
            Ok((thread(&comments, OWNER, g).unwrap(), false))
        })
        .unwrap();
        assert!(error.is_none());
        let old_posts = cm::posts(&fixture("community-uploads.json")).unwrap();
        let old_thread = cm::thread(&comments, OWNER).unwrap();
        let (old, _) =
            cm::unanswered_report(&old_posts, false, |_| Ok((old_thread.clone(), false))).unwrap();
        let ids = |rows: Vec<(String, String)>| rows;
        assert_eq!(
            ids(doc
                .unanswered
                .iter()
                .map(|w| (w.post_id.clone(), w.comment_id.clone()))
                .collect()),
            old["unanswered"]
                .as_array()
                .unwrap()
                .iter()
                .map(|r| (r["gallery_id"].to_string(), r["comment_id"].to_string()))
                .collect::<Vec<_>>()
        );
        assert_eq!(doc.posts_checked, 1, "only the post with comments is read");
        let v = serde_json::to_value(&doc).unwrap();
        assert_eq!(v["schema"], "comment-unanswered/v1");
        assert_eq!(v["unanswered"][0]["post"], "Dummy Scene");
    }

    /// The comments that wait, as each report finds them in one thread.
    fn both_waiting(comments: &Value) -> (Vec<String>, Vec<String>) {
        let new = thread(comments, OWNER, 900001)
            .unwrap()
            .iter()
            .filter_map(social::unanswered)
            .map(|c| c.comment_id.clone())
            .collect();
        let old = cm::unanswered(900001, &cm::thread(comments, OWNER).unwrap())
            .iter()
            .map(|p| p.comment_id.to_string())
            .collect();
        (new, old)
    }

    #[test]
    fn both_reports_agree_however_divoom_orders_or_cuts_a_thread() {
        let base = fixture("community-comments.json");
        let (new, old) = both_waiting(&base);
        assert_eq!(new, old);
        // Replies sent newest first are read oldest first by both.
        let mut reversed = base.clone();
        for c in reversed["CommentList"].as_array_mut().unwrap() {
            if let Some(r) = c["CommentChildList"].as_array_mut() {
                r.reverse();
            }
        }
        assert_eq!(both_waiting(&reversed), (new.clone(), old));
        let t = thread(&reversed, OWNER, 900001).unwrap();
        assert_eq!(
            t[2].replies
                .iter()
                .map(|r| r.comment_id.as_str())
                .collect::<Vec<_>>(),
            ["213", "214"]
        );
        // Same-time replies go by id in both.
        let mut same_time = base.clone();
        for r in same_time["CommentList"][2]["CommentChildList"]
            .as_array_mut()
            .unwrap()
        {
            r["Date"] = json!(1000000000);
        }
        let (new, old) = both_waiting(&same_time);
        assert_eq!(new, old);
        // A cut thread: the old report flags it, and the new one leaves
        // `answered` out; neither calls it answered.
        let mut cut = base;
        cut["CommentList"][1]["SubNum"] = json!(3);
        let t = thread(&cut, OWNER, 900001).unwrap();
        assert!(t[1].replies_cut);
        let old = cm::unanswered(900001, &cm::thread(&cut, OWNER).unwrap());
        assert!(old.iter().any(|p| p.comment_id == 202 && p.replies_cut));
        assert_ne!(t[1].answered, Some(true));
    }

    #[test]
    fn a_post_that_cannot_be_read_does_not_hide_the_others() {
        let mut ps = posts(&fixture("community-uploads.json")).unwrap();
        ps[2].counts.comments = Some(1);
        let comments = fixture("community-comments.json");
        let (doc, error) = unanswered_report(&ps, false, |g| {
            if g == 900001 {
                Err(CliError::Upstream("Divoom answered 500".into()))
            } else {
                Ok((thread(&comments, OWNER, g).unwrap(), true))
            }
        })
        .unwrap();
        assert_eq!(doc.failed_posts[0].post_id, "900001");
        assert_eq!(doc.cut_posts, vec!["900003"]);
        assert!(doc.truncated);
        assert!(error.is_some());
        let auth = unanswered_report(&ps, false, |_| Err(CliError::Auth("expired".into())));
        assert!(auth.is_err(), "an expired session ends it");
    }

    #[test]
    fn the_account_is_the_signed_in_user() {
        let a = account(OWNER, &fixture("community-someone-info.json"), Some(3));
        let v = serde_json::to_value(Document::new(social::schema::ACCOUNT, a)).unwrap();
        assert_eq!(v["schema"], "account/v1");
        assert_eq!(v["id"], "100000003");
        assert_eq!(v["name"], "owner");
        assert_eq!(v["followers"], 14);
        assert_eq!(v["following"], 12);
        assert_eq!(v["posts"], 3);
        assert_eq!(v["likes"], 30);
        assert!(v["url"]
            .as_str()
            .unwrap()
            .starts_with("https://pixel.divoom-gz.com/"));
        let unknown = account(OWNER, &json!({"NickName": "owner"}), None);
        let v = serde_json::to_value(unknown).unwrap();
        assert!(v["followers"].is_null() && v["posts"].is_null());
    }

    /// What a reader of the profile gets: every document this module builds
    /// reads back through `pk_cli_social::read` under its own tag.
    #[test]
    fn every_document_reads_back_as_the_profile_type() {
        use pk_cli_social::{read, schema, CommentReply};
        let comments = fixture("community-comments.json");
        let posts = posts(&fixture("community-uploads.json")).unwrap();
        let page = serde_json::to_value(Paged::new("post", posts.clone())).unwrap();
        let back: Paged<Post> = read(&page, schema::POST_LIST).unwrap();
        assert_eq!(back.items, posts);
        let one = serde_json::to_value(Document::new(schema::POST, posts[0].clone())).unwrap();
        let back: Document<Post> = read(&one, schema::POST).unwrap();
        assert_eq!(back.body, posts[0]);
        let threads = thread(&comments, OWNER, 900001).unwrap();
        let page = serde_json::to_value(Paged::new("comment", threads.clone())).unwrap();
        let back: Paged<Comment> = read(&page, schema::COMMENT_LIST).unwrap();
        assert_eq!(back.items, threads);
        let (doc, _) = unanswered_report(&posts, false, |g| {
            Ok((thread(&comments, OWNER, g).unwrap(), false))
        })
        .unwrap();
        let back: Unanswered = read(
            &serde_json::to_value(&doc).unwrap(),
            schema::COMMENT_UNANSWERED,
        )
        .unwrap();
        assert_eq!(back, doc);
        let a = account(OWNER, &fixture("community-someone-info.json"), Some(3));
        let page = serde_json::to_value(Paged::new("account", vec![a.clone()])).unwrap();
        let back: Paged<Account> = read(&page, schema::ACCOUNT_LIST).unwrap();
        assert_eq!(back.items, vec![a]);
        let mut reply = CommentReply::new(PLATFORM, "900001", "202", "Thanks!", true);
        reply.liked = Some(true);
        let back: CommentReply = read(
            &serde_json::to_value(&reply).unwrap(),
            schema::COMMENT_REPLY,
        )
        .unwrap();
        assert_eq!(back, reply);
        assert!(
            read::<Paged<Post>>(&page, schema::POST_LIST).is_err(),
            "a tag it does not expect is refused"
        );
    }

    #[test]
    fn a_post_read_on_its_own_matches_the_upload_list() {
        let info = fixture("community-gallery-info.json");
        let one = gallery_post(&info, OWNER, 900001).unwrap().unwrap();
        let mut listed = posts(&fixture("community-uploads.json")).unwrap()[0].clone();
        listed.counts.shares = Some(2);
        assert_eq!(one, listed);
        // Someone else's post, or a deleted one, is not ours to show.
        assert_eq!(gallery_post(&info, 100000011, 900001).unwrap(), None);
        let mut deleted = info.clone();
        deleted["IsDel"] = json!(1);
        assert_eq!(gallery_post(&deleted, OWNER, 900001).unwrap(), None);
        let mut anonymous = info;
        anonymous.as_object_mut().unwrap().remove("UserId");
        assert_eq!(
            gallery_post(&anonymous, OWNER, 900001)
                .unwrap_err()
                .exit_code(),
            5
        );
    }

    fn range(limit: Option<u32>, since: Option<&str>, until: Option<&str>) -> RangeArgs {
        RangeArgs {
            limit,
            since: since.map(str::to_string),
            until: until.map(str::to_string),
        }
    }

    #[test]
    fn a_date_range_takes_whole_days_in_utc() {
        let at = Some("2026-12-09T23:59:59Z");
        assert!(in_range(at, &range(None, None, None)));
        assert!(in_range(
            at,
            &range(None, Some("2026-12-09"), Some("2026-12-09"))
        ));
        assert!(!in_range(at, &range(None, Some("2026-12-10"), None)));
        assert!(!in_range(at, &range(None, None, Some("2026-12-08"))));
        assert!(in_range(None, &range(Some(5), None, None)));
        assert!(
            !in_range(None, &range(None, Some("2026-12-01"), None)),
            "an undated post is outside any range"
        );
    }

    /// `n` posts, newest first: a day apart from 2026-12-31 back to
    /// 2026-12-01, then the rest on that day.
    fn dated_posts(n: u32) -> Vec<Post> {
        (0..n)
            .map(|i| {
                let mut p = Post::new(PLATFORM, (900001 + i).to_string());
                p.published_at = Some(format!("2026-12-{:02}T12:00:00Z", 31 - i.min(30)));
                p
            })
            .collect()
    }

    #[test]
    fn a_post_page_says_how_many_only_when_it_knows() {
        // Every post read: the total is the posts in range.
        let page = post_page(
            dated_posts(10),
            false,
            &range(Some(3), Some("2026-12-25"), None),
        );
        assert_eq!((page.items.len(), page.total), (3, Some(7)));
        assert!(page.warnings.is_empty());
        // --limit alone stops the read once that many are in: more may exist.
        let r = range(Some(5), None, None);
        assert_eq!(posts_needed(&r), Some(5));
        let page = post_page(dated_posts(100), false, &r);
        assert_eq!((page.items.len(), page.total), (5, None));
        // Fewer than asked for means the list ran out: that is all of them.
        let page = post_page(dated_posts(4), false, &r);
        assert_eq!((page.items.len(), page.total), (4, Some(4)));
        // A range reads every post, whatever --limit says.
        assert_eq!(
            posts_needed(&range(Some(5), Some("2026-12-01"), None)),
            None
        );
        // A read cut at 1000 posts says so and gives no total.
        let page = post_page(dated_posts(10), true, &range(None, None, None));
        assert_eq!(page.total, None);
        assert_eq!(page.warnings[0].code, "short-read");
    }

    #[test]
    fn ids_on_the_command_line_are_positive_numbers() {
        assert_eq!(gallery_id("900001", "post").unwrap(), 900001);
        for bad in ["0", "-3", "abc", ""] {
            assert_eq!(gallery_id(bad, "post").unwrap_err().exit_code(), 2, "{bad}");
        }
    }
}
