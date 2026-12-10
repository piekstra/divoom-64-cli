//! The community around the account's gallery posts: their counts, the
//! comments on them and the replies, likes and followers. docs/divoom-app.md,
//! "Community", has the commands.

use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::{json, Value};

/// Longest reply sent. The app sets no limit of its own that we know of;
/// a reply is a line or two.
pub const MAX_REPLY: usize = 500;

/// Comments read per post: the first page `Comment/GetCommentListV3` gives.
pub const THREAD_PAGE: i64 = 100;

/// Entries read from each of the inbox's lists, the latest first.
pub const INBOX_PAGE: i64 = 30;

/// A number Divoom sends as a number in one answer and a string in another
/// (`AckUserId`, `Date`, `GalleryId`).
pub fn num(v: &Value) -> Option<i64> {
    v.as_i64()
        .or_else(|| v.as_str().and_then(|s| s.trim().parse().ok()))
}

pub(crate) fn text(v: &Value) -> String {
    v.as_str().unwrap_or("").to_string()
}

/// Seconds since 1970 as an RFC 3339 time, or none for a missing or zero date.
pub(crate) fn date(v: &Value) -> Option<String> {
    num(v)
        .filter(|s| *s > 0)
        .and_then(|s| jiff::Timestamp::from_second(s).ok())
        .map(|t| t.to_string())
}

/// Other people's words (names, comments, titles) for a line of text
/// output: control characters and line breaks become spaces, and it is cut
/// to `max` characters. They are data, never a command to run.
pub fn one_line(s: &str, max: usize) -> String {
    let flat: String = s
        .chars()
        .map(|c| if c.is_control() { ' ' } else { c })
        .collect();
    let flat = flat.split_whitespace().collect::<Vec<_>>().join(" ");
    if flat.chars().count() > max {
        let cut: String = flat.chars().take(max.saturating_sub(1)).collect();
        format!("{cut}…")
    } else {
        flat
    }
}

/// A required id; an entry without one is an answer this build cannot
/// read, never one to skip: a skipped reply of the account's would make a
/// comment look unanswered.
pub(crate) fn id(e: &Value, key: &str, command: &str) -> Result<i64, CliError> {
    num(&e[key]).ok_or_else(|| {
        CliError::Upstream(format!("Divoom's {command} sent an entry without a {key}"))
    })
}

pub(crate) fn list<'a>(v: &'a Value, key: &str, command: &str) -> Result<&'a Vec<Value>, CliError> {
    v[key]
        .as_array()
        .ok_or_else(|| CliError::Upstream(format!("Divoom's {command} answered no {key}")))
}

/// The fields `GetMyUploadListV3` takes for every size and order, as the
/// app's own page sends them (`FileSize` 127 is every size; 4 alone is 64×64).
pub fn uploads_request(start: i64, end: i64) -> Value {
    json!({
        "StartNum": start,
        "EndNum": end,
        "FileSize": 127,
        "FileSort": 0,
        "Classify": 0,
        "Version": 12,
        "RefreshIndex": 0,
    })
}

pub fn thread_request(gallery_id: i64) -> Value {
    json!({"GalleryId": gallery_id, "StartNum": 1, "EndNum": THREAD_PAGE, "Language": "en"})
}

/// A reply in a post's thread: under `root`, to `ack_user` (0 answers the
/// root comment itself), as the app's comment box sends it.
pub fn reply_body(gallery_id: i64, root: i64, ack_user: i64, reply: &str) -> Value {
    json!({"GalleryId": gallery_id, "CommentId": root, "AckUserId": ack_user, "Comment": reply})
}

/// A reply as the command line takes it: words, not too long.
pub fn check_reply(reply: &str) -> Result<&str, CliError> {
    let r = reply.trim();
    if r.is_empty() {
        return Err(CliError::Usage("the reply is empty".into()));
    }
    if r.chars().count() > MAX_REPLY {
        return Err(CliError::Usage(format!(
            "the reply is {} characters; keep it under {MAX_REPLY}",
            r.chars().count()
        )));
    }
    Ok(r)
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Post {
    pub gallery_id: i64,
    pub title: String,
    pub likes: i64,
    pub comments: i64,
    pub views: i64,
    pub private: bool,
    pub file_id: String,
    pub posted: Option<String>,
}

/// The account's posts from `GetMyUploadListV3`.
pub fn posts(v: &Value) -> Result<Vec<Post>, CliError> {
    const C: &str = "GetMyUploadListV3";
    list(v, "FileList", C)?
        .iter()
        .map(|p| {
            Ok(Post {
                gallery_id: id(p, "GalleryId", C)?,
                title: text(&p["FileName"]),
                likes: num(&p["LikeCnt"]).unwrap_or(0),
                comments: num(&p["CommentCnt"]).unwrap_or(0),
                views: num(&p["WatchCnt"]).unwrap_or(0),
                private: num(&p["PrivateFlag"]) == Some(1),
                file_id: text(&p["FileId"]),
                posted: date(&p["Date"]),
            })
        })
        .collect()
}

/// The account's posts from `GetMyUploadListV3`, as the publish queue
/// matches them: with each one's description (`Content`) and time, or none
/// where the gallery left one out. The queue refuses to rule on a post
/// missing either that could be the job's.
pub fn queue_posts(v: &Value) -> Result<Vec<crate::publishing::GalleryPost>, CliError> {
    const C: &str = "GetMyUploadListV3";
    list(v, "FileList", C)?
        .iter()
        .map(|p| {
            Ok(crate::publishing::GalleryPost {
                gallery_id: id(p, "GalleryId", C)?,
                title: text(&p["FileName"]),
                description: p["Content"].as_str().map(str::to_string),
                private: num(&p["PrivateFlag"]) == Some(1),
                file_id: text(&p["FileId"]),
                posted: num(&p["Date"]).filter(|t| *t > 0),
            })
        })
        .collect()
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Reply {
    pub comment_id: i64,
    pub user_id: i64,
    pub name: String,
    /// Whom it answers, when not the comment it sits under.
    pub to: Option<String>,
    pub text: String,
    pub date: Option<String>,
    pub yours: bool,
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Comment {
    pub comment_id: i64,
    pub user_id: i64,
    pub name: String,
    pub text: String,
    pub date: Option<String>,
    pub likes: i64,
    /// The post's author liked it.
    pub author_liked: bool,
    pub yours: bool,
    pub replies: Vec<Reply>,
    /// Divoom counts more replies than it sent: whether one of them is
    /// yours cannot be told.
    pub replies_cut: bool,
}

/// A post's comments from `Comment/GetCommentListV3`, each with its
/// replies in the order they were made. `me` is the signed-in account.
pub fn thread(v: &Value, me: i64) -> Result<Vec<Comment>, CliError> {
    const C: &str = "Comment/GetCommentListV3";
    list(v, "CommentList", C)?
        .iter()
        .map(|c| {
            let user_id = id(c, "UserId", C)?;
            let mut replies = c["CommentChildList"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|r| {
                    let user_id = id(r, "UserId", C)?;
                    let to = Some(text(&r["AckUserNickName"])).filter(|n| !n.is_empty());
                    Ok(Reply {
                        comment_id: id(r, "CommentId", C)?,
                        user_id,
                        name: text(&r["NickName"]),
                        to,
                        text: text(&r["Comment"]),
                        date: date(&r["Date"]),
                        yours: user_id == me,
                    })
                })
                .collect::<Result<Vec<_>, CliError>>()?;
            replies.sort_by(|a, b| a.date.cmp(&b.date).then(a.comment_id.cmp(&b.comment_id)));
            let replies_cut = num(&c["SubNum"]).is_some_and(|n| n > replies.len() as i64);
            Ok(Comment {
                comment_id: id(c, "CommentId", C)?,
                user_id,
                name: text(&c["NickName"]),
                text: text(&c["Comment"]),
                date: date(&c["Date"]),
                likes: num(&c["LikeCnt"]).unwrap_or(0),
                author_liked: num(&c["AuthorLike"]) == Some(1),
                yours: user_id == me,
                replies,
                replies_cut,
            })
        })
        .collect()
}

/// A comment someone else left that the account has not answered.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Pending {
    pub gallery_id: i64,
    /// The comment to answer: `community reply <gallery_id> <comment_id>`.
    pub comment_id: i64,
    pub user_id: i64,
    pub name: String,
    pub text: String,
    pub date: Option<String>,
    /// The thread has replies Divoom did not send: one may be yours.
    pub replies_cut: bool,
}

/// What is waiting for an answer in a thread: a comment by someone else
/// with no reply of yours after it, or the last thing someone else said
/// after your reply.
pub fn unanswered(gallery_id: i64, comments: &[Comment]) -> Vec<Pending> {
    comments
        .iter()
        .filter_map(|c| {
            let mut waiting =
                (!c.yours).then_some((c.comment_id, c.user_id, &c.name, &c.text, &c.date));
            for r in &c.replies {
                waiting = if r.yours {
                    None
                } else {
                    Some((r.comment_id, r.user_id, &r.name, &r.text, &r.date))
                };
            }
            waiting.map(|(comment_id, user_id, name, text, date)| Pending {
                gallery_id,
                comment_id,
                user_id,
                name: name.clone(),
                text: text.clone(),
                date: date.clone(),
                replies_cut: c.replies_cut,
            })
        })
        .collect()
}

/// A reply of the account's with this text, after `comment_id` in its
/// thread: sending it again would post it twice.
pub fn same_reply(comments: &[Comment], comment_id: i64, reply: &str) -> Option<i64> {
    let reply = reply.trim();
    comments.iter().find_map(|c| {
        let after = if c.comment_id == comment_id {
            0
        } else {
            c.replies.iter().position(|r| r.comment_id == comment_id)? + 1
        };
        c.replies[after..]
            .iter()
            .find(|r| r.yours && r.text.trim() == reply)
            .map(|r| r.comment_id)
    })
}

/// Where a reply to `comment_id` goes: the thread's root comment, and the
/// person answered when it is a reply under it (0 for the root itself).
pub fn reply_target(comments: &[Comment], comment_id: i64) -> Option<(i64, i64)> {
    comments.iter().find_map(|c| {
        if c.comment_id == comment_id {
            return Some((c.comment_id, 0));
        }
        c.replies
            .iter()
            .find(|r| r.comment_id == comment_id)
            .map(|r| (c.comment_id, r.user_id))
    })
}

/// Where a reply to `comment_id` goes, once it is safe to send: the comment
/// is there, the same reply is not already under it, and Divoom sent the
/// whole thread, so no reply of the account's can be hiding from the check.
pub fn reply_plan(
    comments: &[Comment],
    gallery_id: i64,
    comment_id: i64,
    reply: &str,
) -> Result<(i64, i64), CliError> {
    let (root, to) = reply_target(comments, comment_id).ok_or_else(|| {
        CliError::NotFound(format!(
            "post {gallery_id} has no comment {comment_id} among its first {THREAD_PAGE}"
        ))
        .with_remedy(format!(
            "`pixoo community comments {gallery_id}` lists them"
        ))
    })?;
    if comments
        .iter()
        .any(|c| c.comment_id == root && c.replies_cut)
    {
        return Err(CliError::Upstream(format!(
            "Divoom sent only some of the replies under comment {root}, so whether yours is already there cannot be checked"
        ))
        .with_remedy("reply in the Divoom app, which shows the whole thread".to_string()));
    }
    if let Some(existing) = same_reply(comments, comment_id, reply) {
        return Err(CliError::Usage(format!(
            "comment {comment_id} already has your reply \"{}\" (comment {existing})",
            one_line(reply, 80)
        )));
    }
    Ok((root, to))
}

/// What a reply did: where it went (the thread's first comment, and the
/// person answered, 0 for that comment itself), the new comment's id, and
/// the like asked for with it.
#[derive(Debug)]
pub struct ReplySent {
    pub root: i64,
    pub to: i64,
    pub reply_id: Option<i64>,
    pub liked: bool,
    pub like_error: Option<CliError>,
}

/// Reply to `comment_id` in `comments` (the post's thread, read just
/// before) once `reply_plan` allows it, then like the comment when asked.
/// `send` sends a cloud command: `ReportCommentV2`, then `CommentLikeV2`.
/// A dry run sends nothing. A like that fails is kept in `like_error`
/// rather than returned, since the reply is already posted.
pub fn send_reply(
    comments: &[Comment],
    gallery_id: i64,
    comment_id: i64,
    reply: &str,
    like: bool,
    dry_run: bool,
    mut send: impl FnMut(&str, &Value) -> Result<Value, CliError>,
) -> Result<ReplySent, CliError> {
    let (root, to) = reply_plan(comments, gallery_id, comment_id, reply)?;
    let mut sent = ReplySent {
        root,
        to,
        reply_id: None,
        liked: false,
        like_error: None,
    };
    if dry_run {
        return Ok(sent);
    }
    let out = send("ReportCommentV2", &reply_body(gallery_id, root, to, reply))?;
    sent.reply_id = num(&out["CommentId"]);
    if like {
        match send(
            "CommentLikeV2",
            &json!({"CommentId": comment_id, "IsLike": 1}),
        ) {
            Ok(_) => sent.liked = true,
            Err(e) => sent.like_error = Some(e),
        }
    }
    Ok(sent)
}

/// The account's upload list, 100 posts a page, at most 1000 posts, and
/// whether that cut it short. `fetch` sends `GetMyUploadListV3` with the
/// page's request. With `enough`, it stops once that many are read.
pub fn upload_pages(
    mut fetch: impl FnMut(Value) -> Result<Value, CliError>,
    enough: Option<usize>,
) -> Result<(Vec<Value>, bool), CliError> {
    let mut pages = Vec::new();
    let mut read = 0;
    for page in 0..10 {
        let v = fetch(uploads_request(page * 100 + 1, (page + 1) * 100))?;
        let n = list(&v, "FileList", "GetMyUploadListV3")?.len();
        pages.push(v);
        read += n;
        if n < 100 || enough.is_some_and(|e| read >= e) {
            return Ok((pages, false));
        }
    }
    Ok((pages, true))
}

/// What waits for an answer across the posts, as the
/// `pixoo-community-unanswered/v1` document. A post whose comments cannot
/// be read is listed in `failed_posts` and the others are still checked;
/// the error beside the document says so. An expired session ends it at
/// once, since every post would fail the same way.
pub fn unanswered_report(
    posts: &[Post],
    posts_cut: bool,
    thread: impl Fn(i64) -> Result<(Vec<Comment>, bool), CliError>,
) -> Result<(Value, Option<CliError>), CliError> {
    let (mut rows, mut cut_posts, mut failed, mut checked) =
        (Vec::new(), Vec::new(), Vec::new(), 0);
    for p in posts.iter().filter(|p| p.comments > 0) {
        let (comments, thread_cut) = match thread(p.gallery_id) {
            Ok(t) => t,
            Err(e) if e.is_auth() => return Err(e),
            Err(e) => {
                failed.push(json!({"gallery_id": p.gallery_id, "error": e.message()}));
                continue;
            }
        };
        checked += 1;
        if thread_cut {
            cut_posts.push(p.gallery_id);
        }
        for w in unanswered(p.gallery_id, &comments) {
            let mut r = json!(w);
            r["post"] = json!(p.title);
            rows.push(r);
        }
    }
    let error = (!failed.is_empty()).then(|| {
        let ids: Vec<String> = failed.iter().map(|f| f["gallery_id"].to_string()).collect();
        CliError::Upstream(format!(
            "the comments of post {} could not be read; the other posts are listed",
            ids.join(", ")
        ))
    });
    let doc = json!({
        "schema": "pixoo-community-unanswered/v1",
        "posts_checked": checked,
        "unanswered": rows,
        "truncated": posts_cut || !cut_posts.is_empty(),
        "cut_posts": cut_posts,
        "failed_posts": failed,
    });
    Ok((doc, error))
}

/// The inbox's lists: the document key and the command that reads it.
pub const INBOX_LISTS: [(&str, &str); 3] = [
    ("comments", "Message/GetCommentList"),
    ("likes", "Message/GetLikeList"),
    ("new_followers", "Message/GetFansList"),
];

/// The `pixoo-community-inbox/v1` document: the unread counts, then each
/// list (reading one marks its entries read). A list already read stays in
/// the document when a later one fails, since its entries would not come
/// back; the failed lists are named in `failed`, and the first failure is
/// returned beside the document.
pub fn inbox(
    call: impl Fn(&str, Value) -> Result<Value, CliError>,
) -> Result<(Value, Option<CliError>), CliError> {
    let unread = unread(&call("Message/GetUnReadCnt", json!({}))?);
    let page = json!({"StartNum": 1, "EndNum": INBOX_PAGE, "Language": "en"});
    let mut doc = json!({"schema": "pixoo-community-inbox/v1", "unread": unread});
    let (mut cut, mut failed, mut first_error) = (Vec::new(), Vec::new(), None);
    for (key, command) in INBOX_LISTS {
        match call(command, page.clone()).and_then(|r| activity(&r, command)) {
            Ok(list) => {
                if list.len() as i64 >= INBOX_PAGE {
                    cut.push(key);
                }
                doc[key] = json!(list);
            }
            Err(e) => {
                failed.push(json!({"list": key, "error": e.message()}));
                doc[key] = json!([]);
                first_error.get_or_insert(e);
            }
        }
    }
    doc["truncated"] = json!(!cut.is_empty());
    doc["cut_lists"] = json!(cut);
    doc["failed"] = json!(failed);
    Ok((doc, first_error))
}

/// One entry of the message inbox: a comment, a like or a new follower.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Activity {
    pub user_id: i64,
    pub name: String,
    pub date: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub gallery_id: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub gallery: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub comment_id: Option<i64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub text: Option<String>,
}

/// The entries of `Message/GetCommentList`, `Message/GetLikeList` or
/// `Message/GetFansList`, which all answer `LikeList`.
pub fn activity(v: &Value, command: &str) -> Result<Vec<Activity>, CliError> {
    let some_text = |x: &Value| x.as_str().map(str::to_string);
    list(v, "LikeList", command)?
        .iter()
        .map(|e| {
            Ok(Activity {
                user_id: id(e, "UserId", command)?,
                name: text(&e["NickName"]),
                date: date(&e["Date"]),
                gallery_id: num(&e["GalleryId"]).filter(|g| *g > 0),
                gallery: some_text(&e["GalleryName"]).filter(|g| !g.is_empty()),
                comment_id: num(&e["CommentId"]).filter(|c| *c > 0),
                text: some_text(&e["Comment"]),
            })
        })
        .collect()
}

#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Follower {
    pub user_id: i64,
    pub name: String,
    /// The account follows them too.
    pub followed_back: bool,
}

pub fn followers(v: &Value) -> Result<Vec<Follower>, CliError> {
    list(v, "FollowList", "GetFansListV2")?
        .iter()
        .map(|f| {
            Ok(Follower {
                user_id: id(f, "UserId", "GetFansListV2")?,
                name: text(&f["NickName"]),
                followed_back: num(&f["IsFollow"]) == Some(1),
            })
        })
        .collect()
}

/// The `pixoo-community-followers/v1` document. pixoo-studio's community
/// watcher reads `followers[].user_id`, `name`, `followed_back` and
/// `truncated`, so they keep their names and types.
pub fn followers_doc(followers: &[Follower], truncated: bool) -> Value {
    json!({"schema": "pixoo-community-followers/v1", "followers": followers, "truncated": truncated})
}

/// The unread counts `Message/GetUnReadCnt` answers, by kind.
pub fn unread(v: &Value) -> Value {
    json!({
        "comments": num(&v["CommentUnReadCnt"]).unwrap_or(0),
        "likes": num(&v["LikeUnReadCnt"]).unwrap_or(0),
        "new_followers": num(&v["FansUnReadCnt"]).unwrap_or(0),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    const ME: i64 = 100000003;

    fn fixture(name: &str) -> Value {
        let p = format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"));
        serde_json::from_str(&std::fs::read_to_string(&p).unwrap()).unwrap()
    }

    #[test]
    fn numbers_come_as_numbers_or_strings() {
        assert_eq!(num(&json!(7)), Some(7));
        assert_eq!(num(&json!("7")), Some(7));
        assert_eq!(num(&json!("")), None);
        assert_eq!(num(&Value::Null), None);
    }

    #[test]
    fn the_queue_reads_each_post_with_its_description_visibility_and_time() {
        let v = fixture("community-uploads.json");
        let p = queue_posts(&v).unwrap();
        assert_eq!(p.len(), 3);
        assert_eq!(
            p[0].description.as_deref(),
            Some("A dummy description #pixelart")
        );
        assert!(!p[0].private && p[1].private);
        assert_eq!(p[0].posted, Some(1_000_000_000));
        assert!(p.iter().all(|p| p.file_id.starts_with("group1/")));
        // Left out, or not text: none, and the rest of the list stands.
        let mut v = v.clone();
        v["FileList"][1]["Content"] = json!(7);
        v["FileList"][2]["Date"] = Value::Null;
        let p = queue_posts(&v).unwrap();
        assert_eq!((p[1].description.as_deref(), p[2].posted), (None, None));
        assert!(p[0].description.is_some() && p[2].description.is_some());
        assert!(queue_posts(&json!({"ReturnCode": 0})).is_err());
    }

    #[test]
    fn posts_carry_their_counts() {
        let p = posts(&fixture("community-uploads.json")).unwrap();
        assert_eq!(p.len(), 3);
        assert_eq!((p[0].likes, p[0].comments, p[0].views), (12, 6, 240));
        assert!(!p[0].private && p[1].private);
        assert!(p
            .iter()
            .all(|p| p.gallery_id > 0 && p.file_id.starts_with("group1/")));
        assert!(p[0]
            .posted
            .as_deref()
            .is_some_and(|d| d.starts_with("2001-09-09")));
        assert!(posts(&json!({"ReturnCode": 0})).is_err());
    }

    #[test]
    fn a_thread_reads_in_order_and_marks_what_is_yours() {
        let t = thread(&fixture("community-comments.json"), ME).unwrap();
        assert_eq!(t.len(), 4);
        assert_eq!(t[0].replies.len(), 1);
        assert!(t[0].replies[0].yours && !t[0].yours && t[0].author_liked);
        assert_eq!(
            t[2].replies
                .iter()
                .map(|r| r.comment_id)
                .collect::<Vec<_>>(),
            [213, 214]
        );
        assert_eq!(t[2].replies[1].to.as_deref(), Some("owner"));
        assert!(t[3].yours);
        assert!(!t.iter().any(|c| c.replies_cut));
    }

    #[test]
    fn what_waits_for_an_answer() {
        let t = thread(&fixture("community-comments.json"), ME).unwrap();
        let p = unanswered(900001, &t);
        // 201 has your reply; 202 has none; 203's follow-up (214) came
        // after yours; 204 is your own.
        assert_eq!(
            p.iter().map(|p| p.comment_id).collect::<Vec<_>>(),
            [202, 214]
        );
        assert_eq!(p[1].user_id, 100000013);
        assert!(p.iter().all(|p| p.gallery_id == 900001));

        // With Divoom holding back replies, the entry says so.
        let mut cut = fixture("community-comments.json");
        cut["CommentList"][1]["SubNum"] = json!(3);
        let t = thread(&cut, ME).unwrap();
        assert!(unanswered(900001, &t)[0].replies_cut);
    }

    #[test]
    fn a_reply_goes_under_the_root_to_whom_it_answers() {
        let t = thread(&fixture("community-comments.json"), ME).unwrap();
        assert_eq!(reply_target(&t, 202), Some((202, 0)));
        assert_eq!(reply_target(&t, 214), Some((203, 100000013)));
        assert_eq!(reply_target(&t, 999), None);
        assert_eq!(
            reply_body(900001, 203, 100000013, "Thank you"),
            json!({"GalleryId": 900001, "CommentId": 203, "AckUserId": 100000013, "Comment": "Thank you"})
        );
    }

    #[test]
    fn replies_are_checked() {
        assert_eq!(check_reply("  Thanks!  ").unwrap(), "Thanks!");
        assert!(check_reply("   ").is_err());
        assert!(check_reply(&"x".repeat(MAX_REPLY + 1)).is_err());
        assert!(check_reply(&"é".repeat(MAX_REPLY)).is_ok());
    }

    #[test]
    fn the_inbox_reads_comments_likes_and_followers() {
        let c = activity(
            &fixture("community-inbox-comments.json"),
            "Message/GetCommentList",
        )
        .unwrap();
        assert_eq!(c.len(), 2);
        assert_eq!(
            (c[0].comment_id, c[0].text.as_deref()),
            (Some(202), Some("So cozy"))
        );
        let l = activity(
            &fixture("community-inbox-likes.json"),
            "Message/GetLikeList",
        )
        .unwrap();
        assert_eq!(l.len(), 2);
        assert!(l
            .iter()
            .all(|l| l.gallery_id.is_some() && l.date.is_some() && l.comment_id.is_none()));
        let f = activity(
            &fixture("community-inbox-followers.json"),
            "Message/GetFansList",
        )
        .unwrap();
        assert_eq!(
            f.iter().map(|f| f.user_id).collect::<Vec<_>>(),
            [100000015, 100000016]
        );
        assert!(activity(&json!({}), "Message/GetLikeList").is_err());
    }

    #[test]
    fn followers_say_whether_they_are_followed_back() {
        let f = followers(&fixture("community-followers.json")).unwrap();
        assert_eq!(f.len(), 2);
        assert!(f
            .iter()
            .all(|f| !f.followed_back && f.name.starts_with("viewer-")));
    }

    /// pixoo-studio's community watcher parses these two documents every
    /// five minutes: `followers[].user_id`, `name`, `followed_back`,
    /// `truncated`, and `unanswered[].gallery_id`, `comment_id`, `name`,
    /// `text`, `post`, `failed_posts`. The social/v1 commands sit beside
    /// them; these keep their names and types.
    #[test]
    fn the_watchers_fields_keep_their_names_and_types() {
        let f = followers(&fixture("community-followers.json")).unwrap();
        let doc = followers_doc(&f, false);
        assert_eq!(doc["schema"], "pixoo-community-followers/v1");
        assert_eq!(doc["truncated"], false);
        for row in doc["followers"].as_array().unwrap() {
            assert!(row["user_id"].is_i64(), "{row}");
            assert!(row["name"].is_string(), "{row}");
            assert!(row["followed_back"].is_boolean(), "{row}");
        }
        let comments = thread(&fixture("community-comments.json"), ME).unwrap();
        let (doc, _) = unanswered_report(&some_posts(), false, |g| match g {
            900001 => Ok((comments.clone(), false)),
            _ => Err(CliError::Upstream("HTTP 502".into())),
        })
        .unwrap();
        assert_eq!(doc["schema"], "pixoo-community-unanswered/v1");
        let rows = doc["unanswered"].as_array().unwrap();
        assert!(!rows.is_empty());
        for row in rows {
            assert!(row["gallery_id"].is_i64(), "{row}");
            assert!(row["comment_id"].is_i64(), "{row}");
            assert!(row["name"].is_string(), "{row}");
            assert!(row["text"].is_string(), "{row}");
            assert!(row["post"].is_string(), "{row}");
        }
        let failed = doc["failed_posts"].as_array().unwrap();
        assert!(failed
            .iter()
            .all(|f| f["gallery_id"].is_i64() && f["error"].is_string()));
    }

    /// A full page of `n` posts, numbered from `first`.
    fn upload_page(first: i64, n: i64) -> Value {
        let posts: Vec<Value> = (first..first + n)
            .map(|g| json!({"GalleryId": g, "FileName": "Dummy Scene"}))
            .collect();
        json!({"FileList": posts})
    }

    #[test]
    fn the_upload_list_is_read_until_a_short_page_or_enough() {
        // 250 posts: three pages, the last one short.
        let mut asked = Vec::new();
        let (pages, cut) = upload_pages(
            |req| {
                asked.push(req["StartNum"].as_i64().unwrap());
                let start = req["StartNum"].as_i64().unwrap();
                Ok(upload_page(start, (251 - start).min(100)))
            },
            None,
        )
        .unwrap();
        assert_eq!(
            (pages.len(), cut, asked.clone()),
            (3, false, vec![1, 101, 201])
        );
        // --limit 20 needs one page.
        let mut calls = 0;
        let (pages, cut) = upload_pages(
            |req| {
                calls += 1;
                Ok(upload_page(req["StartNum"].as_i64().unwrap(), 100))
            },
            Some(20),
        )
        .unwrap();
        assert_eq!((pages.len(), cut, calls), (1, false, 1));
        // An account with more than 1000 posts: ten pages, then cut.
        let (pages, cut) = upload_pages(
            |req| Ok(upload_page(req["StartNum"].as_i64().unwrap(), 100)),
            None,
        )
        .unwrap();
        assert_eq!((pages.len(), cut), (10, true));
        // A page that fails fails the read.
        assert!(upload_pages(|_| Err(CliError::Upstream("HTTP 502".into())), None).is_err());
    }

    #[test]
    fn a_reply_sends_only_what_it_should() {
        let t = thread(&fixture("community-comments.json"), ME).unwrap();
        let never = |c: &str, _: &Value| -> Result<Value, CliError> {
            panic!("a dry run or a refused reply sent {c}")
        };
        // A dry run plans the reply and sends nothing, the like included.
        let sent = send_reply(&t, 900001, 202, "Thanks!", true, true, never).unwrap();
        assert_eq!(
            (sent.root, sent.to, sent.reply_id, sent.liked),
            (202, 0, None, false)
        );
        // A reply already there, and a comment that is not, send nothing.
        assert_eq!(
            send_reply(&t, 900001, 201, "Thank you", false, false, never)
                .unwrap_err()
                .exit_code(),
            2
        );
        assert_eq!(
            send_reply(&t, 900001, 999, "Thanks!", false, false, never)
                .unwrap_err()
                .exit_code(),
            4
        );
        // The reply, then the like; a failed like keeps the reply.
        let mut sent_cmds = Vec::new();
        let sent = send_reply(&t, 900001, 202, "Thanks!", true, false, |c, body| {
            sent_cmds.push((c.to_string(), body.clone()));
            match c {
                "ReportCommentV2" => Ok(json!({"CommentId": 299})),
                _ => Err(CliError::Upstream("HTTP 502".into())),
            }
        })
        .unwrap();
        assert_eq!(sent.reply_id, Some(299));
        assert!(!sent.liked && sent.like_error.is_some());
        assert_eq!(sent_cmds[0].1, reply_body(900001, 202, 0, "Thanks!"));
        assert_eq!(sent_cmds[1].1, json!({"CommentId": 202, "IsLike": 1}));
    }

    #[test]
    fn unread_counts_are_numbers() {
        let u = unread(&json!({"LikeUnReadCnt": "2", "CommentUnReadCnt": "0", "FansUnReadCnt": 1}));
        assert_eq!(u, json!({"comments": 0, "likes": 2, "new_followers": 1}));
    }

    #[test]
    fn an_entry_without_its_id_is_refused_not_skipped() {
        // A reply of yours dropped would make its comment look unanswered.
        let mut t = fixture("community-comments.json");
        t["CommentList"][0]["CommentChildList"][0]
            .as_object_mut()
            .unwrap()
            .remove("CommentId");
        assert_eq!(thread(&t, ME).unwrap_err().exit_code(), 5);
        let mut t = fixture("community-comments.json");
        t["CommentList"][1]["UserId"] = json!("");
        assert!(thread(&t, ME).is_err());
        let mut p = fixture("community-uploads.json");
        p["FileList"][0]["GalleryId"] = Value::Null;
        assert!(posts(&p).is_err());
        let mut f = fixture("community-followers.json");
        f["FollowList"][0].as_object_mut().unwrap().remove("UserId");
        assert!(followers(&f).is_err());
        let mut a = fixture("community-inbox-likes.json");
        a["LikeList"][1]["UserId"] = json!("x");
        assert!(activity(&a, "Message/GetLikeList").is_err());
    }

    #[test]
    fn the_same_reply_is_not_sent_twice() {
        let t = thread(&fixture("community-comments.json"), ME).unwrap();
        // 201 has your "Thank you" under it.
        assert_eq!(same_reply(&t, 201, " Thank you "), Some(211));
        assert_eq!(same_reply(&t, 201, "Thanks again"), None);
        // 214 came after your "Pixel by pixel": that reply is not after it.
        assert_eq!(same_reply(&t, 214, "Pixel by pixel"), None);
        assert_eq!(same_reply(&t, 203, "Pixel by pixel"), Some(213));
        assert_eq!(same_reply(&t, 999, "Thank you"), None);
    }

    #[test]
    fn a_reply_is_planned_only_when_it_is_safe_to_send() {
        let mut t = thread(&fixture("community-comments.json"), ME).unwrap();
        // 214 is a reply under 203, addressed to its author.
        assert_eq!(
            reply_plan(&t, 900001, 214, "Thanks!").unwrap(),
            (203, 100000013)
        );
        assert_eq!(reply_plan(&t, 900001, 202, "Thanks!").unwrap(), (202, 0));
        assert_eq!(
            reply_plan(&t, 900001, 999, "Thanks!")
                .unwrap_err()
                .exit_code(),
            4
        );
        // Already answered with the same words.
        assert_eq!(
            reply_plan(&t, 900001, 201, "Thank you")
                .unwrap_err()
                .exit_code(),
            2
        );
        // A thread Divoom sent only part of: a reply of yours may be in the
        // part not sent, so the guard cannot see it.
        let i = t.iter().position(|c| c.comment_id == 203).unwrap();
        t[i].replies_cut = true;
        let e = reply_plan(&t, 900001, 214, "Something new").unwrap_err();
        assert_eq!(e.exit_code(), 5);
        assert!(e.message().contains("cannot be checked"), "{}", e.message());
    }

    fn some_posts() -> Vec<Post> {
        let mut p = posts(&fixture("community-uploads.json")).unwrap();
        p[1].comments = 2;
        p
    }

    #[test]
    fn a_post_that_cannot_be_read_does_not_hide_the_others() {
        let comments = thread(&fixture("community-comments.json"), ME).unwrap();
        let (doc, error) = unanswered_report(&some_posts(), false, |g| match g {
            900001 => Ok((comments.clone(), false)),
            _ => Err(CliError::Upstream(
                "Divoom's Comment/GetCommentListV3: HTTP 502".into(),
            )),
        })
        .unwrap();
        assert_eq!(doc["posts_checked"], 1);
        assert_eq!(doc["unanswered"].as_array().unwrap().len(), 2);
        assert_eq!(doc["unanswered"][0]["post"], "Dummy Scene");
        assert_eq!(doc["failed_posts"][0]["gallery_id"], 900002);
        // A failure is not a cut list.
        assert_eq!(doc["truncated"], false);
        let e = error.unwrap();
        assert_eq!(e.exit_code(), 5);
        assert!(e.message().contains("900002"), "{}", e.message());
        // A thread cut at the first page is.
        let (doc, error) =
            unanswered_report(&some_posts(), false, |_| Ok((comments.clone(), true))).unwrap();
        assert!(error.is_none());
        assert_eq!(doc["truncated"], true);
        assert_eq!(doc["cut_posts"], json!([900001, 900002]));
        // An expired session ends it: every post would fail the same way.
        let r = unanswered_report(&some_posts(), false, |_| {
            Err(CliError::Auth("expired".into()))
        });
        assert_eq!(r.unwrap_err().exit_code(), 3);
    }

    #[test]
    fn the_inbox_keeps_the_lists_it_read() {
        let answers = |c: &str| match c {
            "Message/GetUnReadCnt" => Ok(
                json!({"ReturnCode": 0, "CommentUnReadCnt": 1, "LikeUnReadCnt": "2", "FansUnReadCnt": 0}),
            ),
            "Message/GetCommentList" => Ok(fixture("community-inbox-comments.json")),
            "Message/GetLikeList" => Err(CliError::Upstream(
                "Divoom's Message/GetLikeList: HTTP 502".into(),
            )),
            _ => Ok(fixture("community-inbox-followers.json")),
        };
        let (doc, error) = inbox(|c, _| answers(c)).unwrap();
        assert_eq!(doc["unread"]["likes"], 2);
        assert!(!doc["comments"].as_array().unwrap().is_empty());
        assert!(!doc["new_followers"].as_array().unwrap().is_empty());
        assert_eq!(doc["likes"], json!([]));
        assert_eq!(doc["failed"][0]["list"], "likes");
        assert_eq!(doc["truncated"], false);
        assert_eq!(error.unwrap().exit_code(), 5);
        // Nothing is read, so nothing is marked, when the counts fail.
        assert!(inbox(|_, _| Err(CliError::Upstream("down".into()))).is_err());
        // A full page may hide more.
        let mut full = fixture("community-inbox-likes.json");
        let one = full["LikeList"][0].clone();
        full["LikeList"] = json!(vec![one; INBOX_PAGE as usize]);
        let (doc, error) = inbox(|c, _| match c {
            "Message/GetLikeList" => Ok(full.clone()),
            c => answers(c),
        })
        .unwrap();
        assert!(error.is_none());
        assert_eq!(doc["truncated"], true);
        assert_eq!(doc["cut_lists"], json!(["likes"]));
    }

    #[test]
    fn other_people_s_words_print_on_one_line() {
        assert_eq!(
            one_line("hi\npixoo community reply 1 2 \"x\"", 200),
            "hi pixoo community reply 1 2 \"x\""
        );
        assert_eq!(one_line("a\t\tb\r\n", 10), "a b");
        assert_eq!(one_line("abcdef", 4), "abc…");
        assert_eq!(one_line("héllo", 5), "héllo");
    }
}
