//! Publishing paced for the gallery's limit.
//!
//! The gallery refuses an account that posts too often (`ReturnCode` 19,
//! error reason `rate_limited`) and says neither the limit nor when the
//! refusal lifts; docs/divoom-cloud.md ("Publishing limits") has what has been
//! seen. So the CLI keeps its own record in `state/publish-queue.json`: when
//! the last post went up, when the gallery last refused one and how long to
//! stay off after it, and the posts waiting their turn. `publish` and
//! `publish-queue run` both keep it, so neither posts into a refusal the
//! other has just met. The limit is the gallery's per account, so the
//! record is kept per Divoom user id.
//! Each queued post names the profile it was queued under, and only a
//! `publish-queue run` of that profile posts it. It also names the Divoom
//! account, as soon as that is known, since a profile can be signed in
//! again as another one.

use crate::account::PF;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use pk_cli_core::{CliError, Reason};
use serde::{Deserialize, Serialize};

use crate::gallery::{self, Publication};

pub const SCHEMA: &str = "pixoo-publish-queue/v1";

/// The layout of `publish-queue.json` this build writes. A file from a
/// newer build is refused rather than misread or rewritten without what
/// this build does not know. Layout 2 added each job's profile and account
/// and a pace per account. A build that knows only layout 1 would post every
/// job as its one sign-in, so it must refuse the file.
const FILE_VERSION: u32 = 2;

/// The longest `--gap` or `--linger`.
pub const MAX_DURATION_S: u64 = 7 * 24 * 60 * 60;

/// The default time between two posts from the queue.
pub const GAP_S: u64 = 5 * 60;
/// How long to stay off after a refusal. Each refusal in a row doubles it,
/// up to [`MAX_BACKOFF_S`]; a post that goes up starts it over.
pub const FIRST_BACKOFF_S: u64 = 20 * 60;
pub const MAX_BACKOFF_S: u64 = 2 * 60 * 60;
/// A post that never left (no connection) is tried this many times more,
/// a minute apart, before the queue stops on it.
const NOT_SENT_RETRIES: u32 = 3;
const NOT_SENT_WAIT_S: u64 = 60;

/// When one account last posted, and the gallery's last refusal.
#[derive(Debug, Default, Clone, PartialEq, Serialize, Deserialize)]
pub struct Pace {
    /// Unix seconds of the last post the gallery took.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub last_post: Option<i64>,
    /// Unix seconds of the gallery's last refusal for posting too often,
    /// with no post taken since.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub refused_at: Option<i64>,
    /// How long after that refusal to try again.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub backoff_s: Option<u64>,
}

impl Pace {
    fn is_empty(&self) -> bool {
        *self == Pace::default()
    }

    pub fn posted(&mut self, now: i64) {
        *self = Pace {
            last_post: Some(now),
            refused_at: None,
            backoff_s: None,
        };
    }

    /// A post found in the gallery, made at `at`, rather than one just
    /// sent: it is the last post only when it is later than the one on
    /// record, and lifts a refusal only when it was made after it.
    pub fn found(&mut self, at: i64) {
        self.last_post = Some(self.last_post.map_or(at, |l| l.max(at)));
        if self.refused_at.is_some_and(|r| r <= at) {
            self.refused_at = None;
            self.backoff_s = None;
        }
    }

    /// The gallery refused a post as too frequent: stay off for twice as
    /// long as after the refusal before (the first time, 20 minutes).
    /// Returns the wait.
    pub fn refused(&mut self, now: i64) -> u64 {
        let wait = match (self.refused_at, self.backoff_s) {
            (Some(_), Some(b)) => b.saturating_mul(2).clamp(FIRST_BACKOFF_S, MAX_BACKOFF_S),
            _ => FIRST_BACKOFF_S,
        };
        self.refused_at = Some(now);
        self.backoff_s = Some(wait);
        wait
    }

    /// Until when to stay off after the last refusal; None with none on
    /// record. A hand-edited wait counts for at most two hours.
    pub fn held_until(&self) -> Option<i64> {
        let at = self.refused_at?;
        let wait = self.backoff_s.unwrap_or(FIRST_BACKOFF_S).min(MAX_BACKOFF_S);
        Some(at.saturating_add(wait as i64))
    }

    /// The earliest the next post should go: `gap` after the last one, and
    /// not while a refusal holds.
    pub fn next_post(&self, gap: u64) -> i64 {
        let gap = gap.min(MAX_DURATION_S) as i64;
        let after_last = self.last_post.map_or(i64::MIN, |t| t.saturating_add(gap));
        after_last.max(self.held_until().unwrap_or(i64::MIN))
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum JobState {
    /// Waiting its turn.
    Queued,
    /// Being uploaded. A job found in this state by the next run was cut
    /// off mid-upload, so its outcome is unknown.
    Sending,
    /// Posted; the face share it asks for has not gone yet.
    Posted,
    /// Posted, and shared when it asked to be.
    Done,
    /// The upload may or may not have landed. Look in the Divoom app, then
    /// `retry` it or `remove` it.
    Unknown,
    /// Refused for a reason other than the limit (`error` says which).
    /// `retry` it once fixed, or `remove` it.
    Failed,
}

impl JobState {
    pub fn as_str(self) -> &'static str {
        match self {
            JobState::Queued => "queued",
            JobState::Sending => "sending",
            JobState::Posted => "posted",
            JobState::Done => "done",
            JobState::Unknown => "unknown",
            JobState::Failed => "failed",
        }
    }
}

/// A face to share once the post is up, as `face share` takes it. A value
/// in `changes` may hold `{file_id}`, the post's FileId.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Share {
    pub face: u32,
    pub name: String,
    pub description: String,
    #[serde(default)]
    pub changes: Vec<String>,
}

impl Share {
    /// The changes with `{file_id}` filled in.
    pub fn changes_for(&self, file_id: &str) -> Vec<String> {
        self.changes
            .iter()
            .map(|c| c.replace("{file_id}", file_id))
            .collect()
    }

    pub fn needs_file_id(&self) -> bool {
        self.changes.iter().any(|c| c.contains("{file_id}"))
    }
}

/// One post waiting its turn, encoded when it was added: the check ran
/// then, and the queue sends exactly those frames.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Job {
    pub id: u32,
    /// The profile it was queued under, which alone may post it, by its
    /// storage name: a rename leaves it, and no later profile has it. For a
    /// profile from before storage names that is the name it had then. `None`
    /// for one queued before profiles: the profile that adopted the sign-in of
    /// then posts it. `account::shown` gives the name to show.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub profile: Option<String>,
    /// The Divoom account (user id) it is for: the one the profile was
    /// signed in to when it was queued, or, when that was not known then,
    /// the first one seen since. A run signed in to another refuses it.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_id: Option<i64>,
    pub added_at: String,
    /// What it was made from, as given.
    pub source: String,
    pub title: String,
    pub description: String,
    pub category: u8,
    pub private: bool,
    pub locked: bool,
    pub frames: usize,
    pub md5: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub share: Option<Share>,
    pub state: JobState,
    /// Uploads tried, refusals included.
    #[serde(default)]
    pub tries: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub gallery_id: Option<i64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub file_id: Option<String>,
    /// The gallery holds it for review.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub in_review: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub done_at: Option<String>,
}

impl Job {
    /// Whether anything is left to do for it, a look by a person included.
    pub fn waits(&self) -> bool {
        self.state != JobState::Done
    }

    /// Whether a run would send something for it.
    fn goes(&self) -> bool {
        matches!(self.state, JobState::Queued | JobState::Posted)
    }

    pub fn publication(&self) -> Publication {
        Publication {
            title: self.title.clone(),
            description: self.description.clone(),
            category: self.category,
            private: self.private,
            locked: self.locked,
        }
    }
}

/// What `add` takes: the post, encoded, and what to do after it.
pub struct NewJob {
    pub source: String,
    pub publication: Publication,
    pub frames: usize,
    pub md5: String,
    pub file: Vec<u8>,
    pub share: Option<Share>,
}

/// Whose a new post is. `Account::queue` fills it in.
pub struct Owner {
    /// The profile's storage name.
    pub profile: String,
    /// The account the profile is signed in to, when that is known.
    pub user_id: Option<i64>,
}

/// What a run leaves waiting for another profile.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Left {
    /// Jobs a run of that profile would work on.
    pub goes: usize,
    /// Jobs a person has to look at first: failed, or maybe posted.
    pub look: usize,
}

impl Left {
    pub fn total(self) -> usize {
        self.goes + self.look
    }
}

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Queue {
    /// [`FILE_VERSION`] when written.
    #[serde(default)]
    pub version: u32,
    #[serde(default)]
    pub next_id: u32,
    /// Each account's pace, by Divoom user id.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub paces: BTreeMap<i64, Pace>,
    /// A pace from layout 1 that names no account: it counts for any
    /// account with none of its own.
    #[serde(default, rename = "pace", skip_serializing_if = "Pace::is_empty")]
    pub unnamed_pace: Pace,
    #[serde(default)]
    pub jobs: Vec<Job>,
}

impl Queue {
    pub fn pace_of(&self, account: i64) -> &Pace {
        self.paces.get(&account).unwrap_or(&self.unnamed_pace)
    }

    pub fn pace_mut(&mut self, account: i64) -> &mut Pace {
        let start = &self.unnamed_pace;
        self.paces.entry(account).or_insert_with(|| start.clone())
    }

    /// The pace a job waits on. One that names no account yet goes by the
    /// only account on record, when there is only one.
    pub fn pace_of_job(&self, job: &Job) -> &Pace {
        match (job.user_id, self.paces.len()) {
            (Some(id), _) => self.pace_of(id),
            (None, 1) => self.paces.values().next().expect("one pace"),
            (None, _) => &self.unnamed_pace,
        }
    }

    /// How many posts wait for each profile other than the one `mine`
    /// picks, by storage name. Posts queued before profiles are `adopter`'s.
    pub fn left_for_others(
        &self,
        mine: impl Fn(&Job) -> bool,
        adopter: Option<&str>,
    ) -> BTreeMap<String, Left> {
        let mut left: BTreeMap<String, Left> = BTreeMap::new();
        for j in self.jobs.iter().filter(|j| j.waits() && !mine(j)) {
            if let Some(p) = j.profile.as_deref().or(adopter) {
                let of = left.entry(p.to_string()).or_default();
                if j.goes() {
                    of.goes += 1;
                } else {
                    of.look += 1;
                }
            }
        }
        left
    }

    /// The jobs `pick` takes, as `1, 4`; `None` when it takes none.
    pub fn ids(&self, pick: impl Fn(&Job) -> bool) -> Option<String> {
        let ids: Vec<String> = self
            .jobs
            .iter()
            .filter(|j| pick(j))
            .map(|j| j.id.to_string())
            .collect();
        (!ids.is_empty()).then(|| ids.join(", "))
    }

    /// The job to work on next: the oldest one posted but not yet shared,
    /// else the oldest queued one. Failed and unknown ones wait for `retry`.
    /// Only jobs `mine` picks are looked at.
    pub fn next_job(&self, mine: impl Fn(&Job) -> bool) -> Option<&Job> {
        let first = |state| self.jobs.iter().find(|j| j.state == state && mine(j));
        first(JobState::Posted).or_else(|| first(JobState::Queued))
    }

    pub fn job_mut(&mut self, id: u32) -> Option<&mut Job> {
        self.jobs.iter_mut().find(|j| j.id == id)
    }

    pub fn count(&self, state: JobState, mine: impl Fn(&Job) -> bool) -> usize {
        self.jobs
            .iter()
            .filter(|j| j.state == state && mine(j))
            .count()
    }
}

fn queue_path(dir: &Path) -> PathBuf {
    dir.join("publish-queue.json")
}

fn files_dir(dir: &Path) -> PathBuf {
    dir.join("publish-queue")
}

/// Where a job's encoded drawing waits.
pub fn file_path(dir: &Path, id: u32) -> PathBuf {
    files_dir(dir).join(format!("{id}.bin"))
}

/// The queue in `dir`; empty when there is none yet. A file this build
/// cannot read is an error, not an empty queue: the posts in it are kept.
pub fn read(dir: &Path) -> Result<Queue, CliError> {
    let p = queue_path(dir);
    let text = match std::fs::read_to_string(&p) {
        Ok(text) => text,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(Queue::default()),
        Err(e) => return Err(CliError::Other(format!("reading {}: {e}", p.display()))),
    };
    let unreadable = |why: String| {
        CliError::Other(format!(
            "{} could not be read ({why}); fix or move it before publishing",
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
    let account = v["pace"]["account"].as_i64();
    let mut q: Queue = serde_json::from_value(v).map_err(|e| unreadable(e.to_string()))?;
    // Layout 1 kept one pace, naming its account.
    if let (true, Some(account)) = (version < 2, account) {
        let pace = std::mem::take(&mut q.unnamed_pace);
        q.paces.insert(account, pace);
    }
    Ok(q)
}

/// Read, change and write the queue as one step, under a lock: `publish`,
/// `publish --queue` and a running queue all write it.
pub fn update<R>(
    dir: &Path,
    change: impl FnOnce(&mut Queue) -> Result<R, CliError>,
) -> Result<R, CliError> {
    std::fs::create_dir_all(dir)
        .map_err(|e| CliError::Other(format!("creating {}: {e}", dir.display())))?;
    let lock_path = dir.join("publish-queue.lock");
    let lock = std::fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(&lock_path)
        .map_err(|e| CliError::Other(format!("opening {}: {e}", lock_path.display())))?;
    lock.lock()
        .map_err(|e| CliError::Other(format!("locking {}: {e}", lock_path.display())))?;
    let mut q = read(dir)?;
    let out = change(&mut q)?;
    q.version = FILE_VERSION;
    let p = queue_path(dir);
    let tmp = p.with_extension(format!("json.{}.tmp", std::process::id()));
    let written = std::fs::write(
        &tmp,
        serde_json::to_vec_pretty(&q).expect("queue serializes"),
    )
    .and_then(|_| std::fs::rename(&tmp, &p));
    if written.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    written.map_err(|e| CliError::Other(format!("writing {}: {e}", p.display())))?;
    Ok(out)
}

/// Adds a post to the end of the queue; returns its id.
pub fn add(dir: &Path, owner: Owner, new: NewJob, now: &str) -> Result<u32, CliError> {
    update(dir, |q| {
        let id = q
            .next_id
            .max(q.jobs.iter().map(|j| j.id).max().unwrap_or(0))
            + 1;
        let files = files_dir(dir);
        std::fs::create_dir_all(&files)
            .map_err(|e| CliError::Other(format!("creating {}: {e}", files.display())))?;
        let f = file_path(dir, id);
        std::fs::write(&f, &new.file)
            .map_err(|e| CliError::Other(format!("writing {}: {e}", f.display())))?;
        q.next_id = id;
        q.jobs.push(Job {
            id,
            profile: Some(owner.profile),
            user_id: owner.user_id,
            added_at: now.to_string(),
            source: new.source,
            title: new.publication.title,
            description: new.publication.description,
            category: new.publication.category,
            private: new.publication.private,
            locked: new.publication.locked,
            frames: new.frames,
            md5: new.md5,
            share: new.share,
            state: JobState::Queued,
            tries: 0,
            gallery_id: None,
            file_id: None,
            in_review: false,
            error: None,
            done_at: None,
        });
        Ok(id)
    })
}

/// Names `account` on the waiting jobs `mine` picks that name none yet: the
/// profile they were queued under is signed in to it. How many there were.
pub fn bind(dir: &Path, account: i64, mine: impl Fn(&Job) -> bool) -> Result<usize, CliError> {
    let unbound = |j: &Job| j.waits() && j.user_id.is_none() && mine(j);
    if !read(dir)?.jobs.iter().any(unbound) {
        return Ok(0);
    }
    update(dir, |q| {
        let mut bound = 0;
        for j in q.jobs.iter_mut().filter(|j| unbound(j)) {
            j.user_id = Some(account);
            bound += 1;
        }
        Ok(bound)
    })
}

/// Before a profile is signed in to `account`: its waiting jobs (`mine`)
/// must not be for another one, or the next run would have posted them as
/// this one. `before` is the account it is signed in to until now, when
/// that can be read, and names the jobs that name none.
pub fn allow_sign_in(
    dir: &Path,
    before: Option<i64>,
    account: i64,
    mine: impl Fn(&Job) -> bool,
) -> Result<(), CliError> {
    if let Some(before) = before {
        bind(dir, before, &mine)?;
    }
    let other = |j: &Job| j.waits() && mine(j) && j.user_id.is_some_and(|u| u != account);
    match read(dir)?.ids(other) {
        None => Ok(()),
        Some(ids) => Err(CliError::Usage(format!(
            "this profile has posts in the publish queue for the Divoom account it was signed in \
             to before (job {ids}), and this is another account; the sign-in was not changed"
        ))
        .because(OTHER_ACCOUNT)
        .with_remedy(
            "give this account a profile of its own (`pixoo profiles add <NAME>`), or first post \
             those or drop each with `pixoo publish-queue remove <id>`",
        )),
    }
}

/// `error.reason` when a post waiting in the queue is for another Divoom
/// account than the one its profile is, or would be, signed in to.
pub const OTHER_ACCOUNT: Reason = Reason::Provider("queued_for_another_account");

/// Refuses to post when a job `mine` picks is for an account other than
/// `account`.
pub fn refuse_other_accounts(
    q: &Queue,
    account: i64,
    mine: impl Fn(&Job) -> bool,
) -> Result<(), CliError> {
    let other = |j: &Job| j.goes() && mine(j) && j.user_id.is_some_and(|u| u != account);
    match q.ids(other) {
        None => Ok(()),
        Some(ids) => Err(CliError::Usage(format!(
            "job {ids} in the publish queue was queued for another Divoom account than the one \
             this profile is signed in to now, so it was not posted"
        ))
        .because(OTHER_ACCOUNT)
        .with_remedy(format!(
            "sign in as that account again (`pixoo {PF} auth login --account <account>`), or drop \
             each with `pixoo publish-queue remove <id>` and queue it again"
        ))),
    }
}

/// Marks every job found mid-upload unknown: the run that was sending it
/// was cut off. Only while holding the run lock, so no run is sending.
pub fn mark_cut_off(dir: &Path) -> Result<(), CliError> {
    let sending = |j: &Job| j.state == JobState::Sending;
    if !read(dir)?.jobs.iter().any(sending) {
        return Ok(());
    }
    update(dir, |q| {
        for j in q.jobs.iter_mut().filter(|j| sending(j)) {
            j.state = JobState::Unknown;
            j.error =
                Some("a run stopped while this was being sent, so it may already be posted".into());
        }
        Ok(())
    })
}

/// Takes a job out of the queue, with its file. A job the gallery may
/// already hold (posted, or unknown) leaves the post where it is.
pub fn remove(dir: &Path, id: u32) -> Result<Job, CliError> {
    let job = update(dir, |q| {
        let at = q
            .jobs
            .iter()
            .position(|j| j.id == id)
            .ok_or_else(|| CliError::NotFound(format!("no job {id} in the publish queue")))?;
        Ok(q.jobs.remove(at))
    })?;
    let _ = std::fs::remove_file(file_path(dir, id));
    Ok(job)
}

/// Puts a failed or unknown job back in line: to be shared again when it
/// was posted, otherwise to be posted again. `found` is the gallery id of
/// the post, when it turned out to be in the gallery after all: the job is
/// then recorded as posted, and only its face share is left.
pub fn retry(dir: &Path, id: u32, found: Option<i64>) -> Result<JobState, CliError> {
    update(dir, |q| {
        let j = q
            .job_mut(id)
            .ok_or_else(|| CliError::NotFound(format!("no job {id} in the publish queue")))?;
        if !matches!(j.state, JobState::Failed | JobState::Unknown) {
            return Err(CliError::Usage(format!(
                "job {id} is {}; only a failed or unknown job is retried",
                j.state.as_str()
            )));
        }
        if let Some(g) = found {
            if g <= 0 {
                return Err(CliError::Usage(format!("{g} is not a gallery id")));
            }
            match j.gallery_id {
                Some(had) if had != g => {
                    return Err(CliError::Usage(format!(
                        "job {id} was posted as gallery id {had}, not {g}"
                    )))
                }
                Some(_) => {}
                None => {
                    j.gallery_id = Some(g);
                    j.file_id = None;
                }
            }
        }
        j.state = match (j.gallery_id, &j.share) {
            (None, _) => JobState::Queued,
            (Some(_), Some(_)) => JobState::Posted,
            (Some(_), None) => {
                j.done_at = Some(stamp(jiff::Timestamp::now().as_second()));
                JobState::Done
            }
        };
        j.error = None;
        Ok(j.state)
    })
}

/// Clears out the jobs that are done.
pub fn prune(dir: &Path) -> Result<usize, CliError> {
    update(dir, |q| {
        let before = q.jobs.len();
        q.jobs.retain(|j| j.state != JobState::Done);
        Ok(before - q.jobs.len())
    })
}

/// A post the gallery took.
#[derive(Debug, Clone, PartialEq)]
pub struct Posted {
    pub gallery_id: Option<i64>,
    pub file_id: Option<String>,
    pub in_review: bool,
}

/// One of the account's own posts, as the gallery lists them.
#[derive(Debug, Clone, PartialEq)]
pub struct GalleryPost {
    pub gallery_id: i64,
    pub title: String,
    /// None when the gallery left it out.
    pub description: Option<String>,
    pub private: bool,
    pub file_id: String,
    /// Unix seconds; None when the gallery left it out.
    pub posted: Option<i64>,
}

/// What a running queue reports as it goes.
#[derive(Debug, Clone, PartialEq)]
pub enum Event {
    /// Waiting `secs`: for the gap after the last post, or for a refusal to lift.
    Waiting {
        secs: u64,
        until: i64,
        refused: bool,
    },
    Posted {
        id: u32,
        title: String,
        posted: Posted,
    },
    Shared {
        id: u32,
        face: u32,
        name: String,
    },
    /// The gallery said the account posts too often; the job goes again
    /// after `secs`.
    RateLimited {
        id: u32,
        secs: u64,
    },
    /// The upload never left; it goes again after `secs`.
    NotSent {
        id: u32,
        secs: u64,
        error: String,
    },
    /// Looking up a posted job's FileId for its face share failed; it is
    /// asked again after `secs`.
    LookupRetry {
        id: u32,
        secs: u64,
        error: String,
    },
    /// The upload's answer was lost (a gateway timeout, say), or the
    /// gallery says it already has these pixels, so the run looks for the
    /// post in the gallery after `secs`. `why` comes with the first look
    /// only.
    Looking {
        id: u32,
        secs: u64,
        why: Option<String>,
    },
    /// The post looked for is in the gallery, made at `posted`.
    Found {
        id: u32,
        title: String,
        gallery_id: i64,
        posted: Option<i64>,
    },
    /// The post whose answer was lost is not in the gallery after
    /// `secs`; it goes again in its turn.
    NotFound {
        id: u32,
        secs: u64,
    },
    /// Nothing left to post.
    Empty,
}

/// What a run did.
#[derive(Debug, Default, Clone, Serialize)]
pub struct Summary {
    pub posted: usize,
    pub shared: usize,
    pub rate_limited: usize,
    /// Jobs still waiting their turn.
    pub queued: usize,
    /// Failed or unknown jobs, waiting for `retry` or `remove`.
    pub needs_a_look: usize,
}

/// How a running queue reaches the gallery and the clock, so the loop
/// itself can be tested offline.
pub trait Effects {
    /// Whether the profile this run posts as may post `job`.
    fn owns(&self, job: &Job) -> bool;
    fn now(&self) -> i64;
    fn sleep(&mut self, secs: u64);
    /// Upload a job's encoded drawing.
    fn post(&mut self, job: &Job, file: Vec<u8>) -> Result<Posted, CliError>;
    /// A posted drawing's FileId, from its gallery id. Only reads.
    fn file_id(&mut self, gallery_id: i64) -> Result<String, CliError>;
    /// The account's newest posts, newest first. Only reads.
    fn recent_posts(&mut self) -> Result<Vec<GalleryPost>, CliError>;
    /// Share its face, with `file_id` for `{file_id}`. This publishes, so
    /// the run sends it once.
    fn share(&mut self, job: &Job, file_id: &str) -> Result<(), CliError>;
    fn event(&mut self, e: Event);
}

/// How long to wait at most in one sleep, so a job added or removed
/// meanwhile is seen.
const NAP_S: u64 = 60;

/// The waits before each new FileId lookup after one fails. The gallery can
/// answer `Cloud/GalleryInfo` with "Failed" for a post made seconds before,
/// so one failure does not stop a queue that runs for hours.
const LOOKUP_RETRY_S: [u64; 3] = [30, 120, 300];

/// A posted drawing's FileId, asked again after each wait in
/// `LOOKUP_RETRY_S` while the gallery fails to answer. Any other error
/// (signed out, for one) is returned at once.
fn look_up_file_id(fx: &mut dyn Effects, id: u32, gallery_id: i64) -> Result<String, CliError> {
    let mut waits = LOOKUP_RETRY_S.iter();
    loop {
        match fx.file_id(gallery_id) {
            Err(e) if matches!(e.base(), CliError::Upstream(_)) => match waits.next() {
                Some(&secs) => {
                    fx.event(Event::LookupRetry {
                        id,
                        secs,
                        error: e.message().to_string(),
                    });
                    fx.sleep(secs);
                }
                None => {
                    return Err(CliError::Upstream(format!(
                        "looking up its FileId failed {} times: {}",
                        LOOKUP_RETRY_S.len() + 1,
                        e.message()
                    )))
                }
            },
            other => return other,
        }
    }
}

/// After an upload whose answer was lost, the waits before each look for
/// the post in the gallery. Divoom has made such a post within a minute of
/// the request, and has dropped another altogether; one still missing
/// after all of them (8 minutes) is taken as never made.
const LOOK_S: [u64; 3] = [60, 120, 300];
/// How much earlier than the upload a found post may say it was made, for
/// clocks that disagree.
const CLOCK_SLACK_S: i64 = 120;

/// Looks in the gallery for a job's post, after each of `waits`: a post
/// with its title, description and visibility, made no earlier than
/// `sent`, that no other job holds. The gallery lists no
/// pixel hash, so two posts alike in all of these cannot be told apart.
/// `None` when the last look worked and no look found it; an error when
/// the last look failed (the post may have come up since a look that
/// worked), and at once when signed out.
fn look_for_post(
    fx: &mut dyn Effects,
    dir: &Path,
    job: &Job,
    sent: i64,
    waits: &[u64],
    why: &str,
) -> Result<Option<GalleryPost>, CliError> {
    let mut last_failed = None;
    for (n, &secs) in waits.iter().enumerate() {
        fx.event(Event::Looking {
            id: job.id,
            secs,
            why: (n == 0).then(|| why.to_string()),
        });
        fx.sleep(secs);
        match fx.recent_posts() {
            Ok(posts) => {
                last_failed = None;
                let q = read(dir)?;
                let held = |g: i64| {
                    q.jobs
                        .iter()
                        .any(|j| j.id != job.id && j.gallery_id == Some(g))
                };
                for p in posts {
                    if p.title != job.title || p.private != job.private || held(p.gallery_id) {
                        continue;
                    }
                    // Ruled out by its date where it has one; one that may
                    // be the job's has to be readable to be ruled in or out.
                    if p.posted.is_some_and(|t| t < sent - CLOCK_SLACK_S) {
                        continue;
                    }
                    let (Some(description), Some(_)) = (&p.description, p.posted) else {
                        return Err(CliError::Upstream(format!(
                            "the gallery lists post {} with this job's title but without its description or date, so whether it is this job's cannot be told",
                            p.gallery_id
                        )));
                    };
                    if *description == job.description {
                        return Ok(Some(p));
                    }
                }
            }
            Err(e) if e.is_auth() => return Err(e),
            Err(e) => last_failed = Some(e),
        }
    }
    match last_failed {
        Some(e) => Err(e),
        None => Ok(None),
    }
}

/// Records a job's post, made at `at`: posted, or done when it shares no
/// face. `found` when it was found in the gallery rather than sent now.
fn record_post(
    dir: &Path,
    account: i64,
    job: &Job,
    p: &Posted,
    at: i64,
    found: bool,
) -> Result<(), CliError> {
    let shares = job.share.is_some();
    update(dir, |q| {
        if found {
            q.pace_mut(account).found(at);
        } else {
            q.pace_mut(account).posted(at);
        }
        if let Some(j) = q.job_mut(job.id) {
            j.tries += 1;
            j.state = if shares {
                JobState::Posted
            } else {
                JobState::Done
            };
            j.gallery_id = p.gallery_id;
            j.file_id = p.file_id.clone();
            j.in_review = p.in_review;
            j.error = None;
            if !shares {
                j.done_at = Some(stamp(at));
            }
        }
        Ok(())
    })?;
    let _ = std::fs::remove_file(file_path(dir, job.id));
    Ok(())
}

/// Posts the queue one job at a time as `account`, `gap` seconds apart,
/// waiting out the gallery's refusals. Stops at a job that fails for any
/// other reason, after recording why. With nothing left it waits `linger`
/// seconds for more before returning. Only one run may work on a queue at a
/// time (the CLI holds a lock for it): a job found mid-upload at the start
/// was cut off, and is marked unknown. A job for another account than
/// `account` stops it before anything more is sent.
pub fn run(
    dir: &Path,
    account: i64,
    gap: u64,
    linger: u64,
    fx: &mut dyn Effects,
) -> Result<Summary, CliError> {
    mark_cut_off(dir)?;
    let mut summary = Summary::default();
    let mut not_sent = 0u32;
    // Jobs whose upload answer was lost and that were not found, this run.
    let mut went_missing: Vec<u32> = Vec::new();
    let mut idle_since: Option<i64> = None;
    let mut told_waiting: Option<i64> = None;
    loop {
        // Each time round: one may have been queued since.
        bind(dir, account, |j| fx.owns(j))?;
        let q = read(dir)?;
        refuse_other_accounts(&q, account, |j| fx.owns(j))?;
        let Some(job) = q.next_job(|j| fx.owns(j)).cloned() else {
            let now = fx.now();
            let since = *idle_since.get_or_insert(now);
            let left = (since + linger as i64) - now;
            if left <= 0 {
                fx.event(Event::Empty);
                break;
            }
            fx.sleep((left as u64).min(NAP_S));
            continue;
        };
        idle_since = None;
        if job.state == JobState::Queued {
            let now = fx.now();
            let pace = q.pace_of(account);
            let at = pace.next_post(gap);
            if at > now {
                if told_waiting != Some(at) {
                    let refused = pace.held_until() == Some(at);
                    fx.event(Event::Waiting {
                        secs: (at - now) as u64,
                        until: at,
                        refused,
                    });
                    told_waiting = Some(at);
                }
                fx.sleep(((at - now) as u64).min(NAP_S));
                continue;
            }
            let file = match std::fs::read(file_path(dir, job.id)) {
                Ok(f) => f,
                Err(e) => {
                    let why = format!("its encoded drawing could not be read: {e}");
                    return Err(stop(dir, job.id, JobState::Failed, why));
                }
            };
            // On record before it goes, so a run cut off mid-upload leaves
            // the job unknown rather than queued to go again.
            set_state(dir, job.id, JobState::Sending)?;
            let sent = fx.now();
            let result = fx.post(&job, file);
            let now = fx.now();
            match result {
                Ok(p) => {
                    not_sent = 0;
                    record_post(dir, account, &job, &p, now, false)?;
                    summary.posted += 1;
                    fx.event(Event::Posted {
                        id: job.id,
                        title: job.title.clone(),
                        posted: p,
                    });
                }
                Err(e) if e.reason() == Some(gallery::RATE_LIMITED) => {
                    let secs = update(dir, |q| {
                        if let Some(j) = q.job_mut(job.id) {
                            j.tries += 1;
                            j.state = JobState::Queued;
                        }
                        Ok(q.pace_mut(account).refused(now))
                    })?;
                    summary.rate_limited += 1;
                    fx.event(Event::RateLimited { id: job.id, secs });
                }
                Err(e) if e.reason() == Some(gallery::NOT_SENT) && not_sent < NOT_SENT_RETRIES => {
                    not_sent += 1;
                    set_state(dir, job.id, JobState::Queued)?;
                    fx.event(Event::NotSent {
                        id: job.id,
                        secs: NOT_SENT_WAIT_S,
                        error: e.message().to_string(),
                    });
                    fx.sleep(NOT_SENT_WAIT_S);
                }
                // A lapsed sign-in stops the run and leaves the job in line.
                Err(e) if e.is_auth() => {
                    set_state(dir, job.id, JobState::Queued)?;
                    return Err(e);
                }
                // The answer was lost, so the post may be up; or the
                // gallery already has these pixels, so an earlier try is.
                // Look before stopping or sending it again. The job stays
                // `Sending` meanwhile, so a run cut off here leaves it
                // unknown.
                Err(e)
                    if e.reason() == Some(gallery::OUTCOME_UNKNOWN)
                        || e.reason() == Some(gallery::ALREADY_POSTED) =>
                {
                    not_sent = 0;
                    let exists = e.reason() == Some(gallery::ALREADY_POSTED);
                    let lost = e.message().to_string();
                    // A lost answer's post is made at this upload, and may
                    // take a while to be listed. One the gallery already
                    // has came from an earlier try, so it is listed now
                    // and is as old as the job.
                    let (why, since, waits): (String, i64, &[u64]) = if exists {
                        let Ok(added) = job.added_at.parse::<jiff::Timestamp>() else {
                            let why = format!(
                                "{lost}; the job's added time ({}) cannot be read, so its post cannot be told from an older one",
                                job.added_at
                            );
                            return Err(stop(dir, job.id, JobState::Unknown, why));
                        };
                        let added = added.as_second();
                        (
                            "the gallery already has these pixels, so an earlier try was posted"
                                .into(),
                            added,
                            &[0],
                        )
                    } else {
                        (
                            format!("the gallery's answer was lost ({lost})"),
                            sent,
                            &LOOK_S,
                        )
                    };
                    match look_for_post(fx, dir, &job, since, waits, &why) {
                        Ok(Some(found)) => {
                            let p = Posted {
                                gallery_id: Some(found.gallery_id),
                                file_id: Some(found.file_id).filter(|f| !f.is_empty()),
                                in_review: false,
                            };
                            let at = found.posted.unwrap_or(now);
                            record_post(dir, account, &job, &p, at, true)?;
                            summary.posted += 1;
                            fx.event(Event::Found {
                                id: job.id,
                                title: job.title.clone(),
                                gallery_id: found.gallery_id,
                                posted: found.posted,
                            });
                        }
                        Ok(None) if exists => {
                            let why = format!(
                                "{lost}, but no post with its title, description and visibility is among the account's newest"
                            );
                            return Err(stop(dir, job.id, JobState::Unknown, why));
                        }
                        Ok(None) if !went_missing.contains(&job.id) => {
                            went_missing.push(job.id);
                            update(dir, |q| {
                                if let Some(j) = q.job_mut(job.id) {
                                    j.tries += 1;
                                    j.state = JobState::Queued;
                                }
                                Ok(())
                            })?;
                            fx.event(Event::NotFound {
                                id: job.id,
                                secs: LOOK_S.iter().sum(),
                            });
                        }
                        Ok(None) => {
                            let why = format!(
                                "{lost}; for the second time this run, and the post was not in the gallery {} minutes later either",
                                LOOK_S.iter().sum::<u64>() / 60
                            );
                            return Err(stop(dir, job.id, JobState::Unknown, why));
                        }
                        Err(le) => {
                            let why = format!(
                                "{lost}; looking for it in the gallery failed: {}",
                                le.message()
                            );
                            let stopped = stop(dir, job.id, JobState::Unknown, why);
                            return Err(if le.is_auth() { le } else { stopped });
                        }
                    }
                }
                Err(e) => {
                    return Err(stop(dir, job.id, JobState::Failed, e.message().to_string()));
                }
            }
            continue;
        }
        // Posted, with a face to share.
        let Some(share) = job.share.clone() else {
            update(dir, |q| {
                if let Some(j) = q.job_mut(job.id) {
                    j.state = JobState::Done;
                }
                Ok(())
            })?;
            continue;
        };
        let file_id = match (&job.file_id, job.gallery_id) {
            (Some(f), _) => Ok(f.clone()),
            (None, _) if !share.needs_file_id() => Ok(String::new()),
            (None, Some(g)) => match look_up_file_id(fx, job.id, g) {
                Ok(f) => {
                    // Kept, so a retry of this job does not look it up again.
                    update(dir, |q| {
                        if let Some(j) = q.job_mut(job.id) {
                            j.file_id = Some(f.clone());
                        }
                        Ok(())
                    })?;
                    Ok(f)
                }
                Err(e) => Err(e),
            },
            (None, None) => Err(CliError::Upstream(
                "the gallery gave the post no id, so its FileId is unknown".into(),
            )),
        };
        match file_id.and_then(|f| fx.share(&job, &f)) {
            Ok(()) => {
                let now = fx.now();
                update(dir, |q| {
                    if let Some(j) = q.job_mut(job.id) {
                        j.state = JobState::Done;
                        j.done_at = Some(stamp(now));
                        j.error = None;
                    }
                    Ok(())
                })?;
                summary.shared += 1;
                fx.event(Event::Shared {
                    id: job.id,
                    face: share.face,
                    name: share.name,
                });
            }
            Err(e) if e.is_auth() => return Err(e),
            Err(e) => {
                let why = format!(
                    "posted (gallery id {}), but sharing face {} failed: {}",
                    job.gallery_id.map_or("unknown".into(), |g| g.to_string()),
                    share.face,
                    e.message()
                );
                return Err(stop(dir, job.id, JobState::Failed, why));
            }
        }
    }
    let q = read(dir)?;
    let mine = |j: &Job| fx.owns(j);
    summary.queued = q.count(JobState::Queued, mine) + q.count(JobState::Posted, mine);
    summary.needs_a_look = q.count(JobState::Failed, mine) + q.count(JobState::Unknown, mine);
    Ok(summary)
}

fn set_state(dir: &Path, id: u32, state: JobState) -> Result<(), CliError> {
    update(dir, |q| {
        if let Some(j) = q.job_mut(id) {
            j.state = state;
        }
        Ok(())
    })
}

/// Records why the queue stopped at a job, and says so.
fn stop(dir: &Path, id: u32, state: JobState, why: String) -> CliError {
    let _ = update(dir, |q| {
        if let Some(j) = q.job_mut(id) {
            j.state = state;
            j.error = Some(why.clone());
        }
        Ok(())
    });
    let next = if state == JobState::Unknown {
        format!(
            "look in your gallery (`pixoo {PF} community posts`): if it is there, `pixoo publish-queue retry {id} --gallery-id ID`; if not, `pixoo publish-queue retry {id}`"
        )
    } else {
        format!("fix the cause, then `pixoo publish-queue retry {id}`")
    };
    CliError::Upstream(format!(
        "the publish queue stopped at job {id}: {why}. {next}, or `pixoo publish-queue remove {id}`"
    ))
}

/// An RFC 3339 time for the record.
pub fn stamp(secs: i64) -> String {
    jiff::Timestamp::from_second(secs)
        .map(|t| t.to_string())
        .unwrap_or_default()
}

/// A local wall-clock time, HH:MM, for messages.
pub fn clock(secs: i64) -> String {
    jiff::Timestamp::from_second(secs)
        .map(|t| {
            t.to_zoned(jiff::tz::TimeZone::system())
                .strftime("%H:%M")
                .to_string()
        })
        .unwrap_or_default()
}

/// A length of time: `90s`, `5m`, `2h` or `1h30m`; a bare number is
/// seconds. At most a week.
pub fn parse_duration(s: &str) -> Result<u64, CliError> {
    let total = duration_secs(s)?;
    if total > MAX_DURATION_S {
        return Err(CliError::Usage(format!("`{s}` is longer than a week")));
    }
    Ok(total)
}

fn duration_secs(s: &str) -> Result<u64, CliError> {
    let bad = || {
        CliError::Usage(format!(
            "`{s}` is not a length of time: write 90s, 5m, 2h or 1h30m (a bare number is seconds)"
        ))
    };
    let t = s.trim().to_ascii_lowercase();
    if t.is_empty() {
        return Err(bad());
    }
    if let Ok(n) = t.parse::<u64>() {
        return Ok(n);
    }
    let mut total: u64 = 0;
    let mut digits = String::new();
    for c in t.chars() {
        if c.is_ascii_digit() {
            digits.push(c);
            continue;
        }
        let unit = match c {
            'h' => 3600,
            'm' => 60,
            's' => 1,
            _ => return Err(bad()),
        };
        let n: u64 = digits.parse().map_err(|_| bad())?;
        total = n
            .checked_mul(unit)
            .and_then(|v| total.checked_add(v))
            .ok_or_else(bad)?;
        digits.clear();
    }
    if !digits.is_empty() {
        return Err(bad());
    }
    Ok(total)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The signed-in account's user id in these tests.
    const ME: i64 = 100000001;

    fn dir() -> PathBuf {
        static N: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
        let n = N.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let d = std::env::temp_dir().join(format!("pixoo-pq-{}-{n}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        d
    }

    fn new_job(title: &str, share: Option<Share>) -> NewJob {
        NewJob {
            source: format!("{title}.json"),
            publication: Publication {
                title: title.into(),
                description: "A test #tag".into(),
                category: 0,
                private: false,
                locked: false,
            },
            frames: 2,
            md5: "00".into(),
            file: vec![1, 2, 3],
            share,
        }
    }

    fn add_for(
        d: &Path,
        profile: &str,
        user_id: Option<i64>,
        new: NewJob,
    ) -> Result<u32, CliError> {
        let profile = profile.into();
        super::add(d, Owner { profile, user_id }, new, "t")
    }

    /// [`super::add`], as the profile these tests run as.
    fn add(d: &Path, new: NewJob, now: &str) -> Result<u32, CliError> {
        let owner = Owner {
            profile: "work".into(),
            user_id: None,
        };
        super::add(d, owner, new, now)
    }

    /// A gallery and a clock: `answers` are what successive posts get.
    struct Fake {
        now: i64,
        answers: Vec<Result<Posted, CliError>>,
        share_fails: bool,
        /// How many FileId lookups fail, with `lookup_error`, before one works.
        lookup_fails: u32,
        lookup_error: CliError,
        lookups: Vec<(i64, i64)>,
        share_calls: usize,
        /// What successive looks at the account's posts get; then none.
        recent: Vec<Result<Vec<GalleryPost>, CliError>>,
        looks: Vec<i64>,
        posts: Vec<(u32, i64)>,
        shares: Vec<u32>,
        events: Vec<Event>,
    }

    impl Fake {
        fn new(answers: Vec<Result<Posted, CliError>>) -> Self {
            Fake {
                now: 1_000_000,
                answers,
                share_fails: false,
                lookup_fails: 0,
                lookup_error: CliError::Upstream("Cloud/GalleryInfo answered Failed".into()),
                lookups: Vec::new(),
                share_calls: 0,
                recent: Vec::new(),
                looks: Vec::new(),
                posts: Vec::new(),
                shares: Vec::new(),
                events: Vec::new(),
            }
        }
    }

    fn ok(g: i64) -> Result<Posted, CliError> {
        Ok(Posted {
            gallery_id: Some(g),
            file_id: Some(format!("group1/M00/{g}")),
            in_review: false,
        })
    }

    fn limited() -> Result<Posted, CliError> {
        Err(CliError::Upstream("too often".into()).because(gallery::RATE_LIMITED))
    }

    impl Effects for Fake {
        fn owns(&self, job: &Job) -> bool {
            job.profile.as_deref() == Some("work")
        }
        fn now(&self) -> i64 {
            self.now
        }
        fn sleep(&mut self, secs: u64) {
            self.now += secs as i64;
        }
        fn post(&mut self, job: &Job, file: Vec<u8>) -> Result<Posted, CliError> {
            assert_eq!(file, vec![1, 2, 3]);
            self.posts.push((job.id, self.now));
            self.answers.remove(0)
        }
        fn file_id(&mut self, gallery_id: i64) -> Result<String, CliError> {
            self.lookups.push((gallery_id, self.now));
            if self.lookup_fails > 0 {
                self.lookup_fails -= 1;
                return Err(self.lookup_error.clone());
            }
            Ok(format!("group1/M00/{gallery_id}"))
        }
        fn recent_posts(&mut self) -> Result<Vec<GalleryPost>, CliError> {
            self.looks.push(self.now);
            if self.recent.is_empty() {
                Ok(Vec::new())
            } else {
                self.recent.remove(0)
            }
        }
        fn share(&mut self, job: &Job, file_id: &str) -> Result<(), CliError> {
            self.share_calls += 1;
            if job.share.as_ref().is_some_and(|s| s.needs_file_id()) {
                assert!(!file_id.is_empty(), "a share that needs a FileId gets one");
            }
            if self.share_fails {
                return Err(CliError::Upstream("share refused".into()));
            }
            self.shares.push(job.id);
            Ok(())
        }
        fn event(&mut self, e: Event) {
            self.events.push(e);
        }
    }

    #[test]
    fn refusals_double_the_wait_up_to_two_hours_and_a_post_starts_it_over() {
        let mut p = Pace::default();
        assert_eq!(p.refused(0), 20 * 60);
        assert_eq!(p.refused(1), 40 * 60);
        assert_eq!(p.refused(2), 80 * 60);
        assert_eq!(p.refused(3), 120 * 60);
        assert_eq!(p.refused(4), 120 * 60);
        assert_eq!(p.held_until(), Some(4 + 7200));
        p.posted(10);
        assert_eq!(p.held_until(), None);
        assert_eq!(p.next_post(300), 310);
        assert_eq!(p.refused(20), 20 * 60);
        assert_eq!(p.next_post(300), 20 + 1200);
    }

    #[test]
    fn posts_go_a_gap_apart_and_shares_follow_their_post() {
        let d = dir();
        let share = Share {
            face: 284,
            name: "Lake Clock".into(),
            description: "A lake".into(),
            changes: vec!["ClockImg={file_id}".into(), "HourColor=#ffffff".into()],
        };
        add(&d, new_job("Lake", None), "t").unwrap();
        add(&d, new_job("Lake Clock Face", Some(share)), "t").unwrap();
        let mut fx = Fake::new(vec![ok(7), ok(8)]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared, s.queued, s.needs_a_look), (2, 1, 0, 0));
        assert_eq!(fx.posts, vec![(1, 1_000_000), (2, 1_000_300)]);
        assert_eq!(fx.shares, vec![2]);
        let q = read(&d).unwrap();
        assert!(q.jobs.iter().all(|j| j.state == JobState::Done));
        assert_eq!(q.jobs[1].file_id.as_deref(), Some("group1/M00/8"));
        assert_eq!(q.pace_of(ME).last_post, Some(1_000_300));
        assert!(!file_path(&d, 1).exists(), "a posted job's file is let go");
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_refusal_waits_and_tries_the_same_job_again() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        add(&d, new_job("B", None), "t").unwrap();
        let mut fx = Fake::new(vec![ok(1), limited(), limited(), ok(2)]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.rate_limited), (2, 2));
        let t0 = 1_000_000;
        // A, then B after the gap, refused; again 20 minutes on, refused;
        // again 40 minutes after that.
        assert_eq!(
            fx.posts,
            vec![
                (1, t0),
                (2, t0 + 300),
                (2, t0 + 300 + 1200),
                (2, t0 + 300 + 1200 + 2400)
            ]
        );
        assert!(fx
            .events
            .contains(&Event::RateLimited { id: 2, secs: 2400 }));
        let q = read(&d).unwrap();
        assert_eq!(q.jobs[1].tries, 3);
        assert_eq!(
            q.pace_of(ME).refused_at,
            None,
            "the post that went up starts the wait over"
        );
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_refusal_recorded_by_another_command_holds_the_queue() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        update(&d, |q| {
            q.pace_mut(ME).refused(1_000_000 - 600);
            Ok(())
        })
        .unwrap();
        let mut fx = Fake::new(vec![ok(1)]);
        run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(fx.posts, vec![(1, 1_000_000 + 600)]);
        assert!(matches!(
            fx.events[0],
            Event::Waiting {
                secs: 600,
                refused: true,
                ..
            }
        ));
        std::fs::remove_dir_all(d).unwrap();
    }

    fn lost() -> Result<Posted, CliError> {
        Err(CliError::Upstream("HTTP 504 Gateway Timeout".into()).because(gallery::OUTCOME_UNKNOWN))
    }

    fn in_gallery(g: i64, title: &str, posted: i64) -> GalleryPost {
        let p = new_job(title, None).publication;
        GalleryPost {
            gallery_id: g,
            title: title.into(),
            description: Some(p.description),
            private: p.private,
            file_id: format!("group1/M00/{g}"),
            posted: Some(posted),
        }
    }

    #[test]
    fn a_lost_answer_is_looked_for_and_a_post_found_is_shared_not_sent_again() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        let mut fx = Fake::new(vec![lost()]);
        // Not there at the first look; there at the second.
        fx.recent = vec![
            Ok(vec![in_gallery(3, "Older", 999_000)]),
            Ok(vec![
                in_gallery(7, "A", 1_000_040),
                in_gallery(3, "Older", 999_000),
            ]),
        ];
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared, s.needs_a_look), (1, 1, 0));
        assert_eq!(fx.posts.len(), 1, "found, so not sent again");
        assert_eq!(fx.looks, vec![1_000_060, 1_000_180]);
        assert!(fx.lookups.is_empty(), "the list gave its FileId");
        assert_eq!(fx.shares, vec![1]);
        assert!(fx.events.contains(&Event::Found {
            id: 1,
            title: "A".into(),
            gallery_id: 7,
            posted: Some(1_000_040),
        }));
        let q = read(&d).unwrap();
        assert_eq!(q.jobs[0].gallery_id, Some(7));
        assert_eq!(
            q.pace_of(ME).last_post,
            Some(1_000_040),
            "paced from when it went up"
        );
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_look_skips_an_older_post_with_the_title_and_one_another_job_holds() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![ok(5), lost(), ok(9)]);
        // Job 1 holds 5. An "A" from before the upload is not it either.
        fx.recent = vec![
            Ok(vec![
                in_gallery(5, "A", 1_000_000),
                in_gallery(2, "A", 900_000),
            ]),
            Ok(vec![in_gallery(5, "A", 1_000_000)]),
            Ok(vec![in_gallery(5, "A", 1_000_000)]),
        ];
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(fx.looks.len(), 3);
        assert_eq!(fx.posts.len(), 3, "not found, so it went again");
        assert_eq!((s.posted, s.needs_a_look), (2, 0));
        assert!(fx.events.contains(&Event::NotFound { id: 2, secs: 480 }));
        assert_eq!(read(&d).unwrap().jobs[1].gallery_id, Some(9));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_post_with_the_title_but_another_description_or_visibility_is_not_taken() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost(), ok(9)]);
        let mut other_words = in_gallery(4, "A", 1_000_030);
        other_words.description = Some("Something else".into());
        let mut private = in_gallery(5, "A", 1_000_030);
        private.private = true;
        fx.recent = vec![Ok(vec![other_words, private]); 3];
        run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(fx.posts.len(), 2, "neither is it, so it went again");
        assert_eq!(read(&d).unwrap().jobs[0].gallery_id, Some(9));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_last_look_that_fails_leaves_the_job_unknown_after_one_that_worked() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost()]);
        let down = || Err(CliError::Upstream("Failed".into()));
        fx.recent = vec![Ok(vec![]), down(), down()];
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("--gallery-id"), "{}", e.message());
        assert_eq!((fx.posts.len(), fx.looks.len()), (1, 3));
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Unknown);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn pixels_the_gallery_already_has_are_looked_for_and_never_sent_again() {
        let already =
            || Err(CliError::Upstream("these pixels".into()).because(gallery::ALREADY_POSTED));
        // An earlier try's answer was lost and its post not listed then;
        // the try after gets 16. The post is as old as the first try, well
        // before the second, and is found with one look at once.
        let d = dir();
        let added = 1_000_000;
        add(&d, new_job("A", None), &stamp(added)).unwrap();
        let mut fx = Fake::new(vec![lost(), already()]);
        fx.now = added + 60;
        let first_try = fx.now;
        fx.recent = vec![Ok(vec![]), Ok(vec![]), Ok(vec![])];
        fx.recent.push(Ok(vec![
            in_gallery(8, "A", first_try),
            in_gallery(2, "A", added - 600),
        ]));
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, fx.posts.len(), fx.looks.len()), (1, 2, 4));
        let resend = fx.posts[1].1;
        assert!(resend - first_try > CLOCK_SLACK_S);
        assert_eq!(fx.looks[3], resend, "no wait before the look");
        assert_eq!(
            read(&d).unwrap().jobs[0].gallery_id,
            Some(8),
            "not the one from before the job"
        );
        std::fs::remove_dir_all(d).unwrap();
        // Not found: unknown, and not sent again.
        let d = dir();
        add(&d, new_job("A", None), &stamp(1_000_000)).unwrap();
        let mut fx = Fake::new(vec![already()]);
        assert!(run(&d, ME, 300, 0, &mut fx).is_err());
        assert_eq!((fx.posts.len(), fx.looks.len()), (1, 1));
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Unknown);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_retry_with_another_gallery_id_than_the_job_holds_is_refused() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        let mut fx = Fake::new(vec![ok(5)]);
        fx.share_fails = true;
        assert!(run(&d, ME, 300, 0, &mut fx).is_err());
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Failed);
        assert!(retry(&d, 1, Some(6)).is_err());
        let j = &read(&d).unwrap().jobs[0];
        assert_eq!(
            (j.state, j.gallery_id),
            (JobState::Failed, Some(5)),
            "left as it was"
        );
        assert_eq!(retry(&d, 1, Some(5)).unwrap(), JobState::Posted);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_found_post_older_than_the_record_keeps_the_last_post_and_the_refusal() {
        let mut p = Pace {
            last_post: Some(1_000),
            refused_at: Some(900),
            backoff_s: Some(2400),
        };
        let kept = p.clone();
        p.found(500);
        assert_eq!(p, kept, "older than both: nothing changes");
        p.found(950);
        assert_eq!(
            (p.last_post, p.refused_at),
            (Some(1_000), None),
            "made after the refusal"
        );
        p.found(2_000);
        assert_eq!(p.last_post, Some(2_000));

        // In a run: a 16 finds a post from long before.
        let d = dir();
        add(&d, new_job("A", None), &stamp(990_000)).unwrap();
        update(&d, |q| {
            *q.pace_mut(ME) = Pace {
                last_post: Some(999_990),
                refused_at: Some(999_000),
                backoff_s: Some(600),
            };
            Ok(())
        })
        .unwrap();
        let mut fx = Fake::new(vec![Err(
            CliError::Upstream("these pixels".into()).because(gallery::ALREADY_POSTED)
        )]);
        fx.recent = vec![Ok(vec![in_gallery(8, "A", 990_100)])];
        run(&d, ME, 300, 0, &mut fx).unwrap();
        let q = read(&d).unwrap();
        assert_eq!(q.jobs[0].gallery_id, Some(8));
        assert_eq!(
            (
                q.pace_of(ME).last_post,
                q.pace_of(ME).refused_at,
                q.pace_of(ME).backoff_s
            ),
            (Some(999_990), Some(999_000), Some(600))
        );
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn only_a_post_that_may_be_the_jobs_has_to_be_readable() {
        let unreadable = |g: i64, title: &str, private: bool| GalleryPost {
            gallery_id: g,
            title: title.into(),
            description: None,
            private,
            file_id: String::new(),
            posted: None,
        };
        // Unreadable posts with another title or visibility are skipped.
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost()]);
        fx.recent = vec![Ok(vec![
            unreadable(3, "Other", false),
            unreadable(4, "A", true),
            in_gallery(7, "A", 1_000_030),
        ])];
        run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(read(&d).unwrap().jobs[0].gallery_id, Some(7));
        std::fs::remove_dir_all(d).unwrap();
        // An older one with the title but no description is ruled out by
        // its date.
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost()]);
        let mut older = unreadable(6, "A", false);
        older.posted = Some(900_000);
        fx.recent = vec![Ok(vec![older, in_gallery(7, "A", 1_000_030)])];
        run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(read(&d).unwrap().jobs[0].gallery_id, Some(7));
        std::fs::remove_dir_all(d).unwrap();
        // One that may be the job's stops the run, the job unknown.
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost()]);
        fx.recent = vec![Ok(vec![unreadable(5, "A", false)])];
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("post 5"), "{}", e.message());
        assert_eq!((fx.posts.len(), fx.looks.len()), (1, 1));
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Unknown);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_16_for_a_job_whose_added_time_cannot_be_read_stops_without_looking() {
        let d = dir();
        add(&d, new_job("A", None), "not a time").unwrap();
        let mut fx = Fake::new(vec![Err(
            CliError::Upstream("these pixels".into()).because(gallery::ALREADY_POSTED)
        )]);
        fx.recent = vec![Ok(vec![in_gallery(8, "A", 0)])];
        assert!(run(&d, ME, 300, 0, &mut fx).is_err());
        assert!(fx.looks.is_empty());
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Unknown);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_post_lost_twice_and_not_found_stops_the_run_for_a_look() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        add(&d, new_job("B", None), "t").unwrap();
        let mut fx = Fake::new(vec![lost(), lost()]);
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("stopped at job 1"), "{}", e.message());
        assert!(e.message().contains("second time"), "{}", e.message());
        assert_eq!((fx.posts.len(), fx.looks.len()), (2, 6));
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Unknown);
        // The next run leaves it for a look and goes on with B.
        let mut fx = Fake::new(vec![ok(2)]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.needs_a_look), (1, 1));
        assert_eq!(retry(&d, 1, None).unwrap(), JobState::Queued);
        assert!(retry(&d, 2, None).is_err(), "a done job is not retried");
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_look_that_cannot_reach_the_gallery_stops_the_run_and_sends_nothing_again() {
        for (error, auth) in [
            (CliError::Upstream("Failed".into()), false),
            (CliError::Auth("signed out".into()), true),
        ] {
            let d = dir();
            add(&d, new_job("A", None), "t").unwrap();
            let mut fx = Fake::new(vec![lost()]);
            fx.recent = vec![Err(error.clone()), Err(error.clone()), Err(error)];
            let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
            assert_eq!(e.is_auth(), auth);
            assert_eq!(fx.posts.len(), 1);
            assert_eq!(fx.looks.len(), if auth { 1 } else { 3 });
            let j = &read(&d).unwrap().jobs[0];
            assert_eq!(j.state, JobState::Unknown);
            assert!(
                j.error.as_deref().unwrap().contains("looking for it"),
                "{:?}",
                j.error
            );
            std::fs::remove_dir_all(d).unwrap();
        }
    }

    #[test]
    fn a_retry_with_the_gallery_id_found_records_the_post_and_shares_it() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        add(&d, new_job("B", None), "t").unwrap();
        for id in [1, 2] {
            set_state(&d, id, JobState::Unknown).unwrap();
        }
        assert!(retry(&d, 1, Some(0)).is_err(), "not a gallery id");
        assert!(retry(&d, 1, Some(4)).is_ok());
        assert!(retry(&d, 1, Some(5)).is_err(), "it is no longer unknown");
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Posted);
        assert_eq!(
            retry(&d, 2, Some(6)).unwrap(),
            JobState::Done,
            "nothing to share"
        );
        let mut fx = Fake::new(vec![]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared), (0, 1));
        assert!(fx.posts.is_empty());
        assert_eq!(
            fx.lookups.len(),
            1,
            "its FileId is looked up from the id given"
        );
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_failed_share_keeps_the_post_and_retries_only_the_share() {
        let d = dir();
        let share = Share {
            face: 284,
            name: "A Clock".into(),
            description: "A".into(),
            changes: vec!["ClockImg={file_id}".into()],
        };
        add(&d, new_job("A", Some(share)), "t").unwrap();
        let mut fx = Fake::new(vec![ok(5)]);
        fx.share_fails = true;
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("gallery id 5"), "{}", e.message());
        assert_eq!(fx.share_calls, 1, "a share publishes, so it is sent once");
        assert_eq!(retry(&d, 1, None).unwrap(), JobState::Posted);
        let mut fx = Fake::new(vec![]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared), (0, 1));
        std::fs::remove_dir_all(d).unwrap();
    }

    fn posted_without_file_id(g: i64) -> Result<Posted, CliError> {
        Ok(Posted {
            gallery_id: Some(g),
            file_id: None,
            in_review: false,
        })
    }

    fn clock_share() -> Share {
        Share {
            face: 284,
            name: "A Clock".into(),
            description: "A".into(),
            changes: vec!["ClockImg={file_id}".into()],
        }
    }

    #[test]
    fn a_file_id_lookup_that_fails_is_asked_again_and_the_face_shared_once() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        let mut fx = Fake::new(vec![posted_without_file_id(5)]);
        fx.lookup_fails = 2;
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared, s.needs_a_look), (1, 1, 0));
        let t: Vec<i64> = fx.lookups.iter().map(|(_, t)| *t).collect();
        assert_eq!(t.len(), 3);
        assert_eq!((t[1] - t[0], t[2] - t[1]), (30, 120));
        let waits: Vec<u64> = fx
            .events
            .iter()
            .filter_map(|e| match e {
                Event::LookupRetry { id: 1, secs, .. } => Some(*secs),
                _ => None,
            })
            .collect();
        assert_eq!(waits, vec![30, 120]);
        assert_eq!(fx.share_calls, 1);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_lookup_that_keeps_failing_stops_the_run_and_a_retry_shares_without_posting() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        let mut fx = Fake::new(vec![posted_without_file_id(5)]);
        fx.lookup_fails = u32::MAX;
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("gallery id 5"), "{}", e.message());
        assert!(e.message().contains("failed 4 times"), "{}", e.message());
        assert_eq!((fx.lookups.len(), fx.share_calls), (4, 0));
        assert_eq!(retry(&d, 1, None).unwrap(), JobState::Posted);
        let mut fx = Fake::new(vec![]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!((s.posted, s.shared), (0, 1));
        assert!(fx.posts.is_empty());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_file_id_found_is_kept_so_a_retry_does_not_look_it_up_again() {
        let d = dir();
        add(&d, new_job("A", Some(clock_share())), "t").unwrap();
        let mut fx = Fake::new(vec![posted_without_file_id(5)]);
        fx.share_fails = true;
        assert!(run(&d, ME, 300, 0, &mut fx).is_err());
        assert_eq!((fx.lookups.len(), fx.share_calls), (1, 1));
        assert_eq!(
            read(&d).unwrap().jobs[0].file_id.as_deref(),
            Some("group1/M00/5")
        );
        assert_eq!(retry(&d, 1, None).unwrap(), JobState::Posted);
        let mut fx = Fake::new(vec![]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(s.shared, 1);
        assert!(fx.lookups.is_empty() && fx.posts.is_empty());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_lookup_that_is_not_an_upstream_failure_is_not_asked_again() {
        for error in [
            CliError::Auth("signed out".into()),
            CliError::Usage("bad".into()),
        ] {
            let d = dir();
            add(&d, new_job("A", Some(clock_share())), "t").unwrap();
            let mut fx = Fake::new(vec![posted_without_file_id(5)]);
            fx.lookup_fails = u32::MAX;
            fx.lookup_error = error.clone();
            let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
            assert_eq!(e.is_auth(), error.is_auth());
            assert_eq!((fx.lookups.len(), fx.share_calls), (1, 0));
            std::fs::remove_dir_all(d).unwrap();
        }
    }

    #[test]
    fn a_post_that_never_left_is_tried_again_a_minute_later() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let not_sent = || Err(CliError::Upstream("no route".into()).because(gallery::NOT_SENT));
        let mut fx = Fake::new(vec![not_sent(), not_sent(), ok(3)]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(s.posted, 1);
        let t0 = 1_000_000;
        assert_eq!(fx.posts, vec![(1, t0), (1, t0 + 60), (1, t0 + 120)]);
        let not_sent_events = fx
            .events
            .iter()
            .filter(|e| {
                matches!(
                    e,
                    Event::NotSent {
                        id: 1,
                        secs: 60,
                        ..
                    }
                )
            })
            .count();
        assert_eq!(not_sent_events, 2);
        // A post that goes up starts the count over: B gets three more
        // tries, a minute apart, and then the run stops on it.
        add(&d, new_job("B", None), "t").unwrap();
        let mut fx = Fake::new((0..4).map(|_| not_sent()).collect());
        fx.now = t0 + 120 + 300;
        let e = run(&d, ME, 300, 0, &mut fx).unwrap_err();
        assert!(e.message().contains("stopped at job 2"), "{}", e.message());
        let t1 = t0 + 120 + 300;
        assert_eq!(
            fx.posts,
            vec![(2, t1), (2, t1 + 60), (2, t1 + 120), (2, t1 + 180)]
        );
        let q = read(&d).unwrap();
        assert_eq!(q.jobs[1].state, JobState::Failed);
        assert!(q.jobs[1].error.as_deref().unwrap().contains("no route"));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn refusals_in_a_run_wait_twice_as_long_each_time_up_to_two_hours() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        let mut fx = Fake::new(vec![
            limited(),
            limited(),
            limited(),
            limited(),
            limited(),
            ok(1),
        ]);
        run(&d, ME, 0, 0, &mut fx).unwrap();
        let gaps: Vec<i64> = fx.posts.windows(2).map(|w| w[1].1 - w[0].1).collect();
        assert_eq!(gaps, vec![1200, 2400, 4800, 7200, 7200]);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn another_accounts_record_does_not_hold_this_one() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        update(&d, |q| {
            q.pace_mut(ME + 1).refused(1_000_000);
            Ok(())
        })
        .unwrap();
        let mut fx = Fake::new(vec![ok(1)]);
        run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(fx.posts, vec![(1, 1_000_000)]);
        // Both are kept: posting as one does not let the other post into
        // its refusal, or start its wait over.
        let q = read(&d).unwrap();
        assert_eq!(q.pace_of(ME).last_post, Some(1_000_000));
        assert_eq!(q.pace_of(ME + 1).refused_at, Some(1_000_000));
        update(&d, |q| {
            assert_eq!(q.pace_mut(ME + 1).refused(1_000_001), 40 * 60);
            Ok(())
        })
        .unwrap();
        std::fs::remove_dir_all(d).unwrap();
    }

    /// Only the run's own jobs go up, however many of another profile's are
    /// ahead of them, and only they are counted.
    #[test]
    fn a_run_leaves_another_profiles_jobs_alone() {
        let d = dir();
        let share = Share {
            face: 284,
            name: "Lake Clock".into(),
            description: "A lake".into(),
            changes: vec![],
        };
        for state in [JobState::Queued, JobState::Posted, JobState::Failed] {
            let new = new_job("Theirs", Some(share.clone()));
            let id = add_for(&d, "home", None, new).unwrap();
            set_state(&d, id, state).unwrap();
        }
        let mine = add(&d, new_job("Mine", None), "t").unwrap();
        let theirs = || -> Vec<serde_json::Value> {
            read(&d).unwrap().jobs[..3]
                .iter()
                .map(|j| serde_json::to_value(j).unwrap())
                .collect()
        };
        let before = theirs();
        let mut fx = Fake::new(vec![ok(1)]);
        let s = run(&d, ME, 300, 0, &mut fx).unwrap();
        assert_eq!(fx.posts, vec![(mine, 1_000_000)]);
        assert!(fx.shares.is_empty() && fx.lookups.is_empty());
        assert_eq!((s.posted, s.shared, s.queued, s.needs_a_look), (1, 0, 0, 0));
        assert_eq!(theirs(), before);
        let q = read(&d).unwrap();
        let left = q.left_for_others(|j| fx.owns(j), Some("studio"));
        let home = Left { goes: 2, look: 1 };
        assert_eq!(left, BTreeMap::from([("home".to_string(), home)]));
        std::fs::remove_dir_all(d).unwrap();
    }

    /// A job is for the account its profile was signed in to, so the same
    /// profile signed in as another one does not post it.
    #[test]
    fn a_job_for_another_account_stops_the_run_before_it_is_sent() {
        let d = dir();
        let bound = |id: Option<i64>| add_for(&d, "work", id, new_job("A", None)).unwrap();
        let first = bound(Some(ME));
        bound(Some(ME + 1));
        // The one that is the account's own does not go either.
        let mut fx = Fake::new(vec![]);
        let e = run(&d, ME, 0, 0, &mut fx).unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert_eq!(e.reason(), Some(OTHER_ACCOUNT));
        assert!(e.message().contains("job 2 "), "{}", e.message());
        assert!(fx.posts.is_empty());
        assert_eq!(read(&d).unwrap().jobs[0].state, JobState::Queued);

        // One that names no account becomes the account's on its first run,
        // and stays that when the run does not get it posted.
        remove(&d, 2).unwrap();
        let unnamed = bound(None);
        let mut fx = Fake::new(vec![ok(1), Err(CliError::Upstream("refused".into()))]);
        run(&d, ME, 0, 0, &mut fx).unwrap_err();
        assert_eq!(fx.posts.len(), 2);
        assert_eq!((fx.posts[0].0, fx.posts[1].0), (first, unnamed));
        retry(&d, unnamed, None).unwrap();
        let mut fx = Fake::new(vec![]);
        assert!(run(&d, ME + 1, 0, 0, &mut fx).is_err());
        assert!(fx.posts.is_empty());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_profile_with_waiting_jobs_is_not_signed_in_to_another_account() {
        let d = dir();
        let mine = |j: &Job| j.profile.as_deref() == Some("work");
        // Nothing queued: any account.
        allow_sign_in(&d, Some(ME), ME + 1, mine).unwrap();
        let id = add(&d, new_job("A", None), "t").unwrap();
        // Queued before any sign-in: whichever account comes first.
        allow_sign_in(&d, None, ME, mine).unwrap();
        assert_eq!(read(&d).unwrap().jobs[0].user_id, None);
        // The sign-in being replaced says whose it is.
        let e = allow_sign_in(&d, Some(ME), ME + 1, mine).unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert_eq!(e.reason(), Some(OTHER_ACCOUNT));
        assert_eq!(read(&d).unwrap().jobs[0].user_id, Some(ME));
        // So after signing out, the job still does.
        assert!(allow_sign_in(&d, None, ME + 1, mine).is_err());
        allow_sign_in(&d, None, ME, mine).unwrap();
        // Another profile's jobs do not count, nor do ones that are done.
        allow_sign_in(&d, None, ME + 1, |_| false).unwrap();
        set_state(&d, id, JobState::Done).unwrap();
        allow_sign_in(&d, None, ME + 1, mine).unwrap();
        std::fs::remove_dir_all(d).unwrap();
    }

    /// A 0.1.x file loads, and the first write moves it to a layout 0.1.x
    /// refuses (it reads up to 1), with its one pace kept for its account.
    #[test]
    fn a_layout_1_file_loads_and_is_written_as_layout_2() {
        let d = dir();
        std::fs::create_dir_all(&d).unwrap();
        let file = d.join("publish-queue.json");
        let pace = serde_json::json!({"last_post": 5, "refused_at": 1_000_000, "backoff_s": 2400});
        let job = serde_json::json!({
            "id": 4, "added_at": "t", "source": "a.json", "title": "A", "description": "",
            "category": 0, "private": false, "locked": false, "frames": 1, "md5": "00",
            "state": "queued"
        });
        let write = |account: Option<i64>| {
            let mut pace = pace.clone();
            if let Some(a) = account {
                pace["account"] = a.into();
            }
            let v = serde_json::json!({"version": 1, "next_id": 4, "pace": pace, "jobs": [job]});
            std::fs::write(&file, v.to_string()).unwrap();
        };
        let on_disk = || -> serde_json::Value {
            serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap()
        };

        write(Some(ME));
        for _ in 0..2 {
            let q = read(&d).unwrap();
            assert_eq!((q.jobs[0].id, &q.jobs[0].profile), (4, &None));
            assert_eq!(q.pace_of(ME).backoff_s, Some(2400));
            assert_eq!(*q.pace_of(ME + 1), Pace::default());
            assert_eq!(q.pace_of_job(&q.jobs[0]).backoff_s, Some(2400));
            // Read again as layout 2.
            update(&d, |_| Ok(())).unwrap();
            assert_eq!(on_disk()["version"], 2);
        }
        assert_eq!(on_disk()["pace"], serde_json::Value::Null);

        // One that names no account holds every account back.
        write(None);
        update(&d, |q| {
            assert_eq!(q.pace_mut(ME).refused(1_000_001), 4800);
            Ok(())
        })
        .unwrap();
        let q = read(&d).unwrap();
        assert_eq!(q.pace_of(ME).backoff_s, Some(4800));
        assert_eq!(q.pace_of(ME + 1).backoff_s, Some(2400));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_run_cut_off_mid_upload_leaves_the_job_unknown_not_queued() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        // As a run leaves it when it is stopped during the upload.
        set_state(&d, 1, JobState::Sending).unwrap();
        let mut fx = Fake::new(vec![]);
        let s = run(&d, ME, 0, 0, &mut fx).unwrap();
        assert!(fx.posts.is_empty(), "it is not sent again");
        assert_eq!(s.needs_a_look, 1);
        let j = &read(&d).unwrap().jobs[0];
        assert_eq!(j.state, JobState::Unknown);
        assert!(j
            .error
            .as_deref()
            .unwrap()
            .contains("may already be posted"));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn a_queue_file_from_a_newer_build_is_refused_and_kept() {
        let d = dir();
        std::fs::create_dir_all(&d).unwrap();
        let newer = r#"{"version": 3, "jobs": [{"id": 1, "state": "paused"}]}"#;
        std::fs::write(d.join("publish-queue.json"), newer).unwrap();
        let e = read(&d).unwrap_err();
        assert!(e.message().contains("newer pixoo"), "{}", e.message());
        assert!(add(&d, new_job("A", None), "t").is_err());
        assert_eq!(
            std::fs::read_to_string(d.join("publish-queue.json")).unwrap(),
            newer
        );
        add(&d, new_job("A", None), "t").unwrap_err();
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn wild_values_saturate_instead_of_wrapping() {
        let p = Pace {
            last_post: Some(i64::MAX - 5),
            refused_at: Some(i64::MAX - 5),
            backoff_s: Some(u64::MAX),
        };
        assert_eq!(p.held_until(), Some(i64::MAX));
        assert_eq!(p.next_post(u64::MAX), i64::MAX);
        let mut q = Pace {
            backoff_s: Some(u64::MAX),
            refused_at: Some(0),
            ..Pace::default()
        };
        assert_eq!(q.refused(1), MAX_BACKOFF_S);
        assert!(parse_duration("8d").is_err());
        assert!(parse_duration("200h").is_err());
        assert!(parse_duration("99999999999999999999h").is_err());
    }

    #[test]
    fn lingering_picks_up_a_job_added_while_waiting() {
        let d = dir();
        struct Late<'a> {
            fake: Fake,
            dir: &'a Path,
            added: bool,
        }
        impl Effects for Late<'_> {
            fn owns(&self, job: &Job) -> bool {
                self.fake.owns(job)
            }
            fn now(&self) -> i64 {
                self.fake.now
            }
            fn sleep(&mut self, secs: u64) {
                self.fake.sleep(secs);
                if !self.added {
                    add(self.dir, new_job("Late", None), "t").unwrap();
                    self.added = true;
                }
            }
            fn post(&mut self, job: &Job, file: Vec<u8>) -> Result<Posted, CliError> {
                self.fake.post(job, file)
            }
            fn file_id(&mut self, gallery_id: i64) -> Result<String, CliError> {
                self.fake.file_id(gallery_id)
            }
            fn recent_posts(&mut self) -> Result<Vec<GalleryPost>, CliError> {
                self.fake.recent_posts()
            }
            fn share(&mut self, job: &Job, file_id: &str) -> Result<(), CliError> {
                self.fake.share(job, file_id)
            }
            fn event(&mut self, e: Event) {
                self.fake.event(e);
            }
        }
        let mut fx = Late {
            fake: Fake::new(vec![ok(9)]),
            dir: &d,
            added: false,
        };
        let s = run(&d, ME, 300, 600, &mut fx).unwrap();
        assert_eq!(s.posted, 1);
        assert_eq!(fx.fake.events.last(), Some(&Event::Empty));
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn remove_and_prune_take_jobs_out() {
        let d = dir();
        add(&d, new_job("A", None), "t").unwrap();
        add(&d, new_job("B", None), "t").unwrap();
        assert!(file_path(&d, 2).exists());
        assert_eq!(remove(&d, 2).unwrap().title, "B");
        assert!(!file_path(&d, 2).exists());
        assert_eq!(remove(&d, 2).unwrap_err().exit_code(), 4);
        let mut fx = Fake::new(vec![ok(1)]);
        run(&d, ME, 0, 0, &mut fx).unwrap();
        assert_eq!(prune(&d).unwrap(), 1);
        assert!(read(&d).unwrap().jobs.is_empty());
        // Ids are not reused after a removal.
        assert_eq!(add(&d, new_job("C", None), "t").unwrap(), 3);
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn an_unreadable_queue_is_an_error_not_an_empty_queue() {
        let d = dir();
        std::fs::create_dir_all(&d).unwrap();
        std::fs::write(d.join("publish-queue.json"), "{not json").unwrap();
        assert!(read(&d).is_err());
        assert!(add(&d, new_job("A", None), "t").is_err());
        std::fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn share_changes_take_the_file_id() {
        let s = Share {
            face: 284,
            name: "n".into(),
            description: "d".into(),
            changes: vec!["ClockImg={file_id}".into(), "HourColor=#fff".into()],
        };
        assert!(s.needs_file_id());
        assert_eq!(s.changes_for("g/1"), vec!["ClockImg=g/1", "HourColor=#fff"]);
    }

    #[test]
    fn durations_read_as_people_write_them() {
        assert_eq!(parse_duration("90").unwrap(), 90);
        assert_eq!(parse_duration("90s").unwrap(), 90);
        assert_eq!(parse_duration("5m").unwrap(), 300);
        assert_eq!(parse_duration("2h").unwrap(), 7200);
        assert_eq!(parse_duration("1h30m").unwrap(), 5400);
        assert_eq!(parse_duration("168h").unwrap(), MAX_DURATION_S);
        for bad in ["", "m", "5x", "5m3", "-1"] {
            assert!(parse_duration(bad).is_err(), "{bad}");
        }
    }
}
