//! Profiles: one Divoom account each (cli-common DESIGN.md §2.5).
//!
//! Every command that acts on a Divoom account names it with the global
//! `--profile <NAME>`; there is no default, and without it such a command
//! exits 2 listing the profiles. Commands that only talk to the panel on
//! this network, render offline or run the local daemon touch no account
//! and need none.
//!
//! A profile's Divoom session is the vault entry `<profile>/session`, except
//! for the profile that adopted the sign-in kept before profiles
//! (`pixoo profiles adopt <NAME>`): that one keeps reading the keychain item
//! `divoom-session` where it always was, so its Always Allow grant carries
//! over. The GIPHY key and the `mcp --http` token are not an account's:
//! they stay single keychain items for the machine.

use std::cell::RefCell;
use std::fs::{File, TryLockError};
use std::path::{Path, PathBuf};
use std::sync::{Arc, RwLock};
use std::time::{Duration, Instant};

use pk_cli_auth::profile::Slot;
use pk_cli_auth::vault::{KeyStore, ProfileMove, QuietLoad, Vault};
use pk_cli_config::profile::command::{update_in, Change, ProfileHost};
use pk_cli_config::profile::{ProfileArg, ProfileName, Profiles};
use pk_cli_config::ConfigStore;
use pk_cli_core::CliError;
use pk_cli_secrets::{QuietRead, Secret};

use crate::config::{Config, BIN};
use crate::gallery::{Session, SESSION_ACCOUNT};

/// The vault entry, under `<profile>/`, a profile's Divoom session is kept in.
pub const SESSION_ENTRY: &str = "session";

/// Where sign-ins are kept: the keychain, for the adopted one, and the vault.
pub struct Stores {
    pub keychain: Arc<dyn KeyStore>,
    pub vault: Vault,
}

impl Stores {
    /// The machine's own.
    pub fn real() -> Result<Self, CliError> {
        Ok(Self {
            keychain: Arc::new(crate::secrets::store()),
            vault: vault()?,
        })
    }
}

/// The profile a command runs as, and where its Divoom session is kept.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Account {
    pub name: ProfileName,
    pub slot: Slot,
}

impl Account {
    /// The profile `--profile` names, checked against the configured ones.
    /// Reads the config only: no keychain, no network.
    pub fn select(flag: &ProfileArg, store: &ConfigStore) -> Result<Self, CliError> {
        let cfg: Config = store.load()?;
        Ok(Self::of(flag.require(&cfg.profiles, BIN)?, &cfg.profiles))
    }

    /// [`select`](Self::select), with the profile held as it is for as long
    /// as the returned file is open: `profiles rename` and `remove` refuse
    /// it meanwhile, so a post, its queue entry or a sign-in never lands
    /// under a name that moved, went, or became another account's partway.
    pub fn hold(flag: &ProfileArg, store: &ConfigStore) -> Result<(Self, File), CliError> {
        let name = Self::select(flag, store)?.name;
        let path = in_use_path(&crate::config::state_dir(store)?, &name);
        let file = open_lock(&path)?;
        let end = Instant::now() + HOLD_WAIT;
        loop {
            match file.try_lock_shared() {
                // Read again: a rename or remove may have ended just before.
                Ok(()) => return Ok((Self::select(flag, store)?, file)),
                Err(TryLockError::WouldBlock) if Instant::now() < end => {
                    std::thread::sleep(Duration::from_millis(50));
                }
                Err(TryLockError::WouldBlock) => {
                    return Err(CliError::Upstream(format!(
                        "profile `{name}` is being renamed or removed by another `{BIN} profiles`"
                    )))
                }
                Err(TryLockError::Error(e)) => return Err(lock_error("locking", &path, e)),
            }
        }
    }

    pub fn of(name: ProfileName, profiles: &Profiles) -> Self {
        let slot = Slot::of(profiles, &name, SESSION_ENTRY);
        Self { name, slot }
    }

    /// The keychain account `auth key` checks: the adopted item, or the
    /// vault's key.
    pub fn keychain_item(&self) -> Option<&str> {
        match &self.slot {
            Slot::Keychain(account) => Some(account),
            Slot::Vault(_) => None,
        }
    }

    /// Whether this profile adopted the sign-in kept before profiles.
    pub fn adopted(&self) -> bool {
        matches!(self.slot, Slot::Keychain(_))
    }

    /// Whether this profile may post `job` from the publish queue: one
    /// queued under it, or, for the adopted profile, one from before
    /// profiles.
    pub fn owns_job(&self, job: &crate::publishing::Job) -> bool {
        match &job.profile {
            Some(p) => p == self.name.as_str(),
            None => self.adopted(),
        }
    }

    /// The profile's Divoom session, when it is signed in.
    pub fn session(&self) -> Result<Option<Session>, CliError> {
        self.session_in(&Stores::real()?)
    }

    fn session_in(&self, stores: &Stores) -> Result<Option<Session>, CliError> {
        let raw = match &self.slot {
            Slot::Keychain(account) => stores.keychain.get(account)?,
            Slot::Vault(entry) => stores.vault.get(entry)?,
        };
        match raw {
            Some(raw) => self.parse(&raw),
            None => Ok(None),
        }
    }

    /// The session when it can be read without a keychain dialog, for what
    /// is only better with it: which account a queued post is for. Anything
    /// in the way is `None`.
    pub fn session_quiet(&self) -> Option<Session> {
        self.session_quiet_in(&Stores::real().ok()?)
    }

    fn session_quiet_in(&self, stores: &Stores) -> Option<Session> {
        let raw = match &self.slot {
            Slot::Keychain(account) => match stores.keychain.get_quiet(account).ok()? {
                QuietRead::Found(raw) => raw,
                _ => return None,
            },
            Slot::Vault(entry) => {
                let vault = &stores.vault;
                if !vault.contains(entry).ok()? {
                    return None;
                }
                match vault.load_key_quietly().ok()? {
                    QuietLoad::Loaded => vault.get(entry).ok()??,
                    _ => return None,
                }
            }
        };
        self.parse(&raw).ok()?
    }

    fn parse(&self, raw: &Secret) -> Result<Option<Session>, CliError> {
        serde_json::from_str(raw.expose()).map(Some).map_err(|_| {
            CliError::Auth(format!(
                "the stored Divoom session of profile `{}` cannot be read; run `{BIN} --profile {} \
                 auth login` again",
                self.name, self.name
            ))
        })
    }

    /// The session, or the error that says how to sign in.
    pub fn need_session(&self) -> Result<Session, CliError> {
        self.session()?.ok_or_else(|| {
            CliError::Auth(format!(
                "profile `{}` is not signed in to Divoom; run `{BIN} --profile {} auth login \
                 --account <account>`",
                self.name, self.name
            ))
        })
    }

    fn save_session(&self, stores: &Stores, session: &Session) -> Result<(), CliError> {
        let raw = Secret::new(serde_json::to_string(session).expect("session serializes"));
        match &self.slot {
            Slot::Keychain(account) => stores.keychain.set(account, &raw),
            Slot::Vault(entry) => stores.vault.put(entry, &raw),
        }
    }

    /// Keeps `session`, which Divoom just gave, as this profile's sign-in,
    /// unless that would hand another account what is the earlier one's: the
    /// profile's waiting posts in `state_dir`, or, under another config
    /// (`other`), the sign-in every config shares. Refused, it leaves the
    /// stored sign-in as it was. Answers how many waiting posts named no
    /// account and are now this one's.
    pub fn sign_in(
        &self,
        stores: &Stores,
        state_dir: &Path,
        other: bool,
        session: &Session,
    ) -> Result<usize, CliError> {
        use crate::publishing;
        let mine = |j: &publishing::Job| self.owns_job(j);
        // Which account the profile was signed in to is read only when
        // something depends on it.
        let unnamed = |j: &publishing::Job| j.waits() && j.user_id.is_none() && mine(j);
        let before = if other {
            // Not known to be replaceable without it.
            self.session_in(stores)?
        } else if publishing::read(state_dir)?.jobs.iter().any(unnamed) {
            // What cannot be read cannot be kept either.
            self.session_in(stores).unwrap_or_default()
        } else {
            None
        }
        .map(|s| s.user_id);
        refuse_replacing_shared(other, self, before, session.user_id)?;
        publishing::allow_sign_in(state_dir, before, session.user_id, mine)?;
        self.save_session(stores, session)?;
        publishing::bind(state_dir, session.user_id, mine)
    }

    /// Adds a post to the publish queue as this profile's, for the account
    /// it is signed in to when that can be read without a dialog.
    pub fn queue(
        &self,
        stores: &Stores,
        state_dir: &Path,
        new: crate::publishing::NewJob,
        now: &str,
    ) -> Result<u32, CliError> {
        let owner = crate::publishing::Owner {
            profile: self.name.to_string(),
            user_id: self.session_quiet_in(stores).map(|s| s.user_id),
        };
        crate::publishing::add(state_dir, owner, new, now)
    }

    /// Sign the profile out. `true` when it was signed in.
    pub fn delete_session(&self) -> Result<bool, CliError> {
        match &self.slot {
            Slot::Keychain(account) => crate::secrets::store().delete(account),
            Slot::Vault(entry) => vault()?.delete(entry),
        }
    }
}

/// How long an account command waits for a `profiles rename` or `remove` of
/// its profile to finish.
const HOLD_WAIT: Duration = Duration::from_secs(10);

/// The file commands running as `name` hold locked (shared), and `profiles
/// rename` and `remove` of it lock alone.
fn in_use_path(state_dir: &Path, name: &ProfileName) -> PathBuf {
    state_dir
        .join("profiles-in-use")
        .join(format!("{name}.lock"))
}

fn lock_error(doing: &str, path: &Path, e: std::io::Error) -> CliError {
    CliError::Other(format!("{doing} {}: {e}", path.display()))
}

fn open_lock(path: &Path) -> Result<File, CliError> {
    if let Some(dir) = path.parent() {
        std::fs::create_dir_all(dir).map_err(|e| lock_error("creating", dir, e))?;
    }
    std::fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(path)
        .map_err(|e| lock_error("opening", path, e))
}

/// Refuses a `publish-queue run` while posts queued before profiles wait
/// and no profile has adopted the sign-in they were queued under: no run
/// would post them, so they would be skipped. Once one has, they are that
/// profile's.
pub fn refuse_ownerless_jobs(unowned: usize, profiles: &Profiles) -> Result<(), CliError> {
    if unowned == 0 || profiles.legacy_owner().is_some() {
        return Ok(());
    }
    Err(CliError::Usage(format!(
        "{unowned} job(s) in the publish queue were queued before profiles, and no profile has \
         adopted the sign-in they were queued under; nothing was posted"
    ))
    .with_remedy(format!(
        "name that sign-in with `{BIN} profiles adopt <NAME>` and run the queue as that profile, \
         or drop each job with `{BIN} publish-queue remove <id>` (`{BIN} publish-queue list` \
         shows them)"
    )))
}

/// Whether `--config` names a config other than the one used without it
/// (naming that one is not another).
pub fn other_config(flag: Option<&PathBuf>) -> Result<bool, CliError> {
    let Some(given) = flag else {
        return Ok(false);
    };
    let full = |p: &Path| {
        // The file may not exist yet; its directory settles where it is.
        std::fs::canonicalize(p)
            .ok()
            .or_else(|| {
                let dir = p.parent().filter(|d| !d.as_os_str().is_empty());
                let dir = std::fs::canonicalize(dir.unwrap_or(Path::new("."))).ok()?;
                Some(dir.join(p.file_name()?))
            })
            .unwrap_or_else(|| p.to_path_buf())
    };
    Ok(full(given) != full(&crate::config::store(None).path()?))
}

/// Refuses to move or remove a sign-in under another config (`other`):
/// sign-ins are kept once per user, by profile name, so the default config's
/// profile of that name uses the same one. With none kept there is nothing
/// to lose. Asks the keychain without a dialog.
pub fn refuse_shared_sign_in(
    other: bool,
    doing: &str,
    acct: &Account,
    keychain: &dyn KeyStore,
    vault: &Vault,
) -> Result<(), CliError> {
    let kept = other
        && match &acct.slot {
            Slot::Vault(entry) => vault.contains(entry)?,
            Slot::Keychain(item) => !matches!(
                keychain.get_quiet(item)?,
                QuietRead::Absent | QuietRead::AbsentLocked
            ),
        };
    if !kept {
        return Ok(());
    }
    let name = &acct.name;
    Err(CliError::Usage(format!(
        "`{doing}` is refused with `--config`: the sign-in of profile `{name}` is kept once for \
         every config on this computer, and the default config may use it; nothing was changed"
    ))
    .with_remedy(format!(
        "run it without `--config` (a profile that config does not have is first added with \
         `{BIN} profiles add {name}`, or `{BIN} profiles adopt {name}` for the sign-in from \
         before profiles)"
    )))
}

/// Refuses a sign-in under another config (`other`) that would replace the
/// one kept for `acct` with a different account, which the default config's
/// profile of that name would then act as.
pub fn refuse_replacing_shared(
    other: bool,
    acct: &Account,
    before: Option<i64>,
    account: i64,
) -> Result<(), CliError> {
    if !other || before.is_none_or(|b| b == account) {
        return Ok(());
    }
    Err(CliError::Usage(format!(
        "profile `{}` is signed in to another Divoom account, and that sign-in is kept once for \
         every config on this computer; nothing was changed",
        acct.name
    ))
    .with_remedy(
        "use another profile name for this account, or sign in without `--config` to change it \
         everywhere",
    ))
}

/// Says what can be done with the posts that keep a profile from being
/// removed, by the state each is in.
fn waiting_remedy(jobs: &[&crate::publishing::Job], name: &ProfileName) -> String {
    use crate::publishing::JobState;
    let ids = |of: &[JobState]| {
        let ids: Vec<String> = jobs
            .iter()
            .filter(|j| of.contains(&j.state))
            .map(|j| j.id.to_string())
            .collect();
        (!ids.is_empty()).then(|| ids.join(", "))
    };
    let run = format!("`{BIN} --profile {name} publish-queue run`");
    let mut say = Vec::new();
    if let Some(ids) = ids(&[JobState::Queued, JobState::Posted]) {
        say.push(format!("job {ids}: {run} finishes it"));
    }
    if let Some(ids) = ids(&[JobState::Failed]) {
        say.push(format!(
            "job {ids} failed: fix the cause (`{BIN} publish-queue list` has it), put it back in \
             line with `{BIN} publish-queue retry <id>`, then {run}"
        ));
    }
    if let Some(ids) = ids(&[JobState::Unknown]) {
        say.push(format!(
            "job {ids} may already be posted: look in the gallery (`{BIN} --profile {name} \
             community posts`), then `{BIN} publish-queue retry <id> --gallery-id <gallery id>` if \
             it is there or `{BIN} publish-queue retry <id>` if not, then {run}"
        ));
    }
    if let Some(ids) = ids(&[JobState::Sending]) {
        say.push(format!(
            "job {ids} was being sent when its run stopped: {run} marks it unknown, to be looked up"
        ));
    }
    say.push(format!(
        "`{BIN} publish-queue remove <id>` drops a job instead"
    ));
    say.join("; ")
}

/// The CLI's vault: its key in the keychain service `piekstra.pixoo` (or
/// `PIXOO_KEYCHAIN_SERVICE`), its entries in `~/.config/pixoo/vault/`.
pub fn vault() -> Result<Vault, CliError> {
    Vault::for_binary(BIN)
}

static ACTIVE: RwLock<Option<String>> = RwLock::new(None);

/// Remember the profile this process runs as, for [`PF`].
pub fn set_active(name: &ProfileName) {
    *ACTIVE.write().unwrap_or_else(|e| e.into_inner()) = Some(name.to_string());
}

/// The profile flag a printed command carries: `--profile work` for the
/// profile this process runs as, `--profile <NAME>` when it runs as none.
/// Write `{PF}` in every message that names an account command.
pub struct ProfileFlag;
pub const PF: ProfileFlag = ProfileFlag;

impl std::fmt::Display for ProfileFlag {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match &*ACTIVE.read().unwrap_or_else(|e| e.into_inner()) {
            Some(name) => write!(f, "--profile {name}"),
            None => f.write_str("--profile <NAME>"),
        }
    }
}

/// Whether this computer posted to Divoom before a profile was made, by the
/// records posting leaves. Looks at files only, never the keychain.
pub fn used_before_profiles(state_dir: &Path) -> bool {
    ["publish-queue.json", "published-designs.json"]
        .iter()
        .any(|f| state_dir.join(f).exists())
}

/// The `profiles` command's view of pixoo: the profiles in its config, each
/// profile's session in the vault, and the adopted one in its keychain item.
pub struct Host<'a> {
    pub store: &'a ConfigStore,
    pub keychain: Arc<dyn KeyStore>,
    pub vault: &'a Vault,
    /// Where the publish queue is: its jobs name their profile.
    pub state_dir: PathBuf,
    pub quiet: bool,
    /// `--config` names a config other than the default ([`other_config`]).
    pub other_config: bool,
    /// The profile being renamed or removed, locked until this is dropped,
    /// which is after the change is in the config.
    pub held: RefCell<Option<File>>,
}

impl Host<'_> {
    /// Keep every account command off `name` until this is dropped; refused,
    /// with nothing changed, while one is running as it.
    fn hold_alone(&self, name: &ProfileName) -> Result<(), CliError> {
        let path = in_use_path(&self.state_dir, name);
        let file = open_lock(&path)?;
        match file.try_lock() {
            Ok(()) => {
                self.held.replace(Some(file));
                Ok(())
            }
            Err(TryLockError::WouldBlock) => Err(CliError::Usage(format!(
                "another `{BIN}` command is running as profile `{name}` (a post, a \
                 `publish-queue run`, or a sign-in); nothing was changed"
            ))
            .with_remedy("run this again once it has finished")),
            Err(TryLockError::Error(e)) => Err(lock_error("locking", &path, e)),
        }
    }

    /// `now`: the name to sign in under again, when the profile is kept.
    fn note(&self, done: &ProfileMove, now: Option<&ProfileName>) {
        if done.unreadable > 0 && !self.quiet {
            eprintln!(
                "note: {} file(s) in {} do not decrypt and were left as they are; they may \
                 hold this profile's sign-in{}",
                done.unreadable,
                self.vault.dir().display(),
                now.map(|n| format!(", which `{BIN} --profile {n} auth login` replaces"))
                    .unwrap_or_default()
            );
        }
    }
}

impl ProfileHost for Host<'_> {
    fn bin(&self) -> &str {
        BIN
    }

    fn load(&self) -> Result<Profiles, CliError> {
        Ok(self.store.load::<Config>()?.profiles)
    }

    fn save(&self, profiles: &Profiles) -> Result<(), CliError> {
        self.update(&mut |now| {
            *now = profiles.clone();
            Ok(())
        })
    }

    fn update(&self, change: Change<'_>) -> Result<(), CliError> {
        update_in(self.store, |cfg: &mut Config| &mut cfg.profiles, change)
    }

    fn rename_data(&self, from: &ProfileName, to: &ProfileName) -> Result<(), CliError> {
        self.hold_alone(from)?;
        // An adopted session stays in its keychain item: the profile points
        // at it, whatever the profile is called.
        let profiles = self.load()?;
        if profiles.legacy_credential(from).is_none() {
            refuse_shared_sign_in(
                self.other_config,
                "profiles rename",
                &Account::of(from.clone(), &profiles),
                &*self.keychain,
                self.vault,
            )?;
            let done = self.vault.rename_profile(from.as_str(), to.as_str())?;
            self.note(&done, Some(to));
        }
        crate::publishing::rename_profile(&self.state_dir, from.as_str(), to.as_str())
    }

    fn remove_data(&self, name: &ProfileName, legacy: Option<&str>) -> Result<(), CliError> {
        self.hold_alone(name)?;
        // Before anything goes: a post left in the queue would go up
        // as whichever account is given this name next.
        let acct = Account::of(name.clone(), &self.load()?);
        refuse_shared_sign_in(
            self.other_config,
            "profiles remove",
            &acct,
            &*self.keychain,
            self.vault,
        )?;
        let queue = crate::publishing::read(&self.state_dir)?;
        let waiting = |j: &crate::publishing::Job| j.waits() && acct.owns_job(j);
        if let Some(ids) = queue.ids(waiting) {
            let jobs: Vec<_> = queue.jobs.iter().filter(|j| waiting(j)).collect();
            return Err(CliError::Usage(format!(
                "profile `{name}` has posts in the publish queue (job {ids}); nothing was removed"
            ))
            .with_remedy(waiting_remedy(&jobs, name)));
        }
        if let Some(account) = legacy {
            self.keychain.delete(account)?;
            return Ok(());
        }
        let done = self.vault.remove_profile(name.as_str())?;
        self.note(&done, None);
        Ok(())
    }

    fn legacy_credential(&self) -> Result<Option<String>, CliError> {
        // Before profiles the one Divoom session was the keychain item
        // `divoom-session`. Look without a dialog; only a build the item
        // has not granted yet needs the person, and `adopt` is run at the
        // keyboard, once.
        let present = match self.keychain.get_quiet(SESSION_ACCOUNT)? {
            QuietRead::Found(_) => true,
            QuietRead::Absent | QuietRead::AbsentLocked => false,
            // NeedsPerson, Unsupported, and anything a later cli-common adds.
            _ => self.keychain.get(SESSION_ACCOUNT)?.is_some(),
        };
        Ok(present.then(|| SESSION_ACCOUNT.to_string()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use pk_cli_auth::vault::MemoryKeys;
    use pk_cli_config::profile::command::{run, ProfilesCommand};
    use pk_cli_core::CommonArgs;

    fn name(n: &str) -> ProfileName {
        ProfileName::parse(n).unwrap()
    }

    /// A keychain whose quiet answer is chosen, and which counts the full
    /// reads, the ones that can raise a dialog.
    struct QuietKeys {
        quiet: fn() -> QuietRead,
        /// Whether a full read finds the item.
        full: bool,
        asked: std::sync::atomic::AtomicUsize,
    }

    impl KeyStore for QuietKeys {
        fn get(&self, _account: &str) -> Result<Option<Secret>, CliError> {
            self.asked.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            Ok(self.full.then(|| session("someone@example.com")))
        }
        fn set(&self, _account: &str, _value: &Secret) -> Result<(), CliError> {
            panic!("a look writes nothing")
        }
        fn delete(&self, _account: &str) -> Result<bool, CliError> {
            panic!("a look deletes nothing")
        }
        fn get_quiet(&self, _account: &str) -> Result<QuietRead, CliError> {
            Ok((self.quiet)())
        }
    }

    fn new_job() -> crate::publishing::NewJob {
        crate::publishing::NewJob {
            source: "x.json".into(),
            publication: crate::gallery::Publication {
                title: "Tiny Lake".into(),
                description: String::new(),
                category: 5,
                private: true,
                locked: false,
            },
            frames: 1,
            md5: String::new(),
            file: vec![1],
            share: None,
        }
    }

    struct Fixture {
        _dir: tempfile::TempDir,
        store: ConfigStore,
        keys: Arc<MemoryKeys>,
        vault: Vault,
    }

    impl Fixture {
        fn new() -> Self {
            let dir = tempfile::tempdir().unwrap();
            let store = crate::config::store(Some(&dir.path().join("config.json")));
            let vault_keys = MemoryKeys::new();
            let vault = Vault::new(vault_keys, dir.path().join("vault"));
            Self {
                store,
                keys: Arc::new(MemoryKeys::new()),
                vault,
                _dir: dir,
            }
        }

        fn state_dir(&self) -> PathBuf {
            self._dir.path().join("state")
        }

        fn queue(&self, profile: Option<&str>) -> u32 {
            use crate::publishing::{add, update, Owner};
            std::fs::create_dir_all(self.state_dir()).unwrap();
            let owner = Owner {
                profile: profile.unwrap_or_default().into(),
                user_id: None,
            };
            let id = add(&self.state_dir(), owner, new_job(), "2026-12-01T00:00:00Z").unwrap();
            if profile.is_none() {
                update(&self.state_dir(), |q| {
                    q.job_mut(id).unwrap().profile = None;
                    Ok(())
                })
                .unwrap();
            }
            id
        }

        fn owned(&self, profile: &str) -> Vec<u32> {
            let acct = Account::of(name(profile), &self.profiles());
            crate::publishing::read(&self.state_dir())
                .unwrap()
                .jobs
                .iter()
                .filter(|j| acct.owns_job(j))
                .map(|j| j.id)
                .collect()
        }

        fn host(&self) -> Host<'_> {
            Host {
                store: &self.store,
                keychain: self.keys.clone(),
                vault: &self.vault,
                state_dir: self.state_dir(),
                quiet: true,
                other_config: false,
                held: RefCell::new(None),
            }
        }

        fn run(&self, cmd: ProfilesCommand) -> Result<(), CliError> {
            let common = CommonArgs {
                json: true,
                quiet: true,
                ..CommonArgs::default()
            };
            run(&cmd, &self.host(), &common)
        }

        fn profiles(&self) -> Profiles {
            self.host().load().unwrap()
        }
    }

    fn session(email: &str) -> Secret {
        Secret::new(format!(
            r#"{{"email":"{email}","user_id":900001,"token":1}}"#
        ))
    }

    #[test]
    fn adopt_names_the_earlier_session_in_place_without_moving_it() {
        let f = Fixture::new();
        // Nothing to adopt before a sign-in exists.
        let e = f
            .run(ProfilesCommand::Adopt {
                name: "work".into(),
            })
            .unwrap_err();
        assert_eq!(e.exit_code(), 2);

        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        let profiles = f.profiles();
        assert_eq!(
            profiles.legacy_credential(&name("work")),
            Some(SESSION_ACCOUNT)
        );
        assert_eq!(
            Account::of(name("work"), &profiles).slot,
            Slot::Keychain(SESSION_ACCOUNT.into())
        );
        // The item is where it was.
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());

        // A profile added since keeps its session in the vault.
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        assert_eq!(
            Account::of(name("home"), &f.profiles()).slot,
            Slot::Vault("home/session".into())
        );
    }

    #[test]
    fn list_add_rename_remove_move_the_vault_entries() {
        let f = Fixture::new();
        f.run(ProfilesCommand::List).unwrap();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        assert_eq!(
            f.run(ProfilesCommand::Add {
                name: "home".into()
            })
            .unwrap_err()
            .exit_code(),
            2
        );
        f.vault
            .put("home/session", &session("someone@example.com"))
            .unwrap();

        f.run(ProfilesCommand::Rename {
            from: "home".into(),
            to: "family".into(),
        })
        .unwrap();
        let names: Vec<String> = f.profiles().names().map(|n| n.to_string()).collect();
        assert_eq!(names, ["family"]);
        assert!(f.vault.get("home/session").unwrap().is_none());
        assert!(f.vault.get("family/session").unwrap().is_some());

        f.run(ProfilesCommand::Remove {
            name: "family".into(),
            force: true,
        })
        .unwrap();
        assert!(f.profiles().is_empty());
        assert!(f.vault.names().unwrap().is_empty());
    }

    #[test]
    fn an_adopted_profile_renames_in_place_and_its_removal_deletes_the_item() {
        let f = Fixture::new();
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        f.run(ProfilesCommand::Rename {
            from: "work".into(),
            to: "studio".into(),
        })
        .unwrap();
        let profiles = f.profiles();
        assert_eq!(
            profiles.legacy_credential(&name("studio")),
            Some(SESSION_ACCOUNT)
        );
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());

        f.run(ProfilesCommand::Remove {
            name: "studio".into(),
            force: true,
        })
        .unwrap();
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_none());
        assert!(f.profiles().is_empty());
    }

    #[test]
    fn the_earlier_session_is_found_with_a_quiet_read() {
        let f = Fixture::new();
        let look = |quiet: fn() -> QuietRead, full: bool| {
            let keys = Arc::new(QuietKeys {
                quiet,
                full,
                asked: Default::default(),
            });
            let host = Host {
                keychain: keys.clone(),
                ..f.host()
            };
            let found = host.legacy_credential().unwrap().is_some();
            (found, keys.asked.load(std::sync::atomic::Ordering::SeqCst))
        };
        // A quiet answer settles it: no read that could raise a dialog. The
        // full read would say otherwise here, so it shows if it is used.
        let item = || QuietRead::Found(session("someone@example.com"));
        assert_eq!(look(item, false), (true, 0));
        assert_eq!(look(|| QuietRead::Absent, true), (false, 0));
        assert_eq!(look(|| QuietRead::AbsentLocked, true), (false, 0));
        // Without one, a single full read does.
        for quiet in [|| QuietRead::NeedsPerson, || QuietRead::Unsupported] {
            assert_eq!(look(quiet, true), (true, 1));
            assert_eq!(look(quiet, false), (false, 1));
        }
    }

    /// Under another config, a sign-in the default config may use is not
    /// moved, removed or replaced; a profile with none kept can change.
    #[test]
    fn another_config_does_not_touch_a_shared_sign_in() {
        let f = Fixture::new();
        let sealed = session("someone@example.com");
        f.keys.set(SESSION_ACCOUNT, &sealed).unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        for n in ["home", "spare"] {
            f.run(ProfilesCommand::Add { name: n.into() }).unwrap();
        }
        f.vault.put("home/session", &sealed).unwrap();
        let before = f.profiles();
        let run = |cmd: ProfilesCommand| {
            let host = Host {
                other_config: true,
                ..f.host()
            };
            let common = CommonArgs {
                json: true,
                quiet: true,
                ..CommonArgs::default()
            };
            run(&cmd, &host, &common)
        };
        let rename = |from: &str, to: &str| {
            run(ProfilesCommand::Rename {
                from: from.into(),
                to: to.into(),
            })
        };
        let remove = |n: &str| {
            run(ProfilesCommand::Remove {
                name: n.into(),
                force: true,
            })
        };
        for e in [rename("home", "family"), remove("home"), remove("work")] {
            let e = e.unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert!(e.message().contains("every config"), "{e:?}");
        }
        assert_eq!(f.profiles(), before);
        assert!(f.vault.get("home/session").unwrap().is_some());
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());

        let home = Account::of(name("home"), &before);
        assert!(refuse_replacing_shared(true, &home, Some(1), 2).is_err());
        refuse_replacing_shared(true, &home, Some(1), 1).unwrap();
        refuse_replacing_shared(true, &home, None, 2).unwrap();
        refuse_replacing_shared(false, &home, Some(1), 2).unwrap();

        rename("spare", "other").unwrap();
        remove("other").unwrap();
        // Renaming the adopted one moves no sign-in.
        rename("work", "studio").unwrap();
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());
        // And the default config changes its own.
        f.run(ProfilesCommand::Remove {
            name: "home".into(),
            force: true,
        })
        .unwrap();
        assert!(f.vault.get("home/session").unwrap().is_none());
    }

    /// Signing in as another account is refused, with the stored sign-in as
    /// it was, while posts wait for the earlier one, or under another
    /// config; posts that name no account are claimed and counted. The same
    /// for a profile in the vault and for the adopted one.
    #[test]
    fn a_sign_in_is_kept_only_when_it_takes_nothing_from_another_account() {
        for adopted in [false, true] {
            let f = Fixture::new();
            let stores = Stores {
                keychain: f.keys.clone(),
                vault: Vault::new(MemoryKeys::new(), f._dir.path().join("sign-ins")),
            };
            let slot = if adopted {
                Slot::Keychain(SESSION_ACCOUNT.into())
            } else {
                Slot::Vault("home/session".into())
            };
            let home = Account {
                name: name("home"),
                slot,
            };
            let of = |user_id: i64| Session {
                email: format!("{user_id}@example.com"),
                user_id,
                token: user_id,
            };
            let stored = || home.session_in(&stores).unwrap().map(|s| s.user_id);
            let sign_in = |id: i64| home.sign_in(&stores, &f.state_dir(), false, &of(id));
            let elsewhere = |id: i64| home.sign_in(&stores, &f.state_dir(), true, &of(id));
            let queue = || home.queue(&stores, &f.state_dir(), new_job(), "t").unwrap();
            let account_of = |id: u32| {
                let q = crate::publishing::read(&f.state_dir()).unwrap();
                let job = q.jobs.into_iter().find(|j| j.id == id).unwrap();
                assert_eq!(job.profile.as_deref(), Some("home"));
                job.user_id
            };

            // Queued before any sign-in: the first one claims it.
            let unnamed = queue();
            assert_eq!(account_of(unnamed), None);
            assert_eq!(sign_in(1).unwrap(), 1);
            assert_eq!((stored(), account_of(unnamed)), (Some(1), Some(1)));
            // Queued since: it names the account from the start.
            let named = queue();
            assert_eq!(account_of(named), Some(1));

            // Waiting posts keep the profile with their account.
            let e = sign_in(2).unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert_eq!(stored(), Some(1), "the stored sign-in changed");
            assert_eq!(sign_in(1).unwrap(), 0);

            // One that names none is the stored account's, not the new one's.
            for id in [unnamed, named] {
                crate::publishing::remove(&f.state_dir(), id).unwrap();
            }
            let late = f.queue(Some("home"));
            assert_eq!(sign_in(2).unwrap_err().exit_code(), 2);
            assert_eq!((stored(), account_of(late)), (Some(1), Some(1)));
            crate::publishing::remove(&f.state_dir(), late).unwrap();

            // With nothing waiting the account may change, but not under
            // another config, where the default one may use it.
            let e = elsewhere(2).unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert_eq!(stored(), Some(1), "the shared sign-in changed");
            assert_eq!(elsewhere(1).unwrap(), 0);
            assert_eq!(sign_in(2).unwrap(), 0);
            assert_eq!(stored(), Some(2));
        }
    }

    #[test]
    fn naming_the_default_config_is_not_another_one() {
        let path = crate::config::store(None).path().unwrap();
        assert!(!other_config(None).unwrap());
        assert!(!other_config(Some(&path)).unwrap());
        let dir = tempfile::tempdir().unwrap();
        assert!(other_config(Some(&dir.path().join("config.json"))).unwrap());
    }

    /// Each job that blocks a removal gets a way out that works for it.
    #[test]
    fn a_refused_removal_says_what_to_do_about_each_job() {
        use crate::publishing::{update, JobState};
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        let id = f.queue(Some("home"));
        let remedy = |state: JobState| {
            update(&f.state_dir(), |q| {
                q.job_mut(id).unwrap().state = state;
                Ok(())
            })
            .unwrap();
            let e = f
                .run(ProfilesCommand::Remove {
                    name: "home".into(),
                    force: true,
                })
                .unwrap_err();
            assert_eq!(e.exit_code(), 2);
            e.remedy().unwrap().to_string()
        };
        for state in [JobState::Queued, JobState::Posted, JobState::Sending] {
            let r = remedy(state);
            assert!(r.contains("--profile home publish-queue run"), "{r}");
            assert!(!r.contains("retry"), "{r}");
        }
        let failed = remedy(JobState::Failed);
        assert!(failed.contains("publish-queue retry <id>"), "{failed}");
        assert!(!failed.contains("--gallery-id"), "{failed}");
        let unknown = remedy(JobState::Unknown);
        assert!(unknown.contains("community posts"), "{unknown}");
        assert!(unknown.contains("retry <id> --gallery-id"), "{unknown}");
    }

    /// A rename cut off after the vault entries moved (before the config
    /// was written) completes when run again; so does a remove cut off
    /// after the sign-in was deleted.
    #[test]
    fn rename_and_remove_cut_off_partway_complete_when_run_again() {
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        f.vault
            .put("home/session", &session("someone@example.com"))
            .unwrap();
        f.host()
            .rename_data(&name("home"), &name("family"))
            .unwrap();
        assert!(f.profiles().contains(&name("home")));
        f.run(ProfilesCommand::Rename {
            from: "home".into(),
            to: "family".into(),
        })
        .unwrap();
        assert!(f.profiles().contains(&name("family")));
        assert!(f.vault.get("family/session").unwrap().is_some());
        assert!(f.vault.get("home/session").unwrap().is_none());

        f.host().remove_data(&name("family"), None).unwrap();
        f.run(ProfilesCommand::Remove {
            name: "family".into(),
            force: true,
        })
        .unwrap();
        assert!(f.profiles().is_empty());

        // The adopted item already gone: the remove still completes.
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        f.keys.delete(SESSION_ACCOUNT).unwrap();
        f.run(ProfilesCommand::Remove {
            name: "work".into(),
            force: true,
        })
        .unwrap();
        assert!(f.profiles().is_empty());
    }

    /// A rename onto a name whose entries are still in the vault (another
    /// sign-in) moves nothing and leaves the config as it was.
    #[test]
    fn a_rename_onto_entries_already_there_moves_nothing() {
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        f.vault
            .put("home/session", &session("someone@example.com"))
            .unwrap();
        f.vault
            .put("family/session", &session("other@example.com"))
            .unwrap();
        assert!(f
            .run(ProfilesCommand::Rename {
                from: "home".into(),
                to: "family".into(),
            })
            .is_err());
        assert!(f.profiles().contains(&name("home")));
        assert_eq!(
            f.vault.get("home/session").unwrap().unwrap().expose(),
            session("someone@example.com").expose()
        );
    }

    /// A queued post belongs to the profile it was queued under, through a
    /// rename (the adopted profile's included); one from before profiles is
    /// the adopted profile's; and a profile with posts waiting is not removed.
    #[test]
    fn queued_posts_stay_with_their_profile() {
        let f = Fixture::new();
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        let old = f.queue(None);
        let work = f.queue(Some("work"));
        let home = f.queue(Some("home"));
        assert_eq!(f.owned("work"), [old, work]);
        assert_eq!(f.owned("home"), [home]);

        for (from, to) in [("work", "studio"), ("home", "family")] {
            f.run(ProfilesCommand::Rename {
                from: from.into(),
                to: to.into(),
            })
            .unwrap();
        }
        assert_eq!(f.owned("studio"), [old, work]);
        assert_eq!(f.owned("family"), [home]);

        let remove = || {
            f.run(ProfilesCommand::Remove {
                name: "studio".into(),
                force: true,
            })
        };
        assert_eq!(remove().unwrap_err().exit_code(), 2);
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());
        for id in [old, work] {
            crate::publishing::remove(&f.state_dir(), id).unwrap();
        }
        remove().unwrap();
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_none());
        assert_eq!(f.owned("family"), [home]);
    }

    /// Signing out with `--forget` keeps the vault's key while an entry no
    /// configured profile names is left (a rename cut off before its commit),
    /// and deletes it with the last one.
    #[test]
    fn the_vaults_key_goes_with_its_last_entry_whoever_it_is() {
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        let sealed = session("someone@example.com");
        f.vault.put("home/session", &sealed).unwrap();
        f.vault.put("stranded/session", &sealed).unwrap();
        let Slot::Vault(entry) = Account::of(name("home"), &f.profiles()).slot else {
            panic!("home is in the vault");
        };
        assert!(f.vault.delete(&entry).unwrap());
        assert!(!f.vault.clear_if_empty().unwrap());
        let kept = f.vault.get("stranded/session").unwrap().unwrap();
        assert_eq!(kept.expose(), sealed.expose());
        assert!(f.vault.delete("stranded/session").unwrap());
        assert!(f.vault.clear_if_empty().unwrap());
    }

    fn flag(name: &str) -> ProfileArg {
        ProfileArg {
            profile: Some(name.into()),
        }
    }

    /// A command running as a profile (a post in progress) keeps it from
    /// being renamed or removed, adopted or not, with nothing changed;
    /// another profile is free to change.
    #[test]
    fn a_profile_in_use_is_not_renamed_or_removed() {
        let f = Fixture::new();
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        for n in ["home", "spare"] {
            f.run(ProfilesCommand::Add { name: n.into() }).unwrap();
        }
        f.vault
            .put("home/session", &session("someone@example.com"))
            .unwrap();
        let jobs = [f.queue(Some("work")), f.queue(Some("home"))];
        let rename = |from: &str, to: &str| {
            f.run(ProfilesCommand::Rename {
                from: from.into(),
                to: to.into(),
            })
        };
        let remove = |n: &str| {
            f.run(ProfilesCommand::Remove {
                name: n.into(),
                force: true,
            })
        };
        for (n, job) in ["work", "home"].into_iter().zip(jobs) {
            let (acct, post) = Account::hold(&flag(n), &f.store).unwrap();
            assert_eq!(acct.name, name(n));
            // Two commands may run as one profile.
            let second = Account::hold(&flag(n), &f.store).unwrap();
            for e in [rename(n, "studio"), remove(n)] {
                let e = e.unwrap_err();
                assert_eq!(e.exit_code(), 2);
                assert!(e.message().contains("is running as profile"), "{e:?}");
            }
            assert!(f.profiles().contains(&name(n)));
            assert_eq!(f.owned(n), [job]);
            assert!(acct.slot == Account::of(name(n), &f.profiles()).slot);
            rename("spare", "other").unwrap();
            rename("other", "spare").unwrap();
            drop((post, second));
        }
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());
        assert!(f.vault.get("home/session").unwrap().is_some());
        // Once they end, the change goes through and the post moves along.
        rename("home", "studio").unwrap();
        assert_eq!(f.owned("studio"), [jobs[1]]);
    }

    /// A command that starts during a rename waits for it, then finds the
    /// profile gone: nothing is sent or queued under the old name.
    #[test]
    fn a_command_that_starts_during_a_rename_stops_after_it() {
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        let host = f.host();
        host.rename_data(&name("home"), &name("family")).unwrap();
        let path = f.store.path().unwrap();
        std::thread::scope(|s| {
            let post = s.spawn(move || {
                Account::hold(&flag("home"), &crate::config::store(Some(&path))).map(|_| ())
            });
            std::thread::sleep(Duration::from_millis(200));
            assert!(!post.is_finished(), "it did not wait for the rename");
            host.update(&mut |p| {
                *p = Profiles::new();
                p.add(name("family"));
                Ok(())
            })
            .unwrap();
            drop(host);
            let e = post.join().unwrap().unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert!(e.message().contains("home"), "{e:?}");
        });
    }

    /// A panel setting saved later keeps the profiles on disk.
    #[test]
    fn panel_saves_keep_profiles_added_since_they_loaded() {
        let f = Fixture::new();
        let path = f.store.path().unwrap();
        std::fs::write(&path, r#"{"device": "192.0.2.10"}"#).unwrap();
        // A command loads its copy before the panel or network is asked.
        let mut app = crate::app::App::load(Some(&path), None, false).unwrap();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        f.run(ProfilesCommand::Add {
            name: "work".into(),
        })
        .unwrap();

        app.update(|cfg| {
            cfg.device = Some("192.0.2.11".into());
            Ok(())
        })
        .unwrap();
        assert!(f.store.lock_path().unwrap().starts_with(f._dir.path()));
        let cfg: Config = f.store.load().unwrap();
        assert_eq!(cfg.device.as_deref(), Some("192.0.2.11"));
        let names: Vec<String> = cfg.profiles.names().map(|n| n.to_string()).collect();
        assert_eq!(names, ["home", "work"]);
    }

    /// Profiles and panel settings written at once all land.
    #[test]
    fn concurrent_config_writers_keep_each_others_changes() {
        let f = Fixture::new();
        let path = f.store.path().unwrap();
        std::thread::scope(|s| {
            for i in 0..4 {
                let path = &path;
                s.spawn(move || {
                    let mut app = crate::app::App::load(Some(path), None, false).unwrap();
                    app.update(|cfg| {
                        cfg.put_feed(crate::config::Feed {
                            name: format!("feed{i}"),
                            source: crate::config::FeedSource::Command {
                                command: "true".into(),
                            },
                            interval: None,
                            template: None,
                            scene: None,
                            enabled: true,
                        });
                        Ok(())
                    })
                    .unwrap();
                });
                s.spawn(move || {
                    update_in(
                        &crate::config::store(Some(path)),
                        |cfg: &mut Config| &mut cfg.profiles,
                        &mut |p| {
                            p.add(name(&format!("p{i}")));
                            Ok(())
                        },
                    )
                    .unwrap();
                });
            }
        });
        let cfg: Config = f.store.load().unwrap();
        assert_eq!(cfg.feeds.len(), 4);
        assert_eq!(cfg.profiles.names().count(), 4);
    }

    #[test]
    fn select_needs_the_flag_and_a_configured_name() {
        let f = Fixture::new();
        let none = ProfileArg { profile: None };
        assert_eq!(Account::select(&none, &f.store).unwrap_err().exit_code(), 2);
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        // A lone profile is never picked.
        assert_eq!(Account::select(&none, &f.store).unwrap_err().exit_code(), 2);
        let other = ProfileArg {
            profile: Some("work".into()),
        };
        assert_eq!(
            Account::select(&other, &f.store).unwrap_err().exit_code(),
            2
        );
        let home = ProfileArg {
            profile: Some("home".into()),
        };
        assert_eq!(Account::select(&home, &f.store).unwrap().name, name("home"));
    }
}
