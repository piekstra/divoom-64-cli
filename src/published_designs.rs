//! What `pixoo --profile <NAME> publish-design` has sent for each design, kept in
//! `state/published-designs.json`, so that running it again finishes only
//! what is left: an art version already posted is not posted again, and a
//! face already stored is shared from the same file.
//!
//! An art upload whose answer was lost may still have been posted. The next
//! run looks for it among the account's uploads before sending it again,
//! and sends it again only once it has stayed missing for [`LOOK_WINDOW_S`]
//! (as `publish-queue run` does). One refused as pixels the gallery already
//! has is looked for at once, at any age.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use pk_cli_core::{CliError, Reason};
use serde::{Deserialize, Serialize};

use crate::publishing::GalleryPost;

/// The layout this build writes; a newer one is refused, not overwritten.
pub const FILE_VERSION: u32 = 1;

/// How long an art upload whose answer was lost is looked for before it is
/// taken as never made: `publish-queue run`'s 8 minutes.
pub const LOOK_WINDOW_S: i64 = 8 * 60;
/// How much earlier than the upload a found post may say it was made, for
/// clocks that disagree.
const CLOCK_SLACK_S: i64 = 120;
/// How many uploads a page of the look holds, and how many pages it reads
/// after the gallery said it has the pixels. A lost answer's post is among
/// the first.
const PAGE: i64 = 100;
const PAGES_KNOWN: i64 = 10;

/// Kept per Divoom account (its `UserId`), since `auth login` can switch
/// accounts: what one account posted says nothing about another's profile.
#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub struct Record {
    #[serde(default)]
    pub version: u32,
    #[serde(default)]
    pub accounts: BTreeMap<String, AccountRecord>,
}

#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub struct AccountRecord {
    /// The account's sign-in name, for people reading the file.
    #[serde(default)]
    pub account: String,
    #[serde(default)]
    pub designs: BTreeMap<String, DesignRecord>,
}

impl Record {
    /// What `user_id` sent for `design`; empty when nothing.
    pub fn design(&self, user_id: i64, design: &str) -> DesignRecord {
        self.accounts
            .get(&user_id.to_string())
            .and_then(|a| a.designs.get(design))
            .cloned()
            .unwrap_or_default()
    }

    /// The one account the record holds, for a dry run, which reads no
    /// sign-in: `None` when it holds none or several.
    pub fn only_account(&self) -> Option<(i64, &AccountRecord)> {
        let mut it = self.accounts.iter();
        match (it.next(), it.next()) {
            (Some((id, a)), None) => id.parse().ok().map(|id| (id, a)),
            _ => None,
        }
    }

    /// `user_id`'s entry for `design`, made if missing.
    pub fn entry(&mut self, user_id: i64, account: &str, design: &str) -> &mut DesignRecord {
        let a = self.accounts.entry(user_id.to_string()).or_default();
        a.account = account.to_string();
        a.designs.entry(design.to_string()).or_default()
    }
}

#[derive(Debug, Default, Clone, PartialEq, Serialize, Deserialize)]
pub struct DesignRecord {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub art: Option<ArtRecord>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub face: Option<FaceRecord>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ArtState {
    /// Written before the upload is sent; found at the start of a run, the
    /// run that wrote it was cut off.
    Sending,
    /// The upload's answer was lost: it may be in the gallery.
    Unknown,
    Posted,
}

/// The art version's public post.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ArtRecord {
    pub state: ArtState,
    pub title: String,
    pub description: String,
    /// Unix seconds the upload was sent.
    pub sent_at: i64,
    /// The gallery refused this upload as pixels it already has, and the post
    /// was not found.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub refused: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub gallery_id: Option<i64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub file_id: Option<String>,
    #[serde(default)]
    pub in_review: bool,
    /// Found in the gallery after its answer was lost, rather than answered.
    #[serde(default)]
    pub found: bool,
}

impl ArtRecord {
    /// An upload about to be sent: until it is answered it is one whose answer
    /// was lost.
    pub fn sending(title: &str, description: &str, sent_at: i64) -> Self {
        Self {
            state: ArtState::Sending,
            title: title.into(),
            description: description.into(),
            sent_at,
            refused: false,
            gallery_id: None,
            file_id: None,
            in_review: false,
            found: false,
        }
    }

    /// This upload's answer was lost.
    pub fn lost(mut self) -> Self {
        self.state = ArtState::Unknown;
        self
    }

    /// The gallery has this upload's pixels already, so this try is not the
    /// one that made the post; one before it, or the app, did.
    pub fn refused(mut self) -> Self {
        self.state = ArtState::Unknown;
        self.refused = true;
        self
    }

    /// The gallery took this upload.
    pub fn posted(
        mut self,
        gallery_id: Option<i64>,
        file_id: Option<&str>,
        in_review: bool,
    ) -> Self {
        self.state = ArtState::Posted;
        self.refused = false;
        self.gallery_id = gallery_id;
        self.file_id = file_id.filter(|f| !f.is_empty()).map(str::to_string);
        self.in_review = in_review;
        self
    }

    /// Posted as `p`, which a look found.
    pub fn found(self, p: &GalleryPost) -> Self {
        Self {
            found: true,
            ..self.posted(Some(p.gallery_id), Some(&p.file_id), false)
        }
    }

    /// Looks for the upload's post among the account's, newest first.
    /// `fetch` reads the posts from one number to another, counted from 1.
    /// With the answer lost, the post is as old as the upload and among the
    /// newest. With the upload refused it can be of any age, as a lost answer
    /// before it does not say that try made the post, so older pages are read
    /// too; of two alike the newest is taken.
    pub fn look(
        &self,
        mut fetch: impl FnMut(i64, i64) -> Result<Vec<GalleryPost>, CliError>,
    ) -> Result<Looked, CliError> {
        let (since, pages) = match self.refused {
            true => (None, PAGES_KNOWN),
            false => (Some(self.sent_at), 1),
        };
        let mut read = 0;
        for page in 0..pages {
            let posts = fetch(page * PAGE + 1, (page + 1) * PAGE)?;
            read += posts.len();
            match find_art(&posts, &self.title, &self.description, since) {
                Ok(Some(p)) => return Ok(Looked::Found(p)),
                Ok(None) => {}
                Err(unclear) => return Ok(Looked::Unclear(unclear)),
            }
            if (posts.len() as i64) < PAGE {
                return Ok(Looked::Missing { read, cut: false });
            }
        }
        Ok(Looked::Missing { read, cut: true })
    }
}

/// What to keep of an art upload that failed for `reason`, sent as `sending`
/// after `before`. One whose answer was lost, or that the gallery refused as
/// pixels it has, is looked for next. Any other posted nothing, so what was known
/// before still is.
pub fn after_failed_upload(
    before: Option<&ArtRecord>,
    sending: ArtRecord,
    reason: Option<Reason>,
) -> AfterFailure {
    let (keep, look) = match reason {
        Some(r) if r == crate::gallery::OUTCOME_UNKNOWN => (Some(sending.lost()), false),
        Some(r) if r == crate::gallery::ALREADY_POSTED => (Some(sending.refused()), true),
        _ => (before.cloned(), false),
    };
    AfterFailure {
        look_now: keep.clone().filter(|_| look),
        keep,
    }
}

/// What [`ArtRecord::look`] saw.
#[derive(Debug, PartialEq)]
pub enum Looked {
    Found(GalleryPost),
    /// Not among the newest `read`; `cut` when there are older ones it left.
    Missing {
        read: usize,
        cut: bool,
    },
    /// It cannot be decided, and no later look can either.
    Unclear(Unclear),
}

/// The gallery lists a post with the art's title that leaves out what is
/// needed to tell whether it is the art's.
#[derive(Debug, Clone, PartialEq)]
pub struct Unclear {
    pub gallery_id: i64,
}

impl std::fmt::Display for Unclear {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(
            f,
            "the gallery lists post {} with the art's title but without its description or date, \
             so whether it is this upload cannot be told",
            self.gallery_id
        )
    }
}

/// What a failed upload leaves ([`after_failed_upload`]).
#[derive(Debug, PartialEq)]
pub struct AfterFailure {
    /// The record to save.
    pub keep: Option<ArtRecord>,
    /// The gallery refused this upload as pixels it has, so the post is there
    /// and listed by now: the record to look with. `None` for any other
    /// failure, also when an upload before this one was refused.
    pub look_now: Option<ArtRecord>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum FaceState {
    /// The picture is on the file host; the share is still to send.
    Stored,
    /// Written before the share is sent.
    Sharing,
    /// The share's answer was lost: Divoom may have it.
    ShareUnknown,
    Shared,
}

/// The clock face's picture, stored without a gallery post, and its share.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct FaceRecord {
    pub state: FaceState,
    pub file_id: String,
    pub stored_at: i64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shared_at: Option<i64>,
}

fn path(dir: &Path) -> PathBuf {
    dir.join("published-designs.json")
}

/// The record in `dir`; empty when there is none yet. A file this build
/// cannot read is an error, not an empty record: what it holds is kept.
pub fn read(dir: &Path) -> Result<Record, CliError> {
    let p = path(dir);
    let text = match std::fs::read_to_string(&p) {
        Ok(text) => text,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(Record::default()),
        Err(e) => return Err(CliError::Other(format!("reading {}: {e}", p.display()))),
    };
    let unreadable = |why: String| {
        CliError::Other(format!(
            "{} could not be read ({why}); fix or move it before publishing a design",
            p.display()
        ))
    };
    let v: serde_json::Value =
        serde_json::from_str(&text).map_err(|e| unreadable(e.to_string()))?;
    let version = v["version"].as_u64().unwrap_or(0);
    if version > FILE_VERSION as u64 {
        return Err(CliError::Other(format!(
            "{} was written by a newer pixoo (layout {version}; this build reads {FILE_VERSION}); \
             use that build, or upgrade this one",
            p.display()
        )));
    }
    serde_json::from_value(v).map_err(|e| unreadable(e.to_string()))
}

/// Read, change and write the record as one step, under a lock, written
/// whole or not at all.
pub fn update<R>(
    dir: &Path,
    change: impl FnOnce(&mut Record) -> Result<R, CliError>,
) -> Result<R, CliError> {
    std::fs::create_dir_all(dir)
        .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    let lock_path = dir.join("published-designs.lock");
    let lock = std::fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(&lock_path)
        .map_err(|e| CliError::Other(format!("opening {}: {e}", lock_path.display())))?;
    lock.lock()
        .map_err(|e| CliError::Other(format!("locking {}: {e}", lock_path.display())))?;
    let mut r = read(dir)?;
    let out = change(&mut r)?;
    r.version = FILE_VERSION;
    let p = path(dir);
    let tmp = p.with_extension(format!("json.{}.tmp", std::process::id()));
    let written = std::fs::write(
        &tmp,
        serde_json::to_vec_pretty(&r).expect("the record serializes"),
    )
    .and_then(|_| std::fs::rename(&tmp, &p));
    if written.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    written.map_err(|e| CliError::Other(format!("writing {}: {e}", p.display())))?;
    Ok(out)
}

/// What a run does about the art version, from its record.
#[derive(Debug, Clone, PartialEq)]
pub enum ArtNext {
    /// Send it.
    Post,
    /// It is posted: nothing to send.
    Done,
    /// Its last answer was lost, or it was refused as pixels the gallery
    /// already has: look among the account's uploads first.
    Look,
}

pub fn art_next(rec: Option<&ArtRecord>, again: bool) -> ArtNext {
    match rec {
        _ if again => ArtNext::Post,
        None => ArtNext::Post,
        Some(a) => match a.state {
            ArtState::Posted => ArtNext::Done,
            ArtState::Sending | ArtState::Unknown => ArtNext::Look,
        },
    }
}

/// After a look that did not find the post: send it again once it has
/// stayed missing [`LOOK_WINDOW_S`] since `sent_at`, else `Err(until)`, the
/// time from which it is taken as never made.
pub fn after_missing_look(sent_at: i64, now: i64) -> Result<(), i64> {
    let until = sent_at.saturating_add(LOOK_WINDOW_S);
    if now >= until {
        Ok(())
    } else {
        Err(until)
    }
}

/// The account's post that is the art upload: public, with its title and
/// description, made no earlier than `since` when that is known. The
/// gallery lists no pixel hash, so posts alike in all of these cannot be
/// told apart; the newest is taken. An error when a post with its title
/// leaves out what is needed to tell.
pub fn find_art(
    posts: &[GalleryPost],
    title: &str,
    description: &str,
    since: Option<i64>,
) -> Result<Option<GalleryPost>, Unclear> {
    let mut found: Option<&GalleryPost> = None;
    for p in posts {
        if p.title != title || p.private {
            continue;
        }
        if since
            .zip(p.posted)
            .is_some_and(|(since, t)| t < since - CLOCK_SLACK_S)
        {
            continue;
        }
        let dated = since.is_none() || p.posted.is_some();
        let Some(d) = p.description.as_ref().filter(|_| dated) else {
            return Err(Unclear {
                gallery_id: p.gallery_id,
            });
        };
        if d.trim() == description.trim() && found.is_none_or(|f| p.posted > f.posted) {
            found = Some(p);
        }
    }
    Ok(found.cloned())
}

/// What a run does about the face, from its record.
#[derive(Debug, Clone, PartialEq)]
pub enum FaceNext {
    /// Store the picture, then share it.
    Store,
    /// The picture is stored: share it.
    Share { file_id: String },
    /// It is shared: nothing to send.
    Done,
    /// The last share's answer was lost: Divoom may have it, and no command
    /// reads a share back. `--again` shares it again.
    Unknown,
}

/// Where a face record goes when its share fails: a lost answer
/// (`outcome_unknown`) may have reached Divoom; any other failure did not.
pub fn after_share_error(e: &CliError) -> FaceState {
    if e.reason() == Some(crate::gallery::OUTCOME_UNKNOWN) {
        FaceState::ShareUnknown
    } else {
        FaceState::Stored
    }
}

pub fn face_next(rec: Option<&FaceRecord>, again: bool) -> FaceNext {
    match rec {
        None => FaceNext::Store,
        Some(f) => match f.state {
            FaceState::Shared | FaceState::ShareUnknown | FaceState::Sharing if again => {
                FaceNext::Share {
                    file_id: f.file_id.clone(),
                }
            }
            FaceState::Shared => FaceNext::Done,
            FaceState::Sharing | FaceState::ShareUnknown => FaceNext::Unknown,
            FaceState::Stored => FaceNext::Share {
                file_id: f.file_id.clone(),
            },
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn art(state: ArtState) -> ArtRecord {
        ArtRecord {
            state,
            title: "Snow Globe".into(),
            description: "A globe on a sill. #snow".into(),
            sent_at: 1_000_000,
            refused: false,
            gallery_id: None,
            file_id: None,
            in_review: false,
            found: false,
        }
    }

    fn post(
        id: i64,
        title: &str,
        description: Option<&str>,
        posted: Option<i64>,
        private: bool,
    ) -> GalleryPost {
        GalleryPost {
            gallery_id: id,
            title: title.into(),
            description: description.map(str::to_string),
            private,
            file_id: format!("group1/M00/{id}"),
            posted,
        }
    }

    #[test]
    fn the_art_goes_once_unless_again_and_a_lost_answer_is_looked_for_first() {
        assert_eq!(art_next(None, false), ArtNext::Post);
        assert_eq!(art_next(Some(&art(ArtState::Posted)), false), ArtNext::Done);
        assert_eq!(art_next(Some(&art(ArtState::Posted)), true), ArtNext::Post);
        for s in [ArtState::Sending, ArtState::Unknown] {
            assert_eq!(art_next(Some(&art(s)), false), ArtNext::Look);
        }
        assert_eq!(
            after_missing_look(1_000_000, 1_000_000 + 60),
            Err(1_000_000 + LOOK_WINDOW_S)
        );
        assert_eq!(
            after_missing_look(1_000_000, 1_000_000 + LOOK_WINDOW_S),
            Ok(())
        );
    }

    #[test]
    fn a_lost_upload_is_found_by_title_description_visibility_and_date() {
        let sent = 1_000_000;
        let d = "A globe on a sill. #snow";
        let posts = vec![
            post(1, "Snow Globe", Some(d), Some(sent - 3_600), false), // older: another post
            post(2, "Snow Globe", Some(d), Some(sent + 30), true),     // private
            post(3, "Snow Globe", Some("Other words"), Some(sent + 30), false),
            post(4, "Other", Some(d), Some(sent + 30), false),
            post(5, "Snow Globe", Some(d), Some(sent + 40), false),
            post(6, "Snow Globe", Some(d), Some(sent - 60), false), // within the clock slack
        ];
        assert_eq!(
            find_art(&posts, "Snow Globe", d, Some(sent))
                .unwrap()
                .unwrap()
                .gallery_id,
            5
        );
        assert!(find_art(&posts[..4], "Snow Globe", d, Some(sent))
            .unwrap()
            .is_none());
        // A post with the title but no description cannot be ruled in or out.
        let vague = vec![post(7, "Snow Globe", None, Some(sent + 5), false)];
        assert!(find_art(&vague, "Snow Globe", d, Some(sent)).is_err());
        assert!(find_art(&vague, "Snow Globe", d, None).is_err());
    }

    const D: &str = "A globe on a sill. #snow";
    const T: i64 = 1_000_000;

    fn sending(at: i64) -> ArtRecord {
        ArtRecord::sending("Snow Globe", D, at)
    }

    fn look(rec: &ArtRecord, posts: &[GalleryPost]) -> Looked {
        let page = |from: i64, to: i64| {
            let end = (to as usize).min(posts.len());
            Ok(posts[(from as usize - 1).min(end)..end].to_vec())
        };
        rec.look(page).unwrap()
    }

    fn found(l: Looked) -> Option<i64> {
        match l {
            Looked::Found(p) => Some(p.gallery_id),
            Looked::Missing { .. } | Looked::Unclear(_) => None,
        }
    }

    /// The answer was lost, the post stayed unlisted past the window, and the
    /// upload sent again was refused: the post is older than that upload, and the
    /// newest one alike.
    #[test]
    fn a_refused_upload_finds_the_post_of_an_earlier_lost_try() {
        let posts = [
            post(2, "Snow Globe", Some(D), Some(T + 5), false),
            post(1, "Snow Globe", Some(D), Some(T - 9_000), false),
        ];
        // Cut off or lost, it is as old as the upload itself.
        assert_eq!(found(look(&sending(T + 900).lost(), &posts)), None);
        let refused = sending(T + 900).refused();
        assert_eq!(found(look(&refused, &posts)), Some(2));
        let done = refused.found(&posts[0]);
        assert_eq!(art_next(Some(&done), false), ArtNext::Done);
        assert_eq!((done.gallery_id, done.found), (Some(2), true));
        assert!(!done.refused);
    }

    /// The post was made in the app, by a record since lost, or is the one
    /// `--again` sent once more: it can be of any age, also when a try whose
    /// answer was lost came in between and posted nothing.
    #[test]
    fn a_refused_upload_finds_a_post_made_elsewhere() {
        let posts = [post(1, "Snow Globe", Some(D), Some(T - 900_000), false)];
        let lost = sending(T).lost();
        for before in [None, Some(art(ArtState::Posted)), Some(lost)] {
            let reason = Some(crate::gallery::ALREADY_POSTED);
            let after = after_failed_upload(before.as_ref(), sending(T + 900), reason);
            let refused = after.look_now.unwrap();
            assert_eq!(found(look(&refused, &posts)), Some(1));
        }
        // A plain lost answer takes no older post for its own.
        assert_eq!(found(look(&sending(T).lost(), &posts)), None);
        // Other words, or a private post, are not it.
        for other in [
            post(1, "Snow Globe", Some("Other words"), Some(T), false),
            post(1, "Snow Globe", Some(D), Some(T), true),
        ] {
            let missing = Looked::Missing {
                read: 1,
                cut: false,
            };
            assert_eq!(look(&sending(T).refused(), &[other]), missing);
        }
    }

    /// A post that leaves out what is needed to tell is no failure of the look,
    /// which a later run would get past: it is the answer.
    #[test]
    fn a_post_that_cannot_be_told_is_an_answer_and_a_failed_look_an_error() {
        let vague = [post(7, "Snow Globe", None, Some(T), false)];
        for rec in [sending(T).refused(), sending(T).lost()] {
            assert_eq!(
                look(&rec, &vague),
                Looked::Unclear(Unclear { gallery_id: 7 })
            );
            let offline = |_, _| Err(CliError::Upstream("offline".into()));
            assert_eq!(rec.look(offline).unwrap_err().message(), "offline");
        }
    }

    #[test]
    fn a_refused_uploads_look_reads_older_pages_up_to_a_limit() {
        let mut posts: Vec<_> = (0..1_200)
            .map(|n| post(n, "Other", Some(D), Some(T - n), false))
            .collect();
        posts[250].title = "Snow Globe".into();
        let refused = sending(T).refused();
        assert_eq!(found(look(&refused, &posts)), Some(250));
        assert_eq!(
            look(&sending(T).lost(), &posts),
            Looked::Missing {
                read: 100,
                cut: true
            }
        );
        posts[250].title = "Other".into();
        posts[1_100].title = "Snow Globe".into();
        let cut = Looked::Missing {
            read: 1_000,
            cut: true,
        };
        assert_eq!(look(&refused, &posts), cut);
    }

    /// What is kept after a failure, and whether to look now, with no record
    /// before it, one whose answer was lost, one refused and one posted. Only
    /// this upload's refusal is a reason to look: a rate limit or a sign-in error
    /// after an earlier one keeps its own message.
    #[test]
    fn a_failed_upload_keeps_what_is_still_known() {
        use crate::gallery::{ALREADY_POSTED, NOT_SENT, OUTCOME_UNKNOWN, RATE_LIMITED};
        for before in [
            None,
            Some(sending(T).lost()),
            Some(sending(T).refused()),
            Some(art(ArtState::Posted)),
        ] {
            let after = |reason| after_failed_upload(before.as_ref(), sending(T + 900), reason);
            let lost = after(Some(OUTCOME_UNKNOWN));
            assert_eq!(lost.keep, Some(sending(T + 900).lost()));
            assert_eq!(lost.look_now, None);
            let refused = after(Some(ALREADY_POSTED));
            assert_eq!(refused.keep, Some(sending(T + 900).refused()));
            assert_eq!(refused.look_now, refused.keep);
            let signed_out = Some(Reason::CredentialRefused);
            for nothing_sent in [Some(RATE_LIMITED), Some(NOT_SENT), signed_out, None] {
                let after = after(nothing_sent);
                assert_eq!((after.keep, after.look_now), (before.clone(), None));
            }
        }
        // Taken, after all: nothing of the refusal is left, and no empty id.
        let posted = sending(T).refused().posted(Some(5), Some(""), true);
        assert_eq!((posted.state, posted.refused), (ArtState::Posted, false));
        assert_eq!((posted.file_id, posted.in_review), (None, true));
    }

    /// The field is beside those 0.1.0 reads, which ignores others, and a file it
    /// wrote does not have it.
    #[test]
    fn an_earlier_builds_record_reads_and_its_refusal_looks_at_any_age() {
        let text = format!(
            r#"{{"state":"unknown","title":"Snow Globe","description":"{D}","sent_at":{T},
                "in_review":false,"found":false}}"#
        );
        let old: ArtRecord = serde_json::from_str(&text).unwrap();
        assert!(!old.refused);
        let posts = [post(1, "Snow Globe", Some(D), Some(T - 900_000), false)];
        assert_eq!(found(look(&old, &posts)), None);
        let v = serde_json::to_value(art(ArtState::Posted)).unwrap();
        assert_eq!(v["state"], "posted");
        assert!(v.get("refused").is_none());
    }

    #[test]
    fn the_face_is_stored_once_and_shared_once_unless_again() {
        let f = |state| FaceRecord {
            state,
            file_id: "group9/M09/ab".into(),
            stored_at: 1,
            shared_at: None,
        };
        assert_eq!(face_next(None, false), FaceNext::Store);
        assert_eq!(face_next(None, true), FaceNext::Store);
        let share = FaceNext::Share {
            file_id: "group9/M09/ab".into(),
        };
        assert_eq!(face_next(Some(&f(FaceState::Stored)), false), share);
        assert_eq!(
            face_next(Some(&f(FaceState::Shared)), false),
            FaceNext::Done
        );
        assert_eq!(face_next(Some(&f(FaceState::Shared)), true), share);
        for s in [FaceState::Sharing, FaceState::ShareUnknown] {
            assert_eq!(face_next(Some(&f(s)), false), FaceNext::Unknown);
            assert_eq!(face_next(Some(&f(s)), true), share);
        }
    }

    #[test]
    fn a_share_whose_answer_was_lost_is_not_taken_as_unsent() {
        let lost = CliError::Upstream("x".into()).because(crate::gallery::OUTCOME_UNKNOWN);
        assert_eq!(after_share_error(&lost), FaceState::ShareUnknown);
        assert_eq!(
            after_share_error(&CliError::Upstream("refused".into())),
            FaceState::Stored
        );
        assert_eq!(
            after_share_error(&CliError::Auth("expired".into())),
            FaceState::Stored
        );
    }

    #[test]
    fn the_record_is_written_whole_and_read_back() {
        let dir = std::env::temp_dir().join(format!("pixoo-designs-record-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        update(&dir, |r| {
            r.entry(42, "owner@example.com", "snow-globe").art = Some(art(ArtState::Unknown));
            Ok(())
        })
        .unwrap();
        let r = read(&dir).unwrap();
        assert_eq!(r.version, FILE_VERSION);
        assert_eq!(
            r.design(42, "snow-globe").art.unwrap().state,
            ArtState::Unknown
        );
        // Another account has sent nothing.
        assert_eq!(r.design(43, "snow-globe"), DesignRecord::default());
        assert_eq!(
            r.only_account().map(|(id, a)| (id, a.account.as_str())),
            Some((42, "owner@example.com"))
        );
        let text = std::fs::read_to_string(dir.join("published-designs.json")).unwrap();
        assert!(text.contains("\"state\": \"unknown\""), "{text}");
        std::fs::write(dir.join("published-designs.json"), r#"{"version": 99}"#).unwrap();
        assert!(
            read(&dir).is_err(),
            "a newer layout is refused, not overwritten"
        );
        let _ = std::fs::remove_dir_all(&dir);
    }
}
