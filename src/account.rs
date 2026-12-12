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
use pk_cli_auth::vault::{KeyStore, ProfileMove, Vault};
use pk_cli_config::profile::command::{update_in, Change, ProfileHost};
use pk_cli_config::profile::{ProfileArg, ProfileName, Profiles};
use pk_cli_config::ConfigStore;
use pk_cli_core::CliError;
use pk_cli_secrets::{QuietRead, Secret};

use crate::config::{Config, BIN};
use crate::gallery::{Session, SESSION_ACCOUNT};

/// The vault entry, under `<profile>/`, a profile's Divoom session is kept in.
pub const SESSION_ENTRY: &str = "session";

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
        let raw = match &self.slot {
            Slot::Keychain(account) => crate::secrets::store().get(account)?,
            Slot::Vault(entry) => vault()?.get(entry)?,
        };
        let Some(raw) = raw else {
            return Ok(None);
        };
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

    pub fn save_session(&self, session: &Session) -> Result<(), CliError> {
        let raw = Secret::new(serde_json::to_string(session).expect("session serializes"));
        match &self.slot {
            Slot::Keychain(account) => crate::secrets::store().set(account, &raw),
            Slot::Vault(entry) => vault()?.put(entry, &raw),
        }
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
    let adopted = profiles
        .names()
        .any(|n| profiles.legacy_credential(n).is_some());
    if unowned == 0 || adopted {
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
        if self.load()?.legacy_credential(from).is_none() {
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
        let waiting: Vec<String> = crate::publishing::read(&self.state_dir)?
            .jobs
            .iter()
            .filter(|j| j.waits() && acct.owns_job(j))
            .map(|j| j.id.to_string())
            .collect();
        if !waiting.is_empty() {
            return Err(CliError::Usage(format!(
                "profile `{name}` has posts in the publish queue (job {}); nothing was removed",
                waiting.join(", ")
            ))
            .with_remedy(format!(
                "post them with `{BIN} --profile {name} publish-queue run`, or drop each with \
                 `{BIN} publish-queue remove <id>`"
            )));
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
            use crate::publishing::{add, update, NewJob};
            std::fs::create_dir_all(self.state_dir()).unwrap();
            let new = NewJob {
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
                profile: profile.unwrap_or_default().into(),
            };
            let id = add(&self.state_dir(), new, "2026-12-01T00:00:00Z").unwrap();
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
        f.keys
            .set(SESSION_ACCOUNT, &session("someone@example.com"))
            .unwrap();
        let reads = f.keys.reads();
        assert_eq!(
            f.host().legacy_credential().unwrap().as_deref(),
            Some(SESSION_ACCOUNT)
        );
        // MemoryKeys answers get_quiet itself or through one read; either
        // way the lookup is a single read, never a retry.
        assert!(f.keys.reads() - reads <= 1);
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
