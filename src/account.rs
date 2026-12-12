//! Profiles: one Divoom account each (cli-common DESIGN.md §2.5).
//!
//! Every command that acts on a Divoom account names it with the global
//! `--profile <NAME>`; there is no default, and without it such a command
//! exits 2 listing the profiles. Commands that only talk to the panel on
//! this network, render offline or run the local daemon touch no account
//! and need none.
//!
//! What is kept for a profile is keyed by its storage name, which a rename
//! never changes (cli-common's `Profiles::stored`), and never by its name.
//! Its Divoom session is the vault entry `<storage name>/session`, except
//! for the profile that adopted the sign-in kept before profiles
//! (`pixoo profiles adopt <NAME>`): that one keeps reading the keychain item
//! `divoom-session` where it always was, so its Always Allow grant carries
//! over. The GIPHY key and the `mcp --http` token are not an account's:
//! they stay single keychain items for the machine.

use std::cell::RefCell;
use std::collections::BTreeMap;
use std::fs::{File, TryLockError};
use std::path::{Path, PathBuf};
use std::sync::{Arc, RwLock};
use std::time::{Duration, Instant};

use pk_cli_auth::profile::{remove_vault_leftover, store_signin, vault_leftovers, Slot};
use pk_cli_auth::refresh_lock::RefreshLock;
use pk_cli_auth::vault::{KeyStore, ProfileRemoval, QuietLoad, Vault, KEY_UNUSABLE};
use pk_cli_config::profile::command::{update_in, Change, DropEntry, ProfileHost};
use pk_cli_config::profile::leftovers::{Leftover, Leftovers, LeftoversArgs};
use pk_cli_config::profile::{
    DefaultHelp, ProfileArg, ProfileName, Profiles, StorageName, StoredProfile,
};
use pk_cli_config::ConfigStore;
use pk_cli_core::{CliError, Reason};
use pk_cli_secrets::{QuietRead, Secret};

use crate::config::{Config, BIN};
use crate::gallery::{Session, SESSION_ACCOUNT};

/// The vault entry, under `<storage name>/`, a profile's Divoom session is kept in.
pub const SESSION_ENTRY: &str = "session";

/// Where sign-ins are kept: the keychain, for the adopted one, and the vault.
pub struct Stores {
    pub keychain: Arc<dyn KeyStore>,
    pub vault: Vault,
    /// Held while a sign-in is stored or a profile removed.
    pub lock: RefreshLock,
}

impl Stores {
    /// The machine's own.
    pub fn real() -> Result<Self, CliError> {
        Ok(Self {
            keychain: Arc::new(crate::secrets::store()),
            vault: vault()?,
            lock: RefreshLock::for_binary(BIN)?,
        })
    }
}

/// The profile a command runs as, and where its Divoom session is kept.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Account {
    pub name: ProfileName,
    /// What its records are keyed by, as the config had it.
    pub stored: StoredProfile,
    pub slot: Slot,
}

impl Account {
    /// The profile `--profile` names, checked against the configured ones.
    /// Reads the config only: no keychain, no network.
    pub fn select(flag: &ProfileArg, store: &ConfigStore) -> Result<Self, CliError> {
        let cfg: Config = store.load()?;
        Self::of(flag.require(&cfg.profiles, BIN)?, &cfg.profiles)
    }

    /// [`select`](Self::select), with the profile held as it is for as long
    /// as the returned file is open: `profiles remove` refuses it meanwhile,
    /// so a post, its queue entry or a sign-in is never left with no profile.
    /// A rename may land: it moves nothing that is kept.
    pub fn hold(flag: &ProfileArg, store: &ConfigStore) -> Result<(Self, File), CliError> {
        let first = Self::select(flag, store)?;
        let name = &first.name;
        let path = in_use_path(&crate::config::state_dir(store)?, first.stored.storage());
        let file = open_lock(&path)?;
        let end = Instant::now() + HOLD_WAIT;
        loop {
            match file.try_lock_shared() {
                // Read again: a rename or remove may have ended just before.
                Ok(()) => {
                    let now = Self::select(flag, store)?;
                    if now.stored.storage() != first.stored.storage() {
                        return Err(CliError::Other(format!(
                            "`{name}` is another profile now: another `{BIN}` removed or renamed the \
                             one this started as; nothing was done"
                        )));
                    }
                    return Ok((now, file));
                }
                Err(TryLockError::WouldBlock) if Instant::now() < end => {
                    std::thread::sleep(Duration::from_millis(50));
                }
                Err(TryLockError::WouldBlock) => {
                    return Err(CliError::Upstream(format!(
                        "profile `{name}` is being removed by another `{BIN} profiles`"
                    )))
                }
                Err(TryLockError::Error(e)) => return Err(lock_error("locking", &path, e)),
            }
        }
    }

    pub fn of(name: ProfileName, profiles: &Profiles) -> Result<Self, CliError> {
        let stored = profiles.stored(&name)?;
        Ok(Self {
            slot: Slot::for_profile(&stored, SESSION_ENTRY),
            name,
            stored,
        })
    }

    /// What to call the profile in output made after a step that takes time:
    /// the name it has now, or with it removed the one it had.
    pub fn called(&self) -> ProfileName {
        let active = ACTIVE.read().unwrap_or_else(|e| e.into_inner());
        active
            .as_ref()
            .filter(|(_, s)| *s == self.stored)
            .and_then(|(path, s)| called_now(path, s))
            .unwrap_or_else(|| self.name.clone())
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
            Some(p) => p == self.stored.storage().as_str(),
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
            Slot::Vault(entry) => stores.vault.get(entry.own()?)?,
        };
        match raw {
            Some(raw) => self.parse(&raw),
            None => Ok(None),
        }
    }

    /// The session, or `None` also when it is lost: the vault's key is, or
    /// what is stored does not decrypt or parse. A key or item that was not
    /// given, with the dialog denied or not answered, is an error: the next
    /// try may get it. An unanswered dialog has the reason of a damaged entry,
    /// so the key is read by itself first.
    fn session_unless_lost(&self, stores: &Stores) -> Result<Option<Session>, CliError> {
        let raw = match &self.slot {
            Slot::Keychain(account) => stores.keychain.get(account)?,
            Slot::Vault(entry) => {
                let entry = entry.own()?;
                match stores.vault.names() {
                    Ok(_) => stores.vault.get(entry).unwrap_or_default(),
                    Err(e) if e.reason() == Some(KEY_UNUSABLE) => None,
                    Err(e) => return Err(e),
                }
            }
        };
        Ok(raw.and_then(|raw| self.parse(&raw).unwrap_or_default()))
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
                let entry = entry.own().ok()?;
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
            let name = self.called();
            CliError::Auth(format!(
                "the stored Divoom session of profile `{name}` cannot be read; run `{BIN} \
                 --profile {name} auth login` again"
            ))
        })
    }

    /// The session, or the error that says how to sign in.
    pub fn need_session(&self) -> Result<Session, CliError> {
        self.session()?.ok_or_else(|| {
            let name = self.called();
            CliError::Auth(format!(
                "profile `{name}` is not signed in to Divoom; run `{BIN} --profile {name} auth \
                 login --account <account>`"
            ))
        })
    }

    fn save_session(&self, stores: &Stores, session: &Session) -> Result<(), CliError> {
        let raw = Secret::new(serde_json::to_string(session).expect("session serializes"));
        match &self.slot {
            Slot::Keychain(account) => stores.keychain.set(account, &raw),
            Slot::Vault(entry) => stores.vault.put(entry.own()?, &raw),
        }
    }

    /// Keeps `session`, which Divoom just gave, as this profile's sign-in,
    /// unless that would hand another account what is the earlier one's: the
    /// profile's waiting posts in the queue beside `config`, or, under another
    /// config than the default one (`default`, [`other_config`]), the sign-in
    /// the default one uses too. Refused, or with the profile removed
    /// meanwhile, it leaves the stored sign-in as it was. Answers how many
    /// waiting posts named no account and are now this one's.
    pub fn sign_in(
        &self,
        stores: &Stores,
        config: &ConfigStore,
        default: Option<&ConfigStore>,
        session: &Session,
    ) -> Result<usize, CliError> {
        use crate::publishing;
        let state_dir = &crate::config::state_dir(config)?;
        let shared = self.shared_with(default)?;
        let mine = |j: &publishing::Job| self.owns_job(j);
        // Which account the profile was signed in to is read only when
        // something depends on it.
        let unnamed = |j: &publishing::Job| j.waits() && j.user_id.is_none() && mine(j);
        let before = if shared.is_some() {
            // Not known to be replaceable without it.
            self.session_in(stores)?
        } else if publishing::read(state_dir)?.jobs.iter().any(unnamed) {
            self.session_unless_lost(stores)?
        } else {
            None
        }
        .map(|s| s.user_id);
        refuse_replacing_shared(shared.is_some(), self, before, session.user_id)?;
        publishing::allow_sign_in(state_dir, before, session.user_id, mine)?;
        store_signin(
            &stores.lock,
            || Ok(config.load::<Config>()?.profiles),
            &self.stored,
            |_| self.save_session(stores, session),
        )?;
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
            profile: self.stored.storage().to_string(),
            user_id: self.session_quiet_in(stores).map(|s| s.user_id),
        };
        crate::publishing::add(state_dir, owner, new, now)
    }

    /// Whether the drawing `md5` waits in the queue already for a profile that
    /// `profiles` has no more: the config was lost or made anew, and that post
    /// goes up too once it is put back. Queued for the account this profile is
    /// signed in to, it is an error; `Some` is a warning, when it is for
    /// another account or either one is not known without a dialog.
    pub fn waits_unowned(
        &self,
        stores: &Stores,
        state_dir: &Path,
        profiles: &Profiles,
        md5: &str,
    ) -> Result<Option<Waiting>, CliError> {
        let queue = crate::publishing::read(state_dir)?;
        let unowned = |j: &crate::publishing::Job| {
            let removed = |p: &str| shown(profiles, p).removed;
            j.waits() && j.md5 == md5 && j.profile.as_deref().is_some_and(removed)
        };
        let Some(ids) = queue.ids(unowned) else {
            return Ok(None);
        };
        let what = |ids: &str| {
            format!(
                "the same drawing waits in the queue already (job {ids}), under a storage name \
                 no profile of this config has"
            )
        };
        let put_back = format!(
            "`{BIN} publish-queue list` shows it, and \"A lost config\" in the README puts it \
             back under its profile"
        );
        let me = self.session_quiet_in(stores).map(|s| s.user_id);
        let same = queue.ids(|j| unowned(j) && me.is_some() && j.user_id == me);
        match same {
            Some(ids) => Err(CliError::Usage(format!("{}, for this account", what(&ids)))
                .because(ALREADY_QUEUED)
                .with_remedy(format!("{put_back}; pass --again to queue it once more"))),
            None => Ok(Some(Waiting {
                jobs: queue
                    .jobs
                    .iter()
                    .filter(|j| unowned(j))
                    .map(|j| j.id)
                    .collect(),
                warning: format!("{}: {put_back}", what(&ids)),
            })),
        }
    }

    /// Sign the profile out. `true` when it was signed in.
    pub fn delete_session(&self) -> Result<bool, CliError> {
        RefreshLock::forget_for_binary(BIN, || match &self.slot {
            Slot::Keychain(account) => crate::secrets::store().delete(account),
            // Another profile's adopted sign-in is not this one's to delete.
            Slot::Vault(entry) if entry.spared() => Ok(false),
            Slot::Vault(entry) => vault()?.delete(entry),
        })
    }

    /// Who else uses this profile's sign-in: the default config's profile,
    /// when this command runs under another config (`default` is then the
    /// default one, [`other_config`]) and both keep the sign-in under one
    /// storage name, as a profile from before storage names or a copied
    /// config does. The sign-in from before profiles is one item for the
    /// computer, so the adopted profile's always is shared.
    fn shared_with(&self, default: Option<&ConfigStore>) -> Result<Option<Shared>, CliError> {
        let Some(default) = default else {
            return Ok(None);
        };
        let profiles = default.load::<Config>()?.profiles;
        if self.adopted() {
            return Ok(Some(Shared(profiles.legacy_owner().cloned())));
        }
        let holder = profiles.holder(&self.stored).ok();
        Ok(holder.map(|name| Shared(Some(name))))
    }
}

/// [`Account::waits_unowned`]: the jobs that hold the drawing, and what to
/// say about them.
#[derive(Debug, PartialEq)]
pub struct Waiting {
    pub jobs: Vec<u32>,
    pub warning: String,
}

/// `error.reason` of a `publish-queue run` while posts queued before
/// profiles wait for the sign-in no profile has adopted.
pub const QUEUED_BEFORE_PROFILES: Reason = Reason::Provider("queued_before_profiles");

/// `error.reason` of a `publish --queue` whose drawing waits in the queue
/// already. It is not out yet: that is `gallery::ALREADY_POSTED`.
pub const ALREADY_QUEUED: Reason = Reason::Provider("already_queued");

/// [`Account::shared_with`]: the profile the default config has for it, if
/// one names it there.
struct Shared(Option<ProfileName>);

/// How long an account command waits for a `profiles remove` of its profile
/// to finish.
const HOLD_WAIT: Duration = Duration::from_secs(10);

/// The file commands running as the profile stored as `storage` hold locked
/// (shared), and `profiles remove` of it locks alone.
fn in_use_path(state_dir: &Path, storage: &StorageName) -> PathBuf {
    state_dir
        .join("profiles-in-use")
        .join(format!("{storage}.lock"))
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
    .because(QUEUED_BEFORE_PROFILES)
    .with_remedy(format!(
        "name that sign-in with `{BIN} profiles adopt <NAME>` and run the queue as that profile, \
         or drop each job with `{BIN} publish-queue remove <id>` (`{BIN} publish-queue list` \
         shows them)"
    )))
}

/// The config used without `--config`, when that flag names another one
/// (naming the same one is not another).
pub fn other_config(flag: Option<&PathBuf>) -> Result<Option<ConfigStore>, CliError> {
    let Some(given) = flag else {
        return Ok(None);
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
    let default = crate::config::store(None);
    Ok((full(given) != full(&default.path()?)).then_some(default))
}

/// Refuses to remove a sign-in under another config when the default one
/// (`default`, [`other_config`]) uses it too. With none kept there is nothing
/// to lose. Asks the keychain without a dialog.
pub fn refuse_shared_sign_in(
    default: Option<&ConfigStore>,
    doing: &str,
    acct: &Account,
    keychain: &dyn KeyStore,
    vault: &Vault,
) -> Result<(), CliError> {
    let Some(Shared(with)) = acct.shared_with(default)? else {
        return Ok(());
    };
    let kept = match &acct.slot {
        Slot::Vault(entry) => vault.contains(entry)?,
        Slot::Keychain(item) => !matches!(
            keychain.get_quiet(item)?,
            QuietRead::Absent | QuietRead::AbsentLocked
        ),
    };
    if !kept {
        return Ok(());
    }
    let name = acct.called();
    Err(CliError::Usage(format!(
        "`{doing}` is refused with `--config`: the sign-in of profile `{name}` is kept once for \
         every config on this computer, and the default config may use it; nothing was changed"
    ))
    .with_remedy(match with {
        Some(there) => format!("run it without `--config`, where it is profile `{there}`"),
        None => format!(
            "run it without `--config`, after `{BIN} profiles adopt <NAME>` there, which names \
             the sign-in from before profiles"
        ),
    }))
}

/// Refuses a sign-in that would replace one the default config uses too
/// (`shared`) with a different account, which its profile would then act as.
fn refuse_replacing_shared(
    shared: bool,
    acct: &Account,
    before: Option<i64>,
    account: i64,
) -> Result<(), CliError> {
    if !shared || before.is_none_or(|b| b == account) {
        return Ok(());
    }
    Err(CliError::Usage(format!(
        "profile `{}` is signed in to another Divoom account, and that sign-in is kept once for \
         every config on this computer; nothing was changed",
        acct.called()
    ))
    .with_remedy(
        "add another profile for this account, or sign in without `--config` to change it \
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

/// What `files` counts for `storage` in `profiles leftovers`.
fn waiting_note(storage: &str, ids: &[u32]) -> String {
    let jobs: Vec<String> = ids.iter().map(u32::to_string).collect();
    format!(
        "note: for `{storage}`, `files` counts {} post(s) waiting in the publish queue (job {}); \
         `profiles leftovers --remove {storage}` drops them, and they are then never posted",
        ids.len(),
        jobs.join(", ")
    )
}

/// The CLI's vault: its key in the keychain service `piekstra.pixoo` (or
/// `PIXOO_KEYCHAIN_SERVICE`), its entries in `~/.config/pixoo/vault/`.
pub fn vault() -> Result<Vault, CliError> {
    Vault::for_binary(BIN)
}

/// The profile this process runs as, and the config it is in.
static ACTIVE: RwLock<Option<(PathBuf, StoredProfile)>> = RwLock::new(None);

/// Remember the profile this process runs as, for [`PF`].
pub fn set_active(acct: &Account, store: &ConfigStore) {
    if let Ok(path) = store.path() {
        let active = Some((path, acct.stored.clone()));
        *ACTIVE.write().unwrap_or_else(|e| e.into_inner()) = active;
    }
}

/// What `stored`, read from the config at `path`, is called now; `None` with
/// it removed. With a config that does not read, the name it had.
fn called_now(path: &Path, stored: &StoredProfile) -> Option<ProfileName> {
    let store = crate::config::store(Some(&path.to_path_buf()));
    match store.load::<Config>() {
        Ok(cfg) => cfg.profiles.holder(stored).ok(),
        Err(_) => Some(stored.name().clone()),
    }
}

/// The profile flag a printed command carries: `--profile work` for the
/// profile this process runs as, `--profile <NAME>` when it runs as none.
/// It is the name the profile has when the message is made: a rename may have
/// landed since the command started, and another account may have the earlier
/// name. Write `{PF}` in every message that names an account command.
pub struct ProfileFlag;
pub const PF: ProfileFlag = ProfileFlag;

impl std::fmt::Display for ProfileFlag {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let active = ACTIVE.read().unwrap_or_else(|e| e.into_inner());
        match active.as_ref().and_then(|(p, s)| called_now(p, s)) {
            Some(name) => write!(f, "--profile {name}"),
            None => f.write_str("--profile <NAME>"),
        }
    }
}

/// The profile a queued post names by its storage name, as it is shown.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Shown {
    /// The name the profile has now. One no profile of this config is stored
    /// as keeps its storage name, the name `profiles leftovers` takes.
    pub name: String,
    /// No profile of this config is stored as it. Say so wherever `name` is
    /// shown: another profile can be called that.
    pub removed: bool,
}

/// For text alone; JSON has the two apart.
impl std::fmt::Display for Shown {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.name)?;
        match self.removed {
            true => f.write_str(" (removed)"),
            false => Ok(()),
        }
    }
}

pub fn shown(profiles: &Profiles, storage: &str) -> Shown {
    let stored_as = |n: &&ProfileName| {
        profiles
            .stored(n)
            .is_ok_and(|s| s.storage().as_str() == storage)
    };
    let name = profiles.names().find(stored_as);
    Shown {
        name: name.map_or(storage, |n| n.as_str()).to_string(),
        removed: name.is_none(),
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
    pub lock: RefreshLock,
    pub quiet: bool,
    /// The default config, when `--config` names another ([`other_config`]).
    pub default_config: Option<ConfigStore>,
    /// The profile being removed, locked until this is dropped, which is
    /// after the change is in the config.
    pub held: RefCell<Option<File>>,
}

impl Host<'_> {
    /// Keep every account command off the profile stored as `storage` until
    /// this is dropped; refused, with nothing changed, while one is running
    /// as it. `name`: what to call it.
    fn hold_alone(&self, storage: &StorageName, name: &str) -> Result<(), CliError> {
        let path = in_use_path(&self.state_dir, storage);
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

    /// Under another config, refuse to remove what is kept for a profile of
    /// the default one.
    fn refuse_default_configs(&self, storage: &StorageName) -> Result<(), CliError> {
        let Some(default) = &self.default_config else {
            return Ok(());
        };
        let profiles = default.load::<Config>()?.profiles;
        for name in profiles.names() {
            if profiles.stored(name)?.storage() == storage {
                return Err(CliError::Usage(format!(
                    "`{storage}` is where profile `{name}` of the default config is stored, not \
                     a leftover; nothing was removed"
                ))
                .with_remedy(format!(
                    "`{BIN} profiles remove {name}` without `--config` removes that profile"
                )));
            }
        }
        Ok(())
    }

    fn note(&self, done: &ProfileRemoval) {
        if done.unreadable > 0 && !self.quiet {
            eprintln!(
                "note: {} file(s) in {} do not decrypt and were left as they are; they may \
                 hold this profile's sign-in",
                done.unreadable,
                self.vault.dir().display()
            );
        }
    }
}

impl ProfileHost for Host<'_> {
    type Help = DefaultHelp;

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

    fn remove_data(&self, gone: &StoredProfile, drop_entry: DropEntry<'_>) -> Result<(), CliError> {
        let name = gone.name();
        self.hold_alone(gone.storage(), name.as_str())?;
        // Before anything goes: a post left in the queue would have no
        // profile to go up as.
        let acct = Account {
            name: name.clone(),
            slot: Slot::for_profile(gone, SESSION_ENTRY),
            stored: gone.clone(),
        };
        refuse_shared_sign_in(
            self.default_config.as_ref(),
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
        // By name, as pixoo keeps one entry for a profile: listing the
        // entries would need the vault's key, and a lost one must not keep a
        // profile from being removed, or leave it signed out and listed.
        let delete = || {
            if let Some(account) = gone.legacy_credential() {
                self.keychain.delete(account)?;
            }
            self.vault.remove_entries(gone.storage(), &[SESSION_ENTRY])
        };
        self.lock.forget_then(delete, drop_entry)?;
        Ok(())
    }

    /// The sign-ins in the vault, and the posts still waiting in the queue
    /// beside this config, one `file` each. A removal is asked about after
    /// this, so what is only known here is refused or said first.
    fn leftovers(&self, args: &LeftoversArgs, found: &mut Leftovers) -> Result<(), CliError> {
        if let Some(Ok(storage)) = args.remove.as_deref().map(StorageName::parse) {
            self.refuse_default_configs(&storage)?;
        }
        let queue = crate::publishing::read(&self.state_dir)?;
        let profiles = self.load()?;
        let mut waiting: BTreeMap<&str, Vec<u32>> = BTreeMap::new();
        for job in queue.jobs.iter().filter(|j| j.waits()) {
            let Some(profile) = job.profile.as_deref() else {
                continue;
            };
            if let Ok(storage) = StorageName::parse(profile) {
                found.file(storage);
                waiting.entry(profile).or_default().push(job.id);
            }
        }
        if !self.quiet {
            let asked = |s: &str| args.remove.as_deref().is_none_or(|r| r == s);
            for (storage, ids) in waiting {
                if asked(storage) && shown(&profiles, storage).removed {
                    eprintln!("{}", waiting_note(storage, &ids));
                }
            }
        }
        vault_leftovers(self.vault, args, &[], found)
    }

    fn remove_leftover(&self, left: &Leftover) -> Result<(), CliError> {
        let storage = &left.storage_name;
        self.hold_alone(storage, storage.as_str())?;
        // A person can take a while to answer.
        self.refuse_default_configs(storage)?;
        // Read first: a queue this version refuses leaves all as it was.
        let queue = crate::publishing::read(&self.state_dir)?;
        self.note(
            &self
                .lock
                .forget(|| remove_vault_leftover(self.vault, left))?,
        );
        let theirs = |j: &crate::publishing::Job| {
            j.waits() && j.profile.as_deref() == Some(storage.as_str())
        };
        for job in queue.jobs.iter().filter(|j| theirs(j)) {
            crate::publishing::remove(&self.state_dir, job.id)?;
        }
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
        vault_keys: Arc<MemoryKeys>,
        vault: Vault,
    }

    impl Fixture {
        fn new() -> Self {
            let dir = tempfile::tempdir().unwrap();
            let store = crate::config::store(Some(&dir.path().join("config.json")));
            let vault_keys = Arc::new(MemoryKeys::new());
            let vault = Vault::new(vault_keys.clone(), dir.path().join("vault"));
            Self {
                store,
                keys: Arc::new(MemoryKeys::new()),
                vault_keys,
                vault,
                _dir: dir,
            }
        }

        /// One whose config has `profiles`, written as `json`.
        fn with(json: &str) -> Self {
            let f = Self::new();
            std::fs::write(f.store.path().unwrap(), json).unwrap();
            f
        }

        fn lock(&self) -> RefreshLock {
            RefreshLock::at(self._dir.path().join("refresh.lock"))
        }

        fn add(&self, name: &str) {
            self.run(ProfilesCommand::Add { name: name.into() })
                .unwrap();
        }

        fn rename(&self, from: &str, to: &str) -> Result<(), CliError> {
            self.run(ProfilesCommand::Rename {
                from: from.into(),
                to: to.into(),
            })
        }

        fn remove(&self, name: &str) -> Result<(), CliError> {
            self.run(ProfilesCommand::Remove {
                name: name.into(),
                force: true,
            })
        }

        fn stores(&self) -> Stores {
            Stores {
                keychain: self.keys.clone(),
                vault: Vault::new(self.vault_keys.clone(), self.vault.dir()),
                lock: self.lock(),
            }
        }

        fn account(&self, profile: &str) -> Account {
            Account::of(name(profile), &self.profiles()).unwrap()
        }

        fn storage(&self, profile: &str) -> String {
            self.account(profile).stored.storage().to_string()
        }

        /// The vault entry of the profile's session.
        fn entry(&self, profile: &str) -> String {
            format!("{}/session", self.storage(profile))
        }

        fn state_dir(&self) -> PathBuf {
            self._dir.path().join("state")
        }

        /// Queued under the profile, by storage name; `None` as one from
        /// before profiles.
        fn queue(&self, profile: Option<&str>) -> u32 {
            use crate::publishing::{add, update, Owner};
            std::fs::create_dir_all(self.state_dir()).unwrap();
            let owner = Owner {
                profile: profile.map(|p| self.storage(p)).unwrap_or_default(),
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
            let acct = self.account(profile);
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
                lock: self.lock(),
                quiet: true,
                default_config: None,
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
            r#"{{"email":"{email}","user_id":100000001,"token":1}}"#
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
            f.account("work").slot,
            Slot::Keychain(SESSION_ACCOUNT.into())
        );
        // The item is where it was.
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());

        // A profile added since keeps its session in the vault.
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        assert_eq!(f.account("home").slot, Slot::Vault(f.entry("home").into()));
    }

    #[test]
    fn a_rename_moves_nothing_and_a_removal_deletes_the_entries() {
        let f = Fixture::new();
        f.run(ProfilesCommand::List).unwrap();
        f.add("home");
        let again = f.run(ProfilesCommand::Add {
            name: "home".into(),
        });
        assert_eq!(again.unwrap_err().exit_code(), 2);
        let entry = f.entry("home");
        f.vault
            .put(&entry, &session("someone@example.com"))
            .unwrap();

        f.rename("home", "family").unwrap();
        let names: Vec<String> = f.profiles().names().map(|n| n.to_string()).collect();
        assert_eq!(names, ["family"]);
        assert_eq!(f.entry("family"), entry);
        assert_eq!(f.vault.names().unwrap(), std::slice::from_ref(&entry));

        // A new profile of the earlier name has nothing of the renamed one's.
        f.add("home");
        assert_ne!(f.entry("home"), entry);

        f.remove("family").unwrap();
        assert!(f.vault.names().unwrap().is_empty());
        f.remove("home").unwrap();
        assert!(f.profiles().is_empty());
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

    /// Under another config, a sign-in the default config uses too is not
    /// removed or replaced; one it does not use can go.
    #[test]
    fn another_config_does_not_touch_a_shared_sign_in() {
        // As a copy of the default config is, or a profile of the same name
        // in both from before storage names.
        let both = r#"{"profiles": {
            "work": {"legacy_credential": "divoom-session"}, "home": {}, "spare": {}}}"#;
        let f = Fixture::with(both);
        let sealed = session("someone@example.com");
        f.keys.set(SESSION_ACCOUNT, &sealed).unwrap();
        f.add("own");
        f.vault.put("home/session", &sealed).unwrap();
        f.vault.put(&f.entry("own"), &sealed).unwrap();
        let path = f._dir.path().join("default/config.json");
        std::fs::create_dir_all(path.parent().unwrap()).unwrap();
        std::fs::write(&path, both.replace("home", "there")).unwrap();
        let default = || crate::config::store(Some(&path));
        let run = |cmd: ProfilesCommand| {
            let host = Host {
                default_config: Some(default()),
                ..f.host()
            };
            let common = CommonArgs {
                json: true,
                quiet: true,
                ..CommonArgs::default()
            };
            run(&cmd, &host, &common)
        };
        let remove = |n: &str| {
            run(ProfilesCommand::Remove {
                name: n.into(),
                force: true,
            })
        };
        let leftover = |n: &str| {
            run(ProfilesCommand::Leftovers(LeftoversArgs {
                remove: Some(n.into()),
                force: true,
                ..LeftoversArgs::default()
            }))
        };
        // The default config's `there` is stored as `there`, so `home` is
        // this config's alone until that one has it under any name.
        let config = std::fs::read_to_string(&path).unwrap();
        std::fs::write(
            &path,
            config.replace(r#""there": {}"#, r#""there": {"storage_name": "home"}"#),
        )
        .unwrap();
        let before = f.profiles();
        for (n, there) in [("home", "`there`"), ("work", "`work`")] {
            let e = remove(n).unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert!(e.message().contains("every config"), "{e:?}");
            assert!(e.remedy().unwrap().contains(there), "{e:?}");
        }
        assert_eq!(f.profiles(), before);
        assert!(f.vault.get("home/session").unwrap().is_some());
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());

        let home = f.account("home");
        assert!(refuse_replacing_shared(true, &home, Some(1), 2).is_err());
        refuse_replacing_shared(true, &home, Some(1), 1).unwrap();
        refuse_replacing_shared(true, &home, None, 2).unwrap();
        refuse_replacing_shared(false, &home, Some(1), 2).unwrap();

        // With none kept, or one the default config does not use, it goes.
        remove("spare").unwrap();
        remove("own").unwrap();
        assert_eq!(f.vault.names().unwrap(), ["home/session"]);

        // Out of this config, it is still not a leftover to remove from here.
        std::fs::write(f.store.path().unwrap(), "{}").unwrap();
        let e = leftover("home").unwrap_err();
        assert_eq!(e.exit_code(), 2);
        assert!(e.message().contains("`there`"), "{e:?}");
        // Refused by the look that comes before the question.
        let host = Host {
            default_config: Some(default()),
            ..f.host()
        };
        let args = LeftoversArgs {
            remove: Some("home".into()),
            ..LeftoversArgs::default()
        };
        let mut found = Leftovers::new(BIN, &f.profiles()).unwrap();
        assert_eq!(
            host.leftovers(&args, &mut found).unwrap_err().exit_code(),
            2
        );
        assert!(f.vault.get("home/session").unwrap().is_some());
    }

    /// Signing in as another account is refused, with the stored sign-in as
    /// it was, while posts wait for the earlier one, or under another
    /// config; posts that name no account are claimed and counted. The same
    /// for a profile in the vault and for the adopted one.
    #[test]
    fn a_sign_in_is_kept_only_when_it_takes_nothing_from_another_account() {
        for adopted in [false, true] {
            let f = Fixture::with(match adopted {
                true => r#"{"profiles": {"home": {"legacy_credential": "divoom-session"}}}"#,
                false => r#"{"profiles": {"home": {}}}"#,
            });
            let stores = f.stores();
            let home = f.account("home");
            // A copy of this config, so it has the same profile.
            let default = f._dir.path().join("default.json");
            std::fs::copy(f.store.path().unwrap(), &default).unwrap();
            let default = crate::config::store(Some(&default));
            let of = |user_id: i64| Session {
                email: format!("{user_id}@example.com"),
                user_id,
                token: user_id,
            };
            let stored = || home.session_in(&stores).unwrap().map(|s| s.user_id);
            let sign_in = |id: i64| home.sign_in(&stores, &f.store, None, &of(id));
            let elsewhere = |id: i64| home.sign_in(&stores, &f.store, Some(&default), &of(id));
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

    /// A keychain that answers every read with `0`.
    struct Refusing(CliError);

    impl KeyStore for Refusing {
        fn get(&self, _: &str) -> Result<Option<Secret>, CliError> {
            Err(self.0.clone())
        }
        fn set(&self, _: &str, _: &Secret) -> Result<(), CliError> {
            Err(self.0.clone())
        }
        fn delete(&self, _: &str) -> Result<bool, CliError> {
            Err(self.0.clone())
        }
    }

    /// With a post waiting that names no account, a sign-in has to know whose
    /// the stored one is. A keychain that did not say stops it: denied (exit
    /// 1), refused or not answered (exit 3), or not reached (exit 5). Only a
    /// session that is lost is taken as none.
    #[test]
    fn a_sign_in_goes_on_without_the_stored_one_only_when_that_is_lost() {
        let me = Session {
            email: "someone@example.com".into(),
            user_id: 1,
            token: 1,
        };
        for adopted in [false, true] {
            let refused = [
                CliError::Keychain("denied".into()),
                CliError::Auth("not answered".into()).because(Reason::CredentialUnreadable),
                CliError::Upstream("not reached".into()).because(Reason::KeychainUnreachable),
            ];
            for e in refused {
                let code = e.exit_code();
                let f = Fixture::with(match adopted {
                    true => r#"{"profiles": {"home": {"legacy_credential": "divoom-session"}}}"#,
                    false => r#"{"profiles": {"home": {}}}"#,
                });
                let home = f.account("home");
                home.save_session(&f.stores(), &me).unwrap();
                let id = f.queue(Some("home"));
                let asked = Arc::new(Refusing(e));
                let stores = Stores {
                    keychain: asked.clone(),
                    vault: Vault::new(asked, f.vault.dir()),
                    lock: f.lock(),
                };
                let failed = home.sign_in(&stores, &f.store, None, &me).unwrap_err();
                assert_eq!(failed.exit_code(), code, "{failed}");
                let q = crate::publishing::read(&f.state_dir()).unwrap();
                let job = q.jobs.iter().find(|j| j.id == id).unwrap();
                assert_eq!(job.user_id, None, "the post was claimed");
                let stored = home.session_in(&f.stores()).unwrap();
                assert_eq!(stored.map(|s| s.user_id), Some(1));
            }
        }
        // Damaged, and read: there is no account to keep it for.
        let f = Fixture::with(r#"{"profiles": {"home": {}}}"#);
        f.vault.put("home/session", &Secret::new("{nope")).unwrap();
        f.queue(Some("home"));
        let claimed = f
            .account("home")
            .sign_in(&f.stores(), &f.store, None, &me)
            .unwrap();
        assert_eq!(claimed, 1);
    }

    #[test]
    fn naming_the_default_config_is_not_another_one() {
        let path = crate::config::store(None).path().unwrap();
        assert!(other_config(None).unwrap().is_none());
        assert!(other_config(Some(&path)).unwrap().is_none());
        let dir = tempfile::tempdir().unwrap();
        assert!(other_config(Some(&dir.path().join("config.json")))
            .unwrap()
            .is_some());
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

    /// With the vault's key lost every profile can still be removed, the
    /// adopted one and one in the vault, and nothing is left half done.
    #[test]
    fn a_removal_needs_no_vault_key() {
        let f = Fixture::new();
        let sealed = session("someone@example.com");
        f.keys.set(SESSION_ACCOUNT, &sealed).unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        for n in ["home", "other"] {
            f.add(n);
            f.vault.put(&f.entry(n), &sealed).unwrap();
        }
        let (home, other) = (f.entry("home"), f.entry("other"));
        // The same files, and a keychain that holds no key for them.
        let lost = Vault::new(MemoryKeys::new(), f.vault.dir());
        assert!(lost.list().is_err());
        for n in ["work", "home"] {
            let host = Host {
                vault: &lost,
                ..f.host()
            };
            let cmd = ProfilesCommand::Remove {
                name: n.into(),
                force: true,
            };
            run(&cmd, &host, &CommonArgs::default()).unwrap();
        }
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_none());
        assert!(!f.vault.contains(&home).unwrap());
        assert!(f.vault.contains(&other).unwrap());
        let profiles = f.profiles();
        assert_eq!(profiles.names().collect::<Vec<_>>(), [&name("other")]);
    }

    /// The profile leaves the config before the lock is released, so a
    /// sign-in waiting for it finds the profile gone.
    #[test]
    fn a_removal_drops_the_profile_while_it_holds_the_lock() {
        let f = Fixture::new();
        f.add("home");
        let gone = f.account("home").stored;
        let held = std::cell::Cell::new(false);
        f.host()
            .remove_data(&gone, &|| {
                held.set(f.lock().try_hold(|| Ok(()))?.is_none());
                Ok(())
            })
            .unwrap();
        assert!(held.get());
    }

    /// A printed command names the profile as it is called when it is
    /// printed, never another account that took its earlier name.
    #[test]
    fn a_profile_is_called_what_it_is_now() {
        let f = Fixture::new();
        f.add("home");
        let path = f.store.path().unwrap();
        let home = f.account("home").stored;
        assert_eq!(called_now(&path, &home), Some(name("home")));
        f.rename("home", "family").unwrap();
        f.add("home");
        assert_eq!(called_now(&path, &home), Some(name("family")));
        f.remove("family").unwrap();
        assert_eq!(called_now(&path, &home), None);
    }

    /// The README's "A lost config" for the profile that had adopted the
    /// sign-in from before profiles: `adopt` gives the sign-in back, its
    /// earlier storage name the queued posts. `add` does not find the sign-in.
    #[test]
    fn a_lost_config_gives_the_adopted_sign_in_back_with_adopt() {
        for (adopt, signed_in) in [(true, true), (false, false)] {
            let f = Fixture::new();
            f.keys
                .set(SESSION_ACCOUNT, &session("a@example.com"))
                .unwrap();
            let make = |adopt| {
                f.run(match adopt {
                    true => ProfilesCommand::Adopt {
                        name: "home".into(),
                    },
                    false => ProfilesCommand::Add {
                        name: "home".into(),
                    },
                })
                .unwrap()
            };
            make(true);
            let id = f.queue(Some("home"));
            let earlier = f.storage("home");
            let path = f.store.path().unwrap();
            std::fs::remove_file(&path).unwrap();
            make(adopt);
            let text = std::fs::read_to_string(&path).unwrap();
            assert!(f.owned("home").is_empty());
            std::fs::write(&path, text.replace(&f.storage("home"), &earlier)).unwrap();
            assert_eq!(f.owned("home"), [id]);
            let home = f.account("home");
            assert_eq!(home.session_in(&f.stores()).unwrap().is_some(), signed_in);
        }
    }

    /// A post a lost config left is refused a second time only for the account
    /// it was queued for; where that is not known, it is said.
    #[test]
    fn a_post_waiting_for_no_profile_is_refused_for_the_same_account_only() {
        let f = Fixture::new();
        f.add("home");
        let id = f.queue(Some("home"));
        let md5 = new_job().md5;
        let of = |f: &Fixture, md5: &str| {
            let home = f.account("home");
            home.waits_unowned(&f.stores(), &f.state_dir(), &f.profiles(), md5)
        };
        // Its own profile's post is not one of these.
        assert_eq!(of(&f, &md5).unwrap(), None);

        std::fs::remove_file(f.store.path().unwrap()).unwrap();
        f.add("home");
        let for_account = |user_id| {
            crate::publishing::update(&f.state_dir(), |q| {
                q.job_mut(id).unwrap().user_id = user_id;
                Ok(())
            })
            .unwrap()
        };
        let warned = |of: Result<Option<Waiting>, CliError>| {
            let w = of.unwrap().unwrap();
            assert_eq!(w.jobs, [id]);
            w.warning
        };
        // Neither account known, then one of the two, then two accounts.
        assert!(warned(of(&f, &md5)).contains(&format!("job {id}")));
        for_account(Some(100000001));
        warned(of(&f, &md5));
        let session = Session {
            email: "a@example.com".into(),
            user_id: 100000001,
            token: 1,
        };
        f.account("home")
            .save_session(&f.stores(), &session)
            .unwrap();
        for_account(None);
        warned(of(&f, &md5));
        for_account(Some(100000002));
        warned(of(&f, &md5));

        for_account(Some(100000001));
        let refused = of(&f, &md5).unwrap_err();
        assert_eq!(refused.exit_code(), 2);
        assert!(refused.remedy().unwrap().contains("--again"));
        assert_eq!(refused.to_json()["error"]["reason"], "already_queued");
        assert_eq!(of(&f, "another drawing").unwrap(), None);
    }

    /// A remove cut off after the sign-in was deleted completes when run
    /// again.
    #[test]
    fn a_remove_cut_off_partway_completes_when_run_again() {
        let f = Fixture::new();
        f.add("home");
        f.vault
            .put(&f.entry("home"), &session("someone@example.com"))
            .unwrap();
        let gone = f.account("home").stored;
        let cut = f.host().remove_data(&gone, &|| {
            Err(CliError::Other("the config was not written".into()))
        });
        assert!(cut.is_err());
        assert!(f.vault.names().unwrap().is_empty());
        assert!(f.profiles().contains(&name("home")));
        f.remove("home").unwrap();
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

        // A new profile of a name a post was queued under does not post it,
        // and the post is shown by the name its profile has now.
        f.add("home");
        assert!(f.owned("home").is_empty());
        let profiles = f.profiles();
        let storage = f.storage("family");
        let say = |s: &str| {
            let s = shown(&profiles, s);
            (s.to_string(), s.name, s.removed)
        };
        assert_eq!(say(&storage), ("family".into(), "family".into(), false));
        for gone in ["elsewhere", "home"] {
            assert_eq!(say(gone), (format!("{gone} (removed)"), gone.into(), true));
        }
    }

    /// Signing out with `--forget` keeps the vault's key while an entry no
    /// configured profile names is left (`profiles leftovers` lists those),
    /// and deletes it with the last one.
    #[test]
    fn the_vaults_key_goes_with_its_last_entry_whoever_it_is() {
        let f = Fixture::new();
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        let sealed = session("someone@example.com");
        f.vault.put(&f.entry("home"), &sealed).unwrap();
        f.vault.put("stranded/session", &sealed).unwrap();
        let Slot::Vault(entry) = f.account("home").slot else {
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
        ProfileArg::new(Some(name.into()))
    }

    /// A command running as a profile (a post in progress) keeps it from
    /// being removed, adopted or not, with nothing changed. A rename goes
    /// through, and leaves the command its sign-in and its posts.
    #[test]
    fn a_profile_in_use_is_not_removed() {
        let f = Fixture::new();
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        f.add("home");
        f.add("spare");
        let entry = f.entry("home");
        f.vault
            .put(&entry, &session("someone@example.com"))
            .unwrap();
        let jobs = [f.queue(Some("work")), f.queue(Some("home"))];
        for (n, job) in ["work", "home"].into_iter().zip(jobs) {
            let (acct, post) = Account::hold(&flag(n), &f.store).unwrap();
            assert_eq!(acct.name, name(n));
            // Two commands may run as one profile.
            let second = Account::hold(&flag(n), &f.store).unwrap();
            f.rename(n, "studio").unwrap();
            let now = f.account("studio");
            assert!(acct.slot == now.slot);
            assert_eq!(f.owned("studio"), [job]);
            let e = f.remove("studio").unwrap_err();
            assert_eq!(e.exit_code(), 2);
            assert!(e.message().contains("is running as profile"), "{e:?}");
            assert!(f.profiles().contains(&name("studio")));
            drop((post, second));
            f.rename("studio", n).unwrap();
        }
        assert!(f.keys.get(SESSION_ACCOUNT).unwrap().is_some());
        assert!(f.vault.get(&entry).unwrap().is_some());
        f.remove("spare").unwrap();
    }

    /// A command that starts during a removal waits for it, then finds the
    /// profile gone, also when one of that name was added since: nothing is
    /// sent or queued as it.
    #[test]
    fn a_command_that_starts_during_a_removal_stops_after_it() {
        for added in [false, true] {
            let f = Fixture::new();
            f.add("home");
            let host = f.host();
            let path = f.store.path().unwrap();
            host.hold_alone(f.account("home").stored.storage(), "home")
                .unwrap();
            std::thread::scope(|s| {
                let post = s.spawn(move || {
                    Account::hold(&flag("home"), &crate::config::store(Some(&path))).map(|_| ())
                });
                std::thread::sleep(Duration::from_millis(200));
                assert!(!post.is_finished(), "it did not wait for the removal");
                host.update(&mut |p| {
                    *p = Profiles::new();
                    if added {
                        p.add(name("home"));
                    }
                    Ok(())
                })
                .unwrap();
                drop(host);
                let e = post.join().unwrap().unwrap_err();
                assert_eq!(e.exit_code(), if added { 1 } else { 2 });
                assert!(e.message().contains("home"), "{e:?}");
            });
        }
    }

    /// A sign-in whose profile is removed before it is stored stores nothing,
    /// also when one of that name was added since; after a rename it lands.
    #[test]
    fn a_sign_in_is_stored_only_while_its_profile_is_there() {
        let me = Session {
            email: "someone@example.com".into(),
            user_id: 1,
            token: 1,
        };
        for added in [false, true] {
            let f = Fixture::new();
            let stores = f.stores();
            f.add("home");
            let home = f.account("home");
            f.rename("home", "family").unwrap();
            assert_eq!(home.sign_in(&stores, &f.store, None, &me).unwrap(), 0);
            assert_eq!(
                f.account("family")
                    .session_in(&stores)
                    .unwrap()
                    .map(|s| s.user_id),
                Some(1)
            );
            f.remove("family").unwrap();
            if added {
                f.add("home");
            }
            for entry in stores.vault.names().unwrap() {
                stores.vault.delete(&entry).unwrap();
            }
            assert!(home.sign_in(&stores, &f.store, None, &me).is_err());
            assert!(stores.vault.names().unwrap().is_empty());
        }
    }

    /// What earlier versions wrote goes on working with nothing moved: 0.1.x's
    /// queue with its keychain item, and the config, vault and queue from
    /// before storage names, adopted and not, also after a rename.
    #[test]
    fn what_earlier_versions_wrote_keeps_working() {
        let sealed = session("someone@example.com");

        // 0.1.x: no profiles, the sign-in in its keychain item.
        let f = Fixture::with(include_str!("../tests/fixtures/upgrade/config-0.1.json"));
        std::fs::create_dir_all(f.state_dir()).unwrap();
        let queue = f.state_dir().join("publish-queue.json");
        std::fs::write(
            &queue,
            include_str!("../tests/fixtures/upgrade/publish-queue-0.1.json"),
        )
        .unwrap();
        f.keys.set(SESSION_ACCOUNT, &sealed).unwrap();
        f.run(ProfilesCommand::Adopt {
            name: "work".into(),
        })
        .unwrap();
        f.rename("work", "studio").unwrap();
        let stores = f.stores();
        let signed_in = |f: &Fixture, stores: &Stores, n: &str| {
            f.account(n).session_in(stores).unwrap().unwrap().email
        };
        assert_eq!(signed_in(&f, &stores, "studio"), "someone@example.com");
        assert_eq!(f.owned("studio"), [1]);

        // Profiles from before storage names.
        let f = Fixture::with(include_str!(
            "../tests/fixtures/upgrade/config-profiles.json"
        ));
        std::fs::create_dir_all(f.state_dir()).unwrap();
        let queue = f.state_dir().join("publish-queue.json");
        let written = include_str!("../tests/fixtures/upgrade/publish-queue-profiles.json");
        std::fs::write(&queue, written).unwrap();
        f.keys.set(SESSION_ACCOUNT, &sealed).unwrap();
        f.vault
            .put("home/session", &session("home@example.com"))
            .unwrap();
        let stores = f.stores();
        let check = |work: &str, home: &str| {
            assert_eq!(signed_in(&f, &stores, work), "someone@example.com");
            assert_eq!(signed_in(&f, &stores, home), "home@example.com");
            assert_eq!(f.owned(work), [1, 2]);
            assert_eq!(f.owned(home), [3]);
        };
        check("work", "home");
        f.rename("work", "studio").unwrap();
        f.rename("home", "family").unwrap();
        check("studio", "family");
        assert_eq!(std::fs::read_to_string(&queue).unwrap(), written);
        assert_eq!(f.vault.names().unwrap(), ["home/session"]);
        // A profile that takes the freed name gets neither.
        f.add("home");
        assert!(f.account("home").session_in(&stores).unwrap().is_none());
        assert!(f.owned("home").is_empty());
    }

    /// What is kept under a storage name no profile has is listed, posts that
    /// still wait included, and removed by that name; a profile's is not.
    #[test]
    fn leftovers_are_listed_and_removed_by_storage_name() {
        let f = Fixture::with(r#"{"profiles": {"home": {}, "old": {}}}"#);
        let sealed = session("someone@example.com");
        for entry in ["home/session", "old/session"] {
            f.vault.put(entry, &sealed).unwrap();
        }
        let kept = f.queue(Some("home"));
        f.queue(Some("old"));
        std::fs::write(f.store.path().unwrap(), r#"{"profiles": {"home": {}}}"#).unwrap();
        let found = || {
            let mut found = Leftovers::new(BIN, &f.profiles()).unwrap();
            f.host()
                .leftovers(&LeftoversArgs::default(), &mut found)
                .unwrap();
            found.list().leftovers
        };
        let list = found();
        assert_eq!(list.len(), 1);
        assert_eq!(list[0].storage_name.as_str(), "old");
        assert_eq!((list[0].entries, list[0].files), (1, 1));
        f.run(ProfilesCommand::Leftovers(LeftoversArgs {
            remove: Some("old".into()),
            force: true,
            ..LeftoversArgs::default()
        }))
        .unwrap();
        assert!(found().is_empty());
        assert_eq!(f.vault.names().unwrap(), ["home/session"]);
        assert_eq!(f.owned("home"), [kept]);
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
        let none = ProfileArg::new(None);
        assert_eq!(Account::select(&none, &f.store).unwrap_err().exit_code(), 2);
        f.run(ProfilesCommand::Add {
            name: "home".into(),
        })
        .unwrap();
        // A lone profile is never picked.
        assert_eq!(Account::select(&none, &f.store).unwrap_err().exit_code(), 2);
        let other = flag("work");
        assert_eq!(
            Account::select(&other, &f.store).unwrap_err().exit_code(),
            2
        );
        let home = flag("home");
        assert_eq!(Account::select(&home, &f.store).unwrap().name, name("home"));
    }
}
