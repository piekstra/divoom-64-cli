//! The community around the account's gallery posts: their counts, the
//! comments on them and the replies, likes and followers. docs/divoom-app.md,
//! "Community", has the commands.

use crate::account::PF;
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

/// The order `community posts --sort` lists posts in. Counts sort most
/// first; posts with the same count keep the newest first.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, clap::ValueEnum)]
pub enum PostOrder {
    #[default]
    Newest,
    Views,
    Likes,
    Comments,
}

/// The posts as `community posts` lists them: private ones left out when
/// `public_only`, in `order`. `posts` comes newest first, as Divoom sends it.
pub fn arrange(posts: &mut Vec<Post>, order: PostOrder, public_only: bool) {
    if public_only {
        posts.retain(|p| !p.private);
    }
    let count = |p: &Post| match order {
        PostOrder::Newest => 0,
        PostOrder::Views => p.views,
        PostOrder::Likes => p.likes,
        PostOrder::Comments => p.comments,
    };
    // Stable, so equal counts stay newest first.
    posts.sort_by_key(|p| std::cmp::Reverse(count(p)));
}

/// The `pixoo-community-posts/v1` document. pixoo-studio's community
/// watcher reads `posts[].gallery_id`, `title`, `posted`, `likes`,
/// `comments`, `views` and `follower_count`, so those keep their names,
/// types and order; `totals` (over the posts listed) came later, last.
/// `profile` is `GetSomeoneInfoV2` on the account.
pub fn posts_doc(posts: &[Post], profile: &Value, truncated: bool) -> Value {
    json!({
        "schema": "pixoo-community-posts/v1",
        "follower_count": num(&profile["FansCnt"]),
        "following_count": num(&profile["FollowCnt"]),
        "like_count": num(&profile["LikeCnt"]),
        "posts": posts,
        "truncated": truncated,
        "totals": {
            "posts": posts.len(),
            "views": posts.iter().map(|p| p.views).sum::<i64>(),
            "likes": posts.iter().map(|p| p.likes).sum::<i64>(),
            "comments": posts.iter().map(|p| p.comments).sum::<i64>(),
        },
    })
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
    /// You liked it (Divoom's `IsLike`).
    pub you_liked: bool,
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
    /// You liked it (Divoom's `IsLike`), on anyone's post.
    pub you_liked: bool,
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
                        you_liked: num(&r["IsLike"]) == Some(1),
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
                you_liked: num(&c["IsLike"]) == Some(1),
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
            "`pixoo {PF} community comments {gallery_id}` lists them"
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
        match send("CommentLikeV2", &like_body(comment_id, true)) {
            Ok(_) => sent.liked = true,
            Err(e) => sent.like_error = Some(e),
        }
    }
    Ok(sent)
}

/// `CommentLikeV2`'s fields. `IsLike` is the state wanted, so sending the
/// same one again changes nothing.
pub fn like_body(comment_id: i64, like: bool) -> Value {
    json!({"CommentId": comment_id, "IsLike": i32::from(like)})
}

/// Who wrote a comment, what it says, and whether you like it, for a
/// comment or a reply in a thread.
fn comment_in(comments: &[Comment], comment_id: i64) -> Option<(&str, &str, bool)> {
    comments.iter().find_map(|c| {
        if c.comment_id == comment_id {
            return Some((c.name.as_str(), c.text.as_str(), c.you_liked));
        }
        c.replies
            .iter()
            .find(|r| r.comment_id == comment_id)
            .map(|r| (r.name.as_str(), r.text.as_str(), r.you_liked))
    })
}

/// Like `comment_id` on a post (`like`), or take the like back, with no
/// reply, as the `pixoo-community-like/v1` document. The thread is read
/// first: a comment that is not there is refused, and one already so sends
/// nothing. Otherwise the like is sent (not for a dry run) and the thread
/// read again, so `confirmed` says whether Divoom now shows it; `null` when
/// that read fails or the comment is gone, with `confirm_error` saying
/// which. A thread that still shows the old state comes back as the error
/// beside the document. `read` reads the post's thread; `send` sends the
/// like.
pub fn like(
    gallery_id: i64,
    comment_id: i64,
    like: bool,
    dry_run: bool,
    read: impl Fn() -> Result<Vec<Comment>, CliError>,
    send: impl FnOnce(&str, Value) -> Result<Value, CliError>,
) -> Result<(Value, Option<CliError>), CliError> {
    let before = read()?;
    let (name, said, was_liked) = comment_in(&before, comment_id).ok_or_else(|| {
        CliError::NotFound(format!(
            "post {gallery_id} has no comment {comment_id} among its first {THREAD_PAGE}"
        ))
        .with_remedy(format!(
            "`pixoo {PF} community comments {gallery_id}` lists them"
        ))
    })?;
    let already = was_liked == like;
    let mut doc = json!({
        "schema": "pixoo-community-like/v1",
        "action": if like { "like" } else { "unlike" },
        "gallery_id": gallery_id,
        "comment_id": comment_id,
        "name": name,
        "text": said,
        "dry_run": dry_run,
        "was_liked": was_liked,
        "liked": was_liked,
        "sent": false,
        "confirmed": if dry_run { None } else { Some(already) },
        "confirm_error": null,
    });
    if dry_run || already {
        return Ok((doc, None));
    }
    send("CommentLikeV2", like_body(comment_id, like))?;
    doc["sent"] = json!(true);
    let after = match read() {
        Ok(after) => comment_in(&after, comment_id)
            .map(|(_, _, liked)| liked)
            .ok_or_else(|| "the comment is no longer in the post's thread".to_string()),
        Err(e) => Err(e.message().to_string()),
    };
    let after = match after {
        Ok(liked) => liked,
        Err(why) => {
            doc["liked"] = Value::Null;
            doc["confirmed"] = Value::Null;
            doc["confirm_error"] = json!(why);
            return Ok((doc, None));
        }
    };
    doc["liked"] = json!(after);
    doc["confirmed"] = json!(after == like);
    let error = (after != like).then(|| {
        CliError::Upstream(format!(
            "Divoom answered the {} as done, but the post's comments still show comment {comment_id} {}",
            if like { "like" } else { "unlike" },
            if like { "not liked by you" } else { "liked by you" }
        ))
    });
    Ok((doc, error))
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

/// Users a page of `GetFansListV2` and `GetFollowListV2` asks for.
pub const USER_PAGE: i64 = 100;

/// A whole list of users, `USER_PAGE` a page and at most 1000, and
/// whether that cut it short. `fetch` sends the list's command with the
/// page's `StartNum` and `EndNum`; `read` takes one answer apart.
pub fn user_pages<T>(
    mut fetch: impl FnMut(Value) -> Result<Value, CliError>,
    read: impl Fn(&Value) -> Result<Vec<T>, CliError>,
) -> Result<(Vec<T>, bool), CliError> {
    let mut out = Vec::new();
    for page in 0..10 {
        let got = read(&fetch(json!({
            "StartNum": page * USER_PAGE + 1,
            "EndNum": (page + 1) * USER_PAGE,
        }))?)?;
        let n = got.len() as i64;
        out.extend(got);
        if n < USER_PAGE {
            return Ok((out, false));
        }
    }
    Ok((out, true))
}

/// An account the signed-in one follows.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Followed {
    pub user_id: i64,
    pub name: String,
    /// They follow the account too; none when the follower list was cut
    /// short and they are not in the part read.
    pub follows_you: Option<bool>,
}

/// The accounts `GetFollowListV2` lists. It answers `FollowList` as
/// `GetFansListV2` does, without `IsFollow`, so whether each follows back
/// comes from the follower list (`mark_follows_you`).
pub fn following(v: &Value) -> Result<Vec<Followed>, CliError> {
    const C: &str = "GetFollowListV2";
    list(v, "FollowList", C)?
        .iter()
        .map(|f| {
            Ok(Followed {
                user_id: id(f, "UserId", C)?,
                name: text(&f["NickName"]),
                follows_you: None,
            })
        })
        .collect()
}

/// Whether each followed account is among the followers. One missing from
/// a follower list cut short may be in the part not read: not known.
pub fn mark_follows_you(following: &mut [Followed], followers: &[Follower], followers_cut: bool) {
    let fans: std::collections::HashSet<i64> = followers.iter().map(|f| f.user_id).collect();
    for f in following {
        f.follows_you = if fans.contains(&f.user_id) {
            Some(true)
        } else if followers_cut {
            None
        } else {
            Some(false)
        };
    }
}

/// The `pixoo-community-following/v1` document.
pub fn following_doc(following: &[Followed], truncated: bool) -> Value {
    json!({"schema": "pixoo-community-following/v1", "following": following, "truncated": truncated})
}

/// The request `GetSomeoneInfoV2` takes for an account's profile.
pub fn profile_request(user_id: i64) -> Value {
    json!({"SomeOneUserId": user_id, "Language": "en"})
}

/// What another account's profile (`GetSomeoneInfoV2`) says about them and
/// the signed-in account.
#[derive(Debug, Clone, PartialEq)]
pub struct Someone {
    pub name: Option<String>,
    /// The signed-in account follows them (`IsFollow` 1); none when the
    /// answer leaves it out.
    pub following: Option<bool>,
    /// They follow the signed-in account. `Relation` is 1 when only you
    /// follow them, 2 when only they follow you and 3 both ways, as the
    /// app's message lists label it; none for anything else.
    pub follows_you: Option<bool>,
}

pub fn someone(v: &Value) -> Someone {
    Someone {
        name: Some(text(&v["NickName"])).filter(|n| !n.is_empty()),
        following: num(&v["IsFollow"]).map(|f| f == 1),
        follows_you: match num(&v["Relation"]) {
            Some(2 | 3) => Some(true),
            Some(0 | 1) => Some(false),
            _ => None,
        },
    }
}

/// `FollowExpertV2`'s fields, as the app's follow button sends them.
pub fn follow_body(user_id: i64, follow: bool) -> Value {
    json!({"IsFollow": i32::from(follow), "SomeOneUserId": user_id})
}

/// Follow (`follow`) or unfollow `user_id` as the signed-in account, as the
/// `pixoo-community-follow/v1` document. Their profile is read first:
/// already so, nothing is sent. Otherwise `FollowExpertV2` is sent (not
/// for a dry run) and the profile read again, so `confirmed` says whether
/// Divoom now shows it; `null` when that read fails or the profile does
/// not say, with `confirm_error` saying which.
/// A profile that still shows the old state comes back as the error
/// beside the document. `call` sends a cloud command.
pub fn follow(
    user_id: i64,
    follow: bool,
    dry_run: bool,
    call: impl Fn(&str, Value) -> Result<Value, CliError>,
) -> Result<(Value, Option<CliError>), CliError> {
    let before = someone(&call("GetSomeoneInfoV2", profile_request(user_id))?);
    let already = before.following == Some(follow);
    let mut doc = json!({
        "schema": "pixoo-community-follow/v1",
        "action": if follow { "follow" } else { "unfollow" },
        "user_id": user_id,
        "name": before.name,
        "dry_run": dry_run,
        "command": "FollowExpertV2",
        "request": follow_body(user_id, follow),
        "sent": false,
        "was_following": before.following,
        "following": before.following,
        "follows_you": before.follows_you,
        "confirmed": if dry_run { None } else { Some(already) },
        "confirm_error": null,
    });
    if dry_run || already {
        return Ok((doc, None));
    }
    call("FollowExpertV2", follow_body(user_id, follow))?;
    doc["sent"] = json!(true);
    let after = match call("GetSomeoneInfoV2", profile_request(user_id)) {
        Ok(v) => someone(&v),
        Err(e) => {
            doc["confirmed"] = Value::Null;
            doc["following"] = Value::Null;
            doc["confirm_error"] = json!(e.message());
            return Ok((doc, None));
        }
    };
    doc["following"] = json!(after.following);
    doc["follows_you"] = json!(after.follows_you);
    if after.name.is_some() {
        doc["name"] = json!(after.name);
    }
    doc["confirmed"] = json!(after.following.map(|f| f == follow));
    if after.following.is_none() {
        doc["confirm_error"] = json!("their profile does not say whether you follow them");
    }
    let error = (after.following == Some(!follow)).then(|| {
        CliError::Upstream(format!(
            "Divoom answered the {} as done, but its profile of user {user_id} still shows you {}",
            if follow { "follow" } else { "unfollow" },
            if follow {
                "not following them"
            } else {
                "following them"
            }
        ))
    });
    Ok((doc, error))
}

/// Longest bio sent. The app's box sets no limit; this one catches a file
/// pasted by mistake.
pub const MAX_BIO: usize = 500;

/// A bio as the command line takes it. Divoom shows every run of digits in
/// a bio as `***` ("Pixoo 64" became "Pixoo ***"), so text with digits is
/// refused unless `allow_digits`. Empty clears the bio, as emptying the
/// app's box does.
pub fn check_bio(bio: &str, allow_digits: bool) -> Result<&str, CliError> {
    let b = bio.trim();
    if b.chars().count() > MAX_BIO {
        return Err(CliError::Usage(format!(
            "the bio is {} characters; keep it under {MAX_BIO}",
            b.chars().count()
        )));
    }
    if !allow_digits && b.chars().any(|c| c.is_ascii_digit()) {
        return Err(CliError::Usage(
            "Divoom shows digits in a bio as `***` (\"Pixoo 64\" shows as \"Pixoo ***\"); spell numbers out (\"sixty-four\"), or pass --allow-digits to send them anyway".into(),
        ));
    }
    Ok(b)
}

/// `User/SetUserNewSign`'s fields, as the app's bio editor sends them: the
/// text alone. `NeedCheck` is in the answer, not the request.
pub fn bio_body(bio: &str) -> Value {
    json!({"UserNewSign": bio})
}

/// The bio in a `GetSomeoneInfoV2` answer; none sent is an empty one.
pub fn bio_of(v: &Value) -> String {
    text(&v["UserNewSign"])
}

/// Set the account's bio, as the `pixoo-community-bio/v1` document. The
/// profile is read first: a bio that already says `bio` is not sent again.
/// After sending (not for a dry run), it is read again and `status` says
/// what Divoom shows: `shown` (the new bio), `in_review` (the answer's
/// `NeedCheck` is 1, which the app explains as "submitted but need to be
/// reviewed before they can be displayed"), `unchanged` (still the old
/// one), `different` (something else, such as digits masked) or `unknown`
/// (the read failed, `read_error` says why). `me` is the signed-in account.
pub fn set_bio(
    me: i64,
    bio: &str,
    dry_run: bool,
    call: impl Fn(&str, Value) -> Result<Value, CliError>,
) -> Result<Value, CliError> {
    let previous = bio_of(&call("GetSomeoneInfoV2", profile_request(me))?);
    let already = previous == bio;
    let mut doc = json!({
        "schema": "pixoo-community-bio/v1",
        "action": "set",
        "text": bio,
        "dry_run": dry_run,
        "command": "User/SetUserNewSign",
        "request": bio_body(bio),
        "previous": previous,
        "sent": false,
        "in_review": null,
        "bio": previous,
        "status": if already { Some("shown") } else { None },
        "read_error": null,
    });
    if dry_run || already {
        return Ok(doc);
    }
    let answer = call("User/SetUserNewSign", bio_body(bio))?;
    doc["sent"] = json!(true);
    let in_review = num(&answer["NeedCheck"]).map(|n| n == 1);
    doc["in_review"] = json!(in_review);
    let shown = match call("GetSomeoneInfoV2", profile_request(me)) {
        Ok(v) => bio_of(&v),
        Err(e) => {
            doc["bio"] = Value::Null;
            doc["status"] = json!("unknown");
            doc["read_error"] = json!(e.message());
            return Ok(doc);
        }
    };
    let status = if shown == bio {
        "shown"
    } else if in_review == Some(true) {
        "in_review"
    } else if shown == previous {
        "unchanged"
    } else {
        "different"
    };
    doc["bio"] = json!(shown);
    doc["status"] = json!(status);
    Ok(doc)
}

/// A direct-message thread in `Message/GetConversationList`.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct Thread {
    /// Who the thread is with.
    pub user_id: i64,
    /// Their name, from their profile; none when it could not be read.
    pub name: Option<String>,
    /// When the last message was sent.
    pub date: Option<String>,
    /// The thread's last message, by either side: the answer does not say
    /// whose.
    pub last_message: String,
}

/// The threads of `Message/GetConversationList`, newest first. Its
/// `SendTime` is in milliseconds; it carries no names and no unread count.
pub fn threads(v: &Value) -> Result<Vec<Thread>, CliError> {
    const C: &str = "Message/GetConversationList";
    let mut out = list(v, "ConversationList", C)?
        .iter()
        .map(|t| {
            let at = num(&t["SendTime"]).filter(|ms| *ms > 0);
            Ok((
                at,
                Thread {
                    user_id: id(t, "TargetUserId", C)?,
                    name: None,
                    date: at
                        .and_then(|ms| jiff::Timestamp::from_second(ms / 1000).ok())
                        .map(|t| t.to_string()),
                    last_message: text(&t["Message"]),
                },
            ))
        })
        .collect::<Result<Vec<_>, CliError>>()?;
    out.sort_by_key(|(at, _)| std::cmp::Reverse(*at));
    Ok(out.into_iter().map(|(_, t)| t).collect())
}

/// Each thread's name, from the profile of whom it is with, as the app
/// names them. A profile that cannot be read leaves the name out, and its
/// user id is returned; an expired session fails at once.
pub fn name_threads(
    threads: &mut [Thread],
    profile: impl Fn(i64) -> Result<Value, CliError>,
) -> Result<Vec<i64>, CliError> {
    let mut unnamed = Vec::new();
    for t in threads {
        match profile(t.user_id) {
            Ok(v) => t.name = someone(&v).name,
            Err(e) if e.is_auth() => return Err(e),
            Err(_) => unnamed.push(t.user_id),
        }
    }
    Ok(unnamed)
}

/// The `pixoo-community-messages/v1` document: the threads listed, how many
/// there are, and whether the list was cut at `--limit`.
pub fn messages_doc(threads: &[Thread], total: usize) -> Value {
    json!({
        "schema": "pixoo-community-messages/v1",
        "threads": threads,
        "total": total,
        "truncated": threads.len() < total,
    })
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

    /// pixoo-studio's community watcher parses these documents:
    /// `followers[].user_id`, `name`, `followed_back`, `truncated`, and
    /// `unanswered[].gallery_id`, `comment_id`, `name`, `text`, `post`,
    /// `failed_posts` every five minutes, and `posts[].gallery_id`,
    /// `title`, `posted`, `likes`, `comments`, `views` and `follower_count`
    /// every hour. The social/v1 commands sit beside them, and `totals`
    /// was added after them; these keep their names, types and order.
    #[test]
    fn the_watchers_fields_keep_their_names_and_types() {
        let profile = fixture("community-someone-info.json");
        let mut p = posts(&fixture("community-uploads.json")).unwrap();
        p[2].posted = None;
        let doc = posts_doc(&p, &profile, false);
        let keys = |v: &Value| v.as_object().unwrap().keys().cloned().collect::<Vec<_>>();
        assert_eq!(
            keys(&doc),
            [
                "schema",
                "follower_count",
                "following_count",
                "like_count",
                "posts",
                "truncated",
                "totals"
            ]
        );
        assert_eq!(doc["schema"], "pixoo-community-posts/v1");
        assert!(doc["follower_count"].is_i64(), "{doc}");
        let rows = doc["posts"].as_array().unwrap();
        assert_eq!(rows.len(), 3);
        for row in rows {
            assert_eq!(
                keys(row),
                [
                    "gallery_id",
                    "title",
                    "likes",
                    "comments",
                    "views",
                    "private",
                    "file_id",
                    "posted"
                ],
                "{row}"
            );
            assert!(row["gallery_id"].is_i64(), "{row}");
            assert!(row["title"].is_string(), "{row}");
            assert!(
                row["posted"].is_string() || row["posted"].is_null(),
                "{row}"
            );
            for count in ["likes", "comments", "views"] {
                assert!(row[count].is_i64(), "{row}");
            }
        }
        assert!(rows[0]["posted"].is_string() && rows[2]["posted"].is_null());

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

    /// The fixture's thread as Divoom sends it, with `id` (a comment or a
    /// reply) liked by the account or not, and the post's author's likes
    /// the other way round, so the two fields cannot be mixed up.
    fn thread_with_like(comment_id: i64, liked: bool) -> Vec<Comment> {
        let mut v = fixture("community-comments.json");
        let mut found = 0;
        let mut mark = |c: &mut Value| {
            if num(&c["CommentId"]) == Some(comment_id) {
                c["IsLike"] = json!(i32::from(liked));
                c["AuthorLike"] = json!(i32::from(!liked));
                found += 1;
            }
        };
        for c in v["CommentList"].as_array_mut().unwrap() {
            mark(c);
            for r in c["CommentChildList"].as_array_mut().unwrap() {
                mark(r);
            }
        }
        assert_eq!(found, 1, "comment {comment_id} in the fixture");
        thread(&v, ME).unwrap()
    }

    #[test]
    fn a_like_is_sent_without_a_reply_and_read_back() {
        use std::cell::Cell;
        let never = |c: &str, _: Value| -> Result<Value, CliError> { panic!("sent {c}") };
        let reply_id = thread(&fixture("community-comments.json"), ME)
            .unwrap()
            .iter()
            .find_map(|c| c.replies.first())
            .unwrap()
            .comment_id;
        // A comment and a reply under one, liked and unliked.
        for id in [202, reply_id] {
            for want in [true, false] {
                let now = |liked: bool| move || Ok(thread_with_like(id, liked));
                // A dry run sends nothing and says what the state is.
                let (doc, e) = like(900001, id, want, true, now(!want), never).unwrap();
                assert!(e.is_none() && doc["sent"] == false && doc["confirmed"].is_null());
                assert_eq!(doc["was_liked"], !want);
                // Already so: nothing is sent.
                let (doc, e) = like(900001, id, want, false, now(want), never).unwrap();
                assert!(e.is_none() && doc["sent"] == false && doc["confirmed"] == true);
                assert_eq!(
                    (&doc["was_liked"], &doc["liked"]),
                    (&json!(want), &json!(want))
                );
                // One command and no reply; the thread read again says
                // whether it took.
                for takes in [true, false] {
                    let state = Cell::new(!want);
                    let (doc, e) = like(
                        900001,
                        id,
                        want,
                        false,
                        || Ok(thread_with_like(id, state.get())),
                        |c, body| {
                            assert_eq!(c, "CommentLikeV2");
                            assert_eq!(body, json!({"CommentId": id, "IsLike": i32::from(want)}));
                            state.set(takes == want);
                            Ok(json!({}))
                        },
                    )
                    .unwrap();
                    assert_eq!(
                        (&doc["sent"], &doc["confirmed"]),
                        (&json!(true), &json!(takes))
                    );
                    assert_eq!(doc["liked"], takes == want);
                    assert_eq!(e.map(|e| e.exit_code()), (!takes).then_some(5));
                }
            }
        }
        // A comment that is not there sends nothing.
        let t = || Ok(thread_with_like(202, false));
        let missing = like(900001, 999, true, false, t, never);
        assert_eq!(missing.unwrap_err().exit_code(), 4);

        // The like is sent; reading it back fails, or the comment is gone.
        for gone in [false, true] {
            let reads = Cell::new(0);
            let (doc, e) = like(
                900001,
                202,
                true,
                false,
                || {
                    reads.set(reads.get() + 1);
                    match (reads.get(), gone) {
                        (1, _) => Ok(thread_with_like(202, false)),
                        (_, true) => Ok(Vec::new()),
                        _ => Err(CliError::Upstream("HTTP 502".into())),
                    }
                },
                |_, _| Ok(json!({})),
            )
            .unwrap();
            assert!(e.is_none() && doc["sent"] == true);
            assert!(doc["confirmed"].is_null() && doc["liked"].is_null());
            let why = doc["confirm_error"].as_str().unwrap();
            assert!(
                why.contains(if gone { "no longer" } else { "HTTP 502" }),
                "{why}"
            );
        }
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

    fn ids(posts: &[Post]) -> Vec<i64> {
        posts.iter().map(|p| p.gallery_id).collect()
    }

    #[test]
    fn posts_sort_by_a_count_and_keep_the_newest_first_on_a_tie() {
        // 900001: 240 views, 12 likes, 6 comments; 900002: private, all 0;
        // 900003: 5 views, and 20 likes here.
        let mut base = posts(&fixture("community-uploads.json")).unwrap();
        base[2].likes = 20;
        let sorted = |order, public| {
            let mut p = base.clone();
            arrange(&mut p, order, public);
            ids(&p)
        };
        assert_eq!(sorted(PostOrder::Newest, false), [900001, 900002, 900003]);
        assert_eq!(sorted(PostOrder::Views, false), [900001, 900003, 900002]);
        assert_eq!(sorted(PostOrder::Likes, false), [900003, 900001, 900002]);
        // 900002 and 900003 both have no comments: newest first, as listed.
        assert_eq!(sorted(PostOrder::Comments, false), [900001, 900002, 900003]);
        assert_eq!(sorted(PostOrder::Newest, true), [900001, 900003]);
        assert_eq!(sorted(PostOrder::Likes, true), [900003, 900001]);
    }

    #[test]
    fn the_posts_document_totals_what_it_lists() {
        let profile = fixture("community-someone-info.json");
        let mut p = posts(&fixture("community-uploads.json")).unwrap();
        let doc = posts_doc(&p, &profile, false);
        assert_eq!(
            doc["totals"],
            json!({"posts": 3, "views": 245, "likes": 12, "comments": 6})
        );
        arrange(&mut p, PostOrder::Views, true);
        let doc = posts_doc(&p, &profile, false);
        assert_eq!(doc["totals"]["posts"], 2);
        assert_eq!(doc["follower_count"], 14);
        // No posts: zeros, not nulls.
        let doc = posts_doc(&[], &profile, false);
        assert_eq!(
            doc["totals"],
            json!({"posts": 0, "views": 0, "likes": 0, "comments": 0})
        );
    }

    #[test]
    fn user_lists_are_read_until_a_short_page() {
        // 230 users: three pages, the last one short.
        let page = |req: &Value| {
            let start = req["StartNum"].as_i64().unwrap();
            let users: Vec<Value> = (start..=req["EndNum"].as_i64().unwrap().min(230))
                .map(|u| json!({"UserId": 100000000 + u, "NickName": "viewer-01", "IsFollow": 1}))
                .collect();
            json!({"FollowList": users})
        };
        let mut asked = Vec::new();
        let (users, cut) = user_pages(
            |req| {
                asked.push((req["StartNum"].clone(), req["EndNum"].clone()));
                Ok(page(&req))
            },
            followers,
        )
        .unwrap();
        assert_eq!((users.len(), cut), (230, false));
        assert_eq!(
            asked,
            [
                (json!(1), json!(100)),
                (json!(101), json!(200)),
                (json!(201), json!(300))
            ]
        );
        // Full pages to the end: ten pages, then cut.
        let full = |req: Value| -> Result<Value, CliError> {
            let start = req["StartNum"].as_i64().unwrap();
            let users: Vec<Value> = (start..start + USER_PAGE)
                .map(|u| json!({"UserId": u, "NickName": "viewer-01"}))
                .collect();
            Ok(json!({"FollowList": users}))
        };
        let (users, cut) = user_pages(full, following).unwrap();
        assert_eq!((users.len(), cut), (1000, true));
        assert!(user_pages(|_| Err(CliError::Upstream("HTTP 502".into())), followers).is_err());
    }

    #[test]
    fn following_says_who_follows_you() {
        let mut f = following(&fixture("community-following.json")).unwrap();
        assert_eq!(
            f.iter().map(|f| f.user_id).collect::<Vec<_>>(),
            [100000015, 100000017]
        );
        assert!(f.iter().all(|f| f.follows_you.is_none()));
        // 100000015 is a follower; 100000017 is not.
        let fans = followers(&fixture("community-followers.json")).unwrap();
        mark_follows_you(&mut f, &fans, false);
        assert_eq!(
            f.iter().map(|f| f.follows_you).collect::<Vec<_>>(),
            [Some(true), Some(false)]
        );
        // With the follower list cut short, one not found may be past the cut.
        mark_follows_you(&mut f, &fans, true);
        assert_eq!(
            f.iter().map(|f| f.follows_you).collect::<Vec<_>>(),
            [Some(true), None]
        );
        let doc = following_doc(&f, false);
        assert_eq!(doc["schema"], "pixoo-community-following/v1");
        assert_eq!(doc["following"][1]["follows_you"], Value::Null);
        let mut bad = fixture("community-following.json");
        bad["FollowList"][0]
            .as_object_mut()
            .unwrap()
            .remove("UserId");
        assert!(following(&bad).is_err());
    }

    #[test]
    fn a_profile_says_whether_you_follow_each_other() {
        let them = someone(&fixture("community-someone-followed.json"));
        assert_eq!(
            them,
            Someone {
                name: Some("viewer-15".into()),
                following: Some(true),
                follows_you: Some(true),
            }
        );
        // The account's own profile: neither.
        let me = someone(&fixture("community-someone-info.json"));
        assert_eq!((me.following, me.follows_you), (Some(false), Some(false)));
        let mut v = fixture("community-someone-followed.json");
        v["Relation"] = json!(2);
        v["IsFollow"] = json!("0");
        let s = someone(&v);
        assert_eq!((s.following, s.follows_you), (Some(false), Some(true)));
        v["Relation"] = json!(4);
        v.as_object_mut().unwrap().remove("IsFollow");
        let s = someone(&v);
        assert_eq!((s.following, s.follows_you), (None, None));
    }

    /// A cloud for the follow tests: the profile of user 100000015 says
    /// `IsFollow` as `state` holds it, and `FollowExpertV2` sets it.
    fn follow_cloud<'a>(
        state: &'a std::cell::Cell<i64>,
        sent: &'a std::cell::RefCell<Vec<(String, Value)>>,
        apply: bool,
    ) -> impl Fn(&str, Value) -> Result<Value, CliError> + 'a {
        move |command, body| {
            sent.borrow_mut().push((command.to_string(), body.clone()));
            match command {
                "GetSomeoneInfoV2" => {
                    assert_eq!(body, profile_request(100000015));
                    let mut v = fixture("community-someone-followed.json");
                    v["IsFollow"] = json!(state.get());
                    v["Relation"] = json!(if state.get() == 1 { 3 } else { 2 });
                    Ok(v)
                }
                "FollowExpertV2" => {
                    if apply {
                        state.set(body["IsFollow"].as_i64().unwrap());
                    }
                    Ok(json!({"ReturnCode": 0, "ReturnMessage": ""}))
                }
                c => panic!("unexpected {c}"),
            }
        }
    }

    #[test]
    fn a_follow_is_sent_once_and_confirmed_from_their_profile() {
        use std::cell::{Cell, RefCell};
        let (state, sent) = (Cell::new(0), RefCell::new(Vec::new()));
        let (doc, error) =
            follow(100000015, true, false, follow_cloud(&state, &sent, true)).unwrap();
        assert!(error.is_none());
        assert_eq!(doc["schema"], "pixoo-community-follow/v1");
        assert_eq!(doc["action"], "follow");
        assert_eq!(doc["name"], "viewer-15");
        assert_eq!(
            (
                &doc["sent"],
                &doc["was_following"],
                &doc["following"],
                &doc["confirmed"]
            ),
            (&json!(true), &json!(false), &json!(true), &json!(true))
        );
        assert_eq!(doc["follows_you"], true);
        let commands: Vec<String> = sent.borrow().iter().map(|(c, _)| c.clone()).collect();
        assert_eq!(
            commands,
            ["GetSomeoneInfoV2", "FollowExpertV2", "GetSomeoneInfoV2"]
        );
        assert_eq!(
            sent.borrow()[1].1,
            json!({"IsFollow": 1, "SomeOneUserId": 100000015})
        );

        // Already following: nothing is sent, and that is confirmed.
        sent.borrow_mut().clear();
        let (doc, error) =
            follow(100000015, true, false, follow_cloud(&state, &sent, true)).unwrap();
        assert!(error.is_none());
        assert_eq!(
            (&doc["sent"], &doc["confirmed"]),
            (&json!(false), &json!(true))
        );
        assert_eq!(sent.borrow().len(), 1);

        // --undo unfollows with IsFollow 0.
        sent.borrow_mut().clear();
        let (doc, _) = follow(100000015, false, false, follow_cloud(&state, &sent, true)).unwrap();
        assert_eq!(doc["action"], "unfollow");
        assert_eq!(
            sent.borrow()[1].1,
            json!({"IsFollow": 0, "SomeOneUserId": 100000015})
        );
        assert_eq!(
            (&doc["following"], &doc["confirmed"]),
            (&json!(false), &json!(true))
        );
    }

    #[test]
    fn a_follow_dry_run_reads_and_sends_nothing() {
        use std::cell::{Cell, RefCell};
        let (state, sent) = (Cell::new(0), RefCell::new(Vec::new()));
        let (doc, error) =
            follow(100000015, true, true, follow_cloud(&state, &sent, true)).unwrap();
        assert!(error.is_none());
        assert_eq!(
            (&doc["dry_run"], &doc["sent"], &doc["confirmed"]),
            (&json!(true), &json!(false), &Value::Null)
        );
        assert_eq!(
            doc["request"],
            json!({"IsFollow": 1, "SomeOneUserId": 100000015})
        );
        assert_eq!(doc["command"], "FollowExpertV2");
        assert!(sent.borrow().iter().all(|(c, _)| c == "GetSomeoneInfoV2"));
    }

    #[test]
    fn a_follow_divoom_does_not_show_is_reported_not_claimed() {
        use std::cell::{Cell, RefCell};
        // Divoom answers 0, but the profile still shows the old state.
        let (state, sent) = (Cell::new(0), RefCell::new(Vec::new()));
        let (doc, error) =
            follow(100000015, true, false, follow_cloud(&state, &sent, false)).unwrap();
        assert_eq!(
            (&doc["sent"], &doc["confirmed"]),
            (&json!(true), &json!(false))
        );
        let e = error.unwrap();
        assert_eq!(e.exit_code(), 5);
        assert!(e.message().contains("still shows"), "{}", e.message());

        // The read after the follow fails: sent, and not confirmed either way.
        let calls = Cell::new(0);
        let (doc, error) = follow(100000015, true, false, |command, _| {
            calls.set(calls.get() + 1);
            match (command, calls.get()) {
                ("GetSomeoneInfoV2", 1) => Ok(fixture("community-someone-info.json")),
                ("FollowExpertV2", _) => Ok(json!({"ReturnCode": 0})),
                _ => Err(CliError::Upstream(
                    "Divoom's GetSomeoneInfoV2: HTTP 502".into(),
                )),
            }
        })
        .unwrap();
        assert!(error.is_none());
        assert_eq!(
            (&doc["sent"], &doc["confirmed"]),
            (&json!(true), &Value::Null)
        );
        assert!(doc["confirm_error"].as_str().unwrap().contains("502"));

        // The read after succeeds but carries no IsFollow: not confirmed, and said why.
        let calls = Cell::new(0);
        let (doc, error) = follow(100000015, true, false, |command, _| {
            calls.set(calls.get() + 1);
            match (command, calls.get()) {
                ("GetSomeoneInfoV2", 1) => Ok(fixture("community-someone-info.json")),
                ("FollowExpertV2", _) => Ok(json!({"ReturnCode": 0})),
                _ => {
                    let mut v = fixture("community-someone-followed.json");
                    v.as_object_mut().unwrap().remove("IsFollow");
                    Ok(v)
                }
            }
        })
        .unwrap();
        assert!(error.is_none());
        assert_eq!(
            (&doc["sent"], &doc["confirmed"], &doc["following"]),
            (&json!(true), &Value::Null, &Value::Null)
        );
        assert!(doc["confirm_error"]
            .as_str()
            .unwrap()
            .contains("does not say"));

        // A refused follow is the command's error, with nothing to confirm.
        let r = follow(100000015, true, false, |command, _| match command {
            "GetSomeoneInfoV2" => Ok(fixture("community-someone-info.json")),
            _ => Err(CliError::Upstream(
                "Divoom's FollowExpertV2 answered ReturnCode 1".into(),
            )),
        });
        assert_eq!(r.unwrap_err().exit_code(), 5);
    }

    #[test]
    fn a_bio_with_digits_is_refused_unless_allowed() {
        assert_eq!(
            check_bio("  Pixel art clocks  ", false).unwrap(),
            "Pixel art clocks"
        );
        let e = check_bio("Pixoo 64 faces", false).unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert!(e.message().contains("***"), "{}", e.message());
        assert!(e.message().contains("spell numbers out"), "{}", e.message());
        assert_eq!(check_bio("Pixoo 64 faces", true).unwrap(), "Pixoo 64 faces");
        // Empty clears it, as the app's box does.
        assert_eq!(check_bio("   ", false).unwrap(), "");
        assert!(check_bio(&"x".repeat(MAX_BIO + 1), false).is_err());
        assert!(check_bio(&"é".repeat(MAX_BIO), false).is_ok());
        assert_eq!(bio_body("Hi"), json!({"UserNewSign": "Hi"}));
    }

    /// A cloud for the bio tests: the account's profile shows `shown`, and
    /// `User/SetUserNewSign` answers the captured answer with `need_check`.
    fn bio_cloud<'a>(
        shown: &'a std::cell::RefCell<Vec<String>>,
        need_check: i64,
        sent: &'a std::cell::RefCell<Vec<(String, Value)>>,
    ) -> impl Fn(&str, Value) -> Result<Value, CliError> + 'a {
        move |command, body| {
            sent.borrow_mut().push((command.to_string(), body.clone()));
            match command {
                "GetSomeoneInfoV2" => {
                    assert_eq!(body, profile_request(ME));
                    let mut v = fixture("community-someone-info.json");
                    let mut s = shown.borrow_mut();
                    v["UserNewSign"] = json!(if s.len() > 1 {
                        s.remove(0)
                    } else {
                        s[0].clone()
                    });
                    Ok(v)
                }
                "User/SetUserNewSign" => {
                    let mut v = fixture("community-set-bio.json");
                    v["NeedCheck"] = json!(need_check);
                    Ok(v)
                }
                c => panic!("unexpected {c}"),
            }
        }
    }

    #[test]
    fn a_bio_is_read_back_and_reported_as_divoom_shows_it() {
        use std::cell::RefCell;
        let run = |reads: &[&str], need_check: i64, dry_run: bool| {
            let shown = RefCell::new(reads.iter().map(|s| s.to_string()).collect());
            let sent = RefCell::new(Vec::new());
            let doc = set_bio(
                ME,
                "Pixel art clocks",
                dry_run,
                bio_cloud(&shown, need_check, &sent),
            )
            .unwrap();
            let commands: Vec<String> = sent.borrow().iter().map(|(c, _)| c.clone()).collect();
            (doc, commands, sent.into_inner())
        };
        // Shown at once.
        let (doc, commands, sent) = run(&["Old bio.", "Pixel art clocks"], 0, false);
        assert_eq!(doc["status"], "shown");
        assert_eq!(
            (&doc["previous"], &doc["bio"]),
            (&json!("Old bio."), &json!("Pixel art clocks"))
        );
        assert_eq!(
            (&doc["sent"], &doc["in_review"]),
            (&json!(true), &json!(false))
        );
        assert_eq!(
            commands,
            [
                "GetSomeoneInfoV2",
                "User/SetUserNewSign",
                "GetSomeoneInfoV2"
            ]
        );
        assert_eq!(sent[1].1, json!({"UserNewSign": "Pixel art clocks"}));
        // Held for review: the old one still shows.
        let (doc, _, _) = run(&["Old bio.", "Old bio."], 1, false);
        assert_eq!(
            (&doc["status"], &doc["in_review"]),
            (&json!("in_review"), &json!(true))
        );
        assert_eq!(doc["bio"], "Old bio.");
        // Accepted, not held, and still the old one: said, not claimed.
        let (doc, _, _) = run(&["Old bio.", "Old bio."], 0, false);
        assert_eq!(doc["status"], "unchanged");
        // Something else, such as digits masked.
        let (doc, _, _) = run(&["Old bio.", "Pixel art ***"], 0, false);
        assert_eq!(
            (&doc["status"], &doc["bio"]),
            (&json!("different"), &json!("Pixel art ***"))
        );
        // Already says it: nothing sent.
        let (doc, commands, _) = run(&["Pixel art clocks"], 0, false);
        assert_eq!(
            (&doc["status"], &doc["sent"]),
            (&json!("shown"), &json!(false))
        );
        assert_eq!(commands, ["GetSomeoneInfoV2"]);
        // A dry run reads and sends nothing.
        let (doc, commands, _) = run(&["Old bio."], 0, true);
        assert_eq!(
            (&doc["status"], &doc["sent"], &doc["dry_run"]),
            (&Value::Null, &json!(false), &json!(true))
        );
        assert_eq!(doc["request"], json!({"UserNewSign": "Pixel art clocks"}));
        assert_eq!(commands, ["GetSomeoneInfoV2"]);
    }

    #[test]
    fn a_bio_that_cannot_be_read_back_is_unknown() {
        use std::cell::Cell;
        let calls = Cell::new(0);
        let doc = set_bio(ME, "Pixel art clocks", false, |command, _| {
            calls.set(calls.get() + 1);
            match (command, calls.get()) {
                ("GetSomeoneInfoV2", 1) => Ok(fixture("community-someone-info.json")),
                ("User/SetUserNewSign", _) => Ok(fixture("community-set-bio.json")),
                _ => Err(CliError::Upstream(
                    "Divoom's GetSomeoneInfoV2: HTTP 502".into(),
                )),
            }
        })
        .unwrap();
        assert_eq!(
            (&doc["status"], &doc["bio"], &doc["sent"]),
            (&json!("unknown"), &Value::Null, &json!(true))
        );
        assert!(doc["read_error"].as_str().unwrap().contains("502"));
        // The profile unreadable before: nothing is sent.
        let r = set_bio(ME, "x", false, |command, _| match command {
            "GetSomeoneInfoV2" => Err(CliError::Upstream("HTTP 502".into())),
            c => panic!("sent {c}"),
        });
        assert!(r.is_err());
    }

    #[test]
    fn message_threads_read_newest_first() {
        let v = fixture("community-conversations.json");
        let t = threads(&v).unwrap();
        assert_eq!(
            t.iter().map(|t| t.user_id).collect::<Vec<_>>(),
            [100000015, 100000017]
        );
        // SendTime is in milliseconds.
        assert_eq!(t[0].date.as_deref(), Some("2001-09-09T01:47:40Z"));
        assert_eq!(t[1].date.as_deref(), Some("2001-09-09T01:46:40Z"));
        assert!(t
            .iter()
            .all(|t| t.name.is_none() && !t.last_message.is_empty()));
        // Sent oldest first, still listed newest first.
        let mut rev = v.clone();
        rev["ConversationList"].as_array_mut().unwrap().reverse();
        assert_eq!(threads(&rev).unwrap(), t);
        let mut bad = v.clone();
        bad["ConversationList"][0]["TargetUserId"] = json!("");
        assert_eq!(threads(&bad).unwrap_err().exit_code(), 5);
        assert!(threads(&json!({"ReturnCode": 0})).is_err());
    }

    #[test]
    fn threads_are_named_from_profiles_that_can_be_read() {
        let mut t = threads(&fixture("community-conversations.json")).unwrap();
        let unnamed = name_threads(&mut t, |user| match user {
            100000015 => Ok(fixture("community-someone-followed.json")),
            _ => Err(CliError::Upstream("HTTP 502".into())),
        })
        .unwrap();
        assert_eq!(unnamed, [100000017]);
        assert_eq!(t[0].name.as_deref(), Some("viewer-15"));
        assert_eq!(t[1].name, None);
        // An expired session ends it.
        let r = name_threads(&mut t, |_| Err(CliError::Auth("expired".into())));
        assert_eq!(r.unwrap_err().exit_code(), 3);
        let doc = messages_doc(&t[..1], 2);
        assert_eq!(doc["schema"], "pixoo-community-messages/v1");
        assert_eq!(
            (&doc["total"], &doc["truncated"]),
            (&json!(2), &json!(true))
        );
        assert_eq!(doc["threads"][0]["last_message"], t[0].last_message);
    }
}
