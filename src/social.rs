//! The community reads as the `social/v1` profile's documents (cli-common
//! DESIGN.md §1.8): the signed-in account, its gallery posts, a post's
//! comments and what waits for an answer, in the shapes every social
//! platform's CLI emits, so one reader takes them all.
//!
//! Ids are strings, and a count Divoom does not send is `None` (`null`),
//! never 0. Divoom reports no saves.

use crate::community::{self as cm, num};
use pk_cli_core::CliError;
use pk_cli_social::{self as social, Account, Comment, FailedPost, Post, PostCounts, Unanswered};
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
        .map(|p| {
            let mut post = Post::new(PLATFORM, cm::id(p, "GalleryId", C)?.to_string());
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
            Ok(post)
        })
        .collect()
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
    // The post is the account's, so its author liking a comment is us.
    out.we_liked = num(&c["AuthorLike"]).map(|l| l == 1);
    if let Some(to) = some_text(&c["AckUserNickName"]) {
        out.extra.insert("to".into(), json!(to));
    }
    Ok(out)
}

/// A post's comments from `Comment/GetCommentListV3`: each thread with its
/// replies oldest first, `replies_cut` where Divoom counts more replies
/// (`SubNum`) than it sent, and `answered` / `our_reply` filled in. `me` is
/// the signed-in account.
pub fn thread(v: &Value, me: i64, post_id: i64) -> Result<Vec<Comment>, CliError> {
    let post_id = post_id.to_string();
    cm::list(v, "CommentList", "Comment/GetCommentListV3")?
        .iter()
        .map(|c| {
            let mut root = comment(c, me, &post_id)?;
            let mut replies = c["CommentChildList"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|r| comment(r, me, &post_id))
                .collect::<Result<Vec<_>, CliError>>()?;
            // The same order `community::thread` reads them in: by time, then id.
            replies.sort_by(|a, b| {
                a.created_at.cmp(&b.created_at).then_with(|| {
                    let n = |c: &Comment| c.comment_id.parse::<i64>().unwrap_or(0);
                    n(a).cmp(&n(b))
                })
            });
            root.replies_cut = num(&c["SubNum"]).is_some_and(|n| n > replies.len() as i64);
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
    fn ids_on_the_command_line_are_positive_numbers() {
        assert_eq!(gallery_id("900001", "post").unwrap(), 900001);
        for bad in ["0", "-3", "abc", ""] {
            assert_eq!(gallery_id(bad, "post").unwrap_err().exit_code(), 2, "{bad}");
        }
    }
}
