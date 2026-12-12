//! Offline surface tests: every command's help, exit codes, and the JSON
//! output contract. Nothing here reaches a panel, the network, or the real
//! keychain: each test gets its own empty config directory, no panel is
//! configured, the daemon port points at nothing, and the keychain service
//! is a throwaway name.

use std::path::PathBuf;
use std::sync::atomic::{AtomicUsize, Ordering};

use assert_cmd::Command;
use predicates::prelude::*;
use serde_json::{json, Value};

static NEXT: AtomicUsize = AtomicUsize::new(0);

/// A fresh config directory per test, named by counter (not the clock:
/// parallel tests read the same clock value often enough to collide).
fn config_dir() -> PathBuf {
    let n = NEXT.fetch_add(1, Ordering::SeqCst);
    let dir = std::env::temp_dir().join(format!("pixoo-surface-{}-{n}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(dir.join("pixoo")).unwrap();
    // A port nothing listens on, so a daemon running on this machine is not seen.
    let port = std::net::TcpListener::bind("127.0.0.1:0")
        .unwrap()
        .local_addr()
        .unwrap()
        .port();
    std::fs::write(
        dir.join("pixoo/config.json"),
        format!("{{\"webhook_port\": {port}, \"profiles\": {{\"{PROFILE}\": {{}}}}}}"),
    )
    .unwrap();
    dir
}

fn pixoo_in(dir: &PathBuf) -> Command {
    let mut c = Command::cargo_bin("pixoo").unwrap();
    c.env("XDG_CONFIG_HOME", dir)
        // The vault lives under $HOME (~/.config/pixoo/vault): keep it in the test's directory.
        .env("HOME", dir)
        .env("PIXOO_KEYCHAIN_SERVICE", "piekstra.pixoo.hermetic-tests")
        .env_remove("PIXOO_DEVICE")
        .env_remove("PIXOO_TRANSPORT")
        .env_remove("PIXOO_WEBHOOK_TOKEN")
        .env_remove("GIPHY_API_KEY")
        .env_remove("NO_COLOR");
    c
}

fn pixoo() -> Command {
    pixoo_in(&config_dir())
}

/// The profile every test config has (signed in to nothing).
const PROFILE: &str = "work";

/// `pixoo --profile work`, for a command that acts on a Divoom account.
fn pixoo_as(dir: &PathBuf) -> Command {
    let mut c = pixoo_in(dir);
    c.args(["--profile", PROFILE]);
    c
}

fn pixoo_account() -> Command {
    pixoo_as(&config_dir())
}

fn json_of(out: &assert_cmd::assert::Assert) -> Value {
    let stdout = String::from_utf8(out.get_output().stdout.clone()).unwrap();
    serde_json::from_str(&stdout)
        .unwrap_or_else(|e| panic!("stdout is not one JSON document ({e}): {stdout}"))
}

/// Subcommand names listed under "Commands:" in a help page.
fn subcommands(help: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut inside = false;
    for line in help.lines() {
        if line.trim_end() == "Commands:" {
            inside = true;
            continue;
        }
        if inside {
            if !line.starts_with("  ") {
                break;
            }
            if let Some(name) = line.split_whitespace().next() {
                if name != "help" {
                    out.push(name.to_string());
                }
            }
        }
    }
    out
}

#[test]
fn every_command_help_renders() {
    // Walks the whole tree, so a new command is covered without editing this
    // list. Catches clap runtime panics (a flag colliding with a global) that
    // only show when that subtree is built.
    let mut queue: Vec<Vec<String>> = vec![vec![]];
    let mut seen = 0;
    while let Some(path) = queue.pop() {
        let out = pixoo().args(&path).arg("--help").assert().success();
        let help = String::from_utf8(out.get_output().stdout.clone()).unwrap();
        assert!(help.contains("Usage:"), "{path:?}: {help}");
        seen += 1;
        for sub in subcommands(&help) {
            let mut p = path.clone();
            p.push(sub);
            queue.push(p);
        }
    }
    assert!(seen > 40, "walked only {seen} help pages");
}

#[test]
fn top_level_help_lists_the_standard_surface() {
    let out = pixoo().arg("--help").assert().success();
    let help = String::from_utf8(out.get_output().stdout.clone()).unwrap();
    for cmd in [
        "show",
        "preview",
        "scene",
        "notify",
        "ambient",
        "feed",
        "daemon",
        "auth",
        "config",
        "mcp",
        "self-update",
        "completions",
        "info",
        "api",
    ] {
        assert!(subcommands(&help).iter().any(|c| c == cmd), "missing {cmd}");
    }
    for flag in ["--json", "--quiet", "--no-color", "--device", "--profile"] {
        assert!(help.contains(flag), "missing {flag}");
    }
}

#[test]
fn info_lists_every_command_that_does_something() {
    let v = json_of(&pixoo().args(["info", "--json"]).assert().success());
    let caps: Vec<&str> = v["capabilities"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(Value::as_str)
        .collect();
    let out = pixoo().arg("--help").assert().success();
    let help = String::from_utf8(out.get_output().stdout.clone()).unwrap();
    // The standard commands every family CLI has are described by `info` itself.
    let standard = [
        "config",
        "auth",
        "profiles",
        "self-update",
        "completions",
        "info",
        "help",
    ];
    for cmd in subcommands(&help) {
        if !standard.contains(&cmd.as_str()) {
            assert!(caps.contains(&cmd.as_str()), "info does not list `{cmd}`");
        }
    }
}

#[test]
fn info_describes_the_cli() {
    let v = json_of(&pixoo().args(["info", "--json"]).assert().success());
    assert_eq!(v["schema"], "cli-info/v1");
    assert_eq!(v["name"], "pixoo");
    assert_eq!(v["spec"], "piekstra-cli/1");
    assert_eq!(v["auth"]["required"], false);
    assert!(v["capabilities"]
        .as_array()
        .unwrap()
        .iter()
        .any(|c| c == "show"));
}

#[test]
fn version_names_the_build() {
    pixoo()
        .arg("--version")
        .assert()
        .success()
        .stdout(predicate::str::contains(env!("CARGO_PKG_VERSION")));
}

#[test]
fn no_color_is_accepted() {
    pixoo()
        .env("NO_COLOR", "1")
        .args(["info"])
        .assert()
        .success();
}

#[test]
fn completions_render_for_each_shell() {
    for shell in ["bash", "zsh", "fish"] {
        pixoo()
            .args(["completions", shell])
            .assert()
            .success()
            .stdout(predicate::str::contains("pixoo"));
    }
}

#[test]
fn a_command_needing_the_panel_says_how_to_configure_one() {
    for args in [
        vec!["status"],
        vec!["brightness"],
        vec!["api", "Channel/GetIndex"],
        vec!["overlay", "clear"],
        // No panel to reach is not one that could not be reached: the face
        // does not go through the cloud.
        vec!["clock", "61"],
    ] {
        let out = pixoo_account().args(&args).arg("--json").assert().code(2);
        let v = json_of(&out);
        assert_eq!(v["error"]["code"], "usage", "{args:?}");
        assert!(
            v["error"]["remedy"]
                .as_str()
                .unwrap()
                .contains("pixoo discover --save"),
            "{args:?}"
        );
    }
}

#[test]
fn clock_checks_its_device_id_first() {
    let out = pixoo_account()
        .args(["clock", "61", "--device-id", "0", "--json"])
        .assert()
        .code(2);
    assert!(json_of(&out)["error"]["message"]
        .as_str()
        .unwrap()
        .contains("--device-id"));
    // It is for a face's cloud route, so it needs a face.
    pixoo_account()
        .args(["clock", "--device-id", "100000001"])
        .assert()
        .code(2);
}

#[test]
fn a_cloud_command_is_checked_then_needs_a_divoom_sign_in() {
    for args in [
        vec!["api", "--cloud", "not a command"],
        vec!["api", "--cloud", "../UserLogin"],
        vec!["api", "--cloud", "//x"],
        vec!["api", "--cloud", "UserLogin"],
        vec!["api", "--cloud", "Sys/GetConf", "--data", "[1]"],
        vec!["api", "--cloud", "Sys/GetConf", "--data", "{nope"],
    ] {
        let out = pixoo_account().args(&args).arg("--json").assert().code(2);
        assert_eq!(json_of(&out)["error"]["code"], "usage", "{args:?}");
    }
    // --force and --dry-run belong to --cloud (clap's error, not JSON).
    pixoo_account()
        .args(["api", "--force", "Channel/GetIndex"])
        .assert()
        .code(2);
    // A write asks first, before any keychain read: refused without a terminal.
    for cmd in ["Channel/SetClockConfig", "SetUserInfo", "Draw/SetInfo"] {
        let out = pixoo_account()
            .args(["api", "--cloud", cmd, "--json"])
            .assert()
            .code(6);
        assert_eq!(
            json_of(&out)["error"]["code"],
            "confirmation_required",
            "{cmd}"
        );
    }
    // A read, signed out: 3. Linux CI has no keychain service, where the
    // read fails outright (1).
    let out = pixoo_account()
        .args(["api", "--cloud", "Sys/GetConf", "--json"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    if cfg!(target_os = "linux") {
        assert!(code == Some(3) || code == Some(1), "{code:?}");
    } else {
        assert_eq!(code, Some(3));
    }
    if code == Some(3) {
        assert!(json_of(&out)["error"]["message"]
            .as_str()
            .unwrap()
            .contains("auth login"));
    }
}

#[test]
fn bad_arguments_fail_before_any_device_contact() {
    // A configured but unreachable panel: these must fail on validation, fast.
    let dir = config_dir();
    pixoo_in(&dir)
        .args(["config", "set", "device", "192.0.2.1"])
        .assert()
        .success();
    for (args, code) in [
        (vec!["brightness", "200"], 2),
        (vec!["show", "/nonexistent/picture.png"], 4),
        (vec!["preview", "@nope"], 4),
        (vec!["scene", "template", "nope"], 4),
        (vec!["show", "{\"layers\":[{\"type\":\"wat\"}]}"], 2),
        (vec!["show", "@fireplace", "--set", "fire=1,2"], 2),
        (vec!["timer", "start", "0"], 2),
        (vec!["timer", "start", "61m"], 2),
        (vec!["timer", "start", "soon"], 2),
    ] {
        let out = pixoo_in(&dir)
            .args(&args)
            .arg("--json")
            .timeout(std::time::Duration::from_secs(20))
            .assert()
            .code(code);
        assert!(json_of(&out)["error"]["message"].is_string(), "{args:?}");
    }
}

#[test]
fn clap_rejects_out_of_range_choices() {
    pixoo().args(["rotate", "45"]).assert().code(2);
    pixoo().args(["screen", "maybe"]).assert().code(2);
    pixoo().args(["noise", "loud"]).assert().code(2);
    pixoo().args(["stopwatch", "lap"]).assert().code(2);
    pixoo()
        .args(["scoreboard", "--red", "1000"])
        .assert()
        .code(2);
    pixoo()
        .args(["scoreboard", "--reset", "--blue", "1"])
        .assert()
        .code(2);
    pixoo().args(["visualizer", "256"]).assert().code(2);
    pixoo().args(["time-format", "13"]).assert().code(2);
    pixoo()
        .args(["music", "now", "--player", "nope"])
        .assert()
        .code(2);
}

#[test]
fn destructive_commands_need_force_when_not_interactive() {
    let dir = config_dir();
    pixoo_in(&dir)
        .args(["config", "set", "device", "192.0.2.1"])
        .assert()
        .success();
    let v = json_of(&pixoo_in(&dir).args(["reboot", "--json"]).assert().code(6));
    assert_eq!(v["error"]["code"], "confirmation_required");
}

#[test]
fn config_round_trips_and_validates() {
    let dir = config_dir();
    pixoo_in(&dir)
        .args(["config", "set", "device", "pixoo.local"])
        .assert()
        .success();
    pixoo_in(&dir)
        .args(["config", "set", "max_frames", "12"])
        .assert()
        .success();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["config", "show", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["device"], "pixoo.local");
    assert_eq!(v["max_frames"], 12);
    for (k, bad) in [
        ("device", "999.1.1.1"),
        ("device", "http://x"),
        ("max_frames", "500"),
        ("nope", "1"),
    ] {
        pixoo_in(&dir)
            .args(["config", "set", k, bad])
            .assert()
            .code(2);
    }
    pixoo_in(&dir)
        .args(["config", "unset", "device"])
        .assert()
        .success();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["config", "show", "--json"])
            .assert()
            .success(),
    );
    assert!(v.get("device").is_none());
}

#[test]
fn auth_status_needs_no_credential() {
    let v = json_of(
        &pixoo_account()
            .args(["auth", "status", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "auth-status/v1");
    assert_eq!(v["required"], false);
    // "unavailable" where the machine has no keychain service (Linux CI).
    assert!(
        v["giphy_key"] == "none" || v["giphy_key"] == "unavailable",
        "{v}"
    );
}

#[test]
fn auth_status_and_logout_report_no_divoom_account() {
    let v = json_of(
        &pixoo_account()
            .args(["auth", "status", "--json"])
            .assert()
            .success(),
    );
    assert!(v["divoom_account"].is_null(), "{v}");
    // Linux CI has no keychain service, where deleting fails outright.
    let out = pixoo_account().args(["auth", "logout", "--json"]).assert();
    if out.get_output().status.success() {
        let v = json_of(&out);
        assert_eq!(v["signed_out"], false);
        assert_eq!(v["credential_removed"], false);
        assert!(v["mcp_token_removed"].is_null(), "{v}");
    }
    // --forget also tries the web server's token, and says what a server
    // still running on $PIXOO_MCP_TOKEN would keep accepting.
    let out = pixoo_account()
        .args(["auth", "logout", "--forget", "--json"])
        .assert();
    if out.get_output().status.success() {
        let v = json_of(&out);
        assert_eq!(v["mcp_token_removed"], false, "{v}");
        assert_eq!(v["vault_empty"], true, "{v}");
        let err = String::from_utf8_lossy(&out.get_output().stderr).to_string();
        assert!(err.contains("PIXOO_MCP_TOKEN"), "{err}");
    } else {
        // No keychain service: every deletion was tried and each is named.
        let o = out.get_output();
        let text = format!(
            "{}{}",
            String::from_utf8_lossy(&o.stdout),
            String::from_utf8_lossy(&o.stderr)
        );
        assert!(
            text.contains("could not remove") && text.contains("the connector token"),
            "{text}"
        );
    }
    // A sign-in no configured profile names still keeps the vault's key.
    let dir = config_dir();
    let vault = dir.join(".config/pixoo/vault");
    std::fs::create_dir_all(&vault).unwrap();
    let stray = vault.join(format!("{}.pkv", "a".repeat(64)));
    std::fs::write(&stray, b"sealed").unwrap();
    let out = pixoo_as(&dir)
        .args(["auth", "logout", "--forget", "--json"])
        .assert();
    if out.get_output().status.success() {
        assert_eq!(json_of(&out)["vault_empty"], false);
    }
    // Whether or not the keychain answered.
    assert!(stray.exists());
    let quiet = pixoo_account()
        .args(["auth", "logout", "--forget", "--quiet"])
        .assert();
    if quiet.get_output().status.success() {
        assert!(quiet.get_output().stderr.is_empty());
    }
}

#[test]
fn auth_login_checks_its_input_before_the_network() {
    pixoo()
        .args(["auth", "login", "--account", " ", "--stdin"])
        .write_stdin("pw\n")
        .assert()
        .code(2);
    pixoo()
        .args(["auth", "login", "--email", "someone@example.com", "--stdin"])
        .write_stdin("")
        .assert()
        .code(2);
}

#[test]
fn publish_dry_run_encodes_without_signing_in() {
    let v = json_of(
        &pixoo_account()
            .args([
                "publish",
                "@snowfall",
                "--title",
                "Snow",
                "--description",
                "Quiet #snow",
                "--category",
                "holiday",
                "--dry-run",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-publish/v1");
    assert_eq!(v["dry_run"], true);
    assert_eq!(v["visibility"], "public");
    assert!(v["bytes"].as_u64().unwrap() > 6);
    assert_eq!(v["request"]["Classify"], 17);
    assert_eq!(v["request"]["FileTagArray"], json!(["snow"]));
    assert!(v["request"].get("Token").is_none(), "{v}");
    assert!(v["state"].is_null() && v["gallery_id"].is_null(), "{v}");
}

#[test]
fn publish_refuses_bad_input_and_a_missing_sign_in() {
    pixoo_account()
        .args(["publish", "@snowfall", "--title", "  ", "--dry-run"])
        .assert()
        .code(2);
    pixoo_account()
        .args(["publish", "@snowfall", "--title", "x", "--category", "nope"])
        .assert()
        .code(2);
    // No session in the test keychain: refused before anything is sent.
    // Linux CI has no keychain service, which is exit 1.
    let out = pixoo_account()
        .args(["publish", "@snowfall", "--title", "x", "--force", "--json"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    assert!(code == Some(3) || code == Some(1), "{code:?}");
}

#[test]
fn publish_design_dry_run_takes_everything_from_the_catalogue_without_signing_in() {
    let v = json_of(
        &pixoo_account()
            .args([
                "publish-design",
                "@rice-terraces-art",
                "--dry-run",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-publish-design/v1");
    assert_eq!(v["design"], "rice-terraces");
    assert_eq!(v["part"], "both");
    assert_eq!(v["category"], "nature");
    assert_eq!(v["dry_run"], true);
    // The art version, publicly, with the catalogue's tags.
    let art = &v["art"];
    assert_eq!(art["schema"], "pixoo-publish/v1");
    assert_eq!(art["visibility"], "public");
    assert_eq!(art["title"], "Rice Terraces");
    assert_eq!(art["check"]["passed"], true);
    assert_eq!(art["request"]["Classify"], 6);
    assert_eq!(
        art["request"]["FileTagArray"],
        json!(["riceterraces", "landscape", "pixelart"])
    );
    assert!(art["request"]["Content"]
        .as_str()
        .unwrap()
        .ends_with("#riceterraces #landscape #pixelart"));
    assert!(art["request"].get("Token").is_none(), "{v}");
    // The face: stored, never a gallery post, then shared on 284 with its colours.
    let face = &v["face"];
    assert_eq!(face["template"], "rice-terraces");
    assert_eq!(face["request"]["Command"], "Cloud/UploadLocal");
    assert!(face["request"].get("Token").is_none(), "{v}");
    assert!(face["file_id"].is_null());
    assert_eq!(face["check"]["passed"], true);
    assert!(
        !face["check"]["findings"]
            .as_array()
            .unwrap()
            .iter()
            .any(|f| f["check"] == "panel_text_left_out"),
        "the face draws its own clock: {v}"
    );
    assert_eq!(face["share"]["face"], 284);
    assert_eq!(face["share"]["name"], "Rice Terraces Clock");
    assert_eq!(face["share"]["shared"], false);
    assert_eq!(
        face["share"]["changes"],
        json!([
            "ClockImg={file_id}",
            "HourColor=#FFFFFF",
            "MinColor=#FFFFFF",
            "TextColor=#FFFFFF",
            "MonAColor=#FFF0D8",
            "MdayColor=#FFF0D8"
        ])
    );
    // One part at a time.
    let art_only = json_of(
        &pixoo_account()
            .args([
                "publish-design",
                "rice-terraces",
                "--part",
                "art",
                "--dry-run",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert!(
        art_only["face"].is_null() && art_only["art"].is_object(),
        "{art_only}"
    );
    let face_only = json_of(
        &pixoo_account()
            .args([
                "publish-design",
                "rice-terraces",
                "--part",
                "face",
                "--dry-run",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert!(
        face_only["art"].is_null() && face_only["face"].is_object(),
        "{face_only}"
    );
}

#[test]
fn publish_design_finishes_only_what_its_record_says_is_left() {
    let dir = config_dir();
    std::fs::create_dir_all(dir.join("pixoo/state")).unwrap();
    let write = |accounts: &str| {
        std::fs::write(
            dir.join("pixoo/state/published-designs.json"),
            format!(r#"{{"version": 1, "accounts": {{{accounts}}}}}"#),
        )
        .unwrap();
    };
    let record = |art: &str, face: &str| {
        write(&format!(
            r#""100000003": {{"account": "owner@example.com", "designs": {{"rice-terraces": {{{art}{face}}}}}}}"#
        ))
    };
    let art_posted = r#""art": {"state": "posted", "title": "Rice Terraces", "description": "d", "sent_at": 1, "gallery_id": 4555001, "file_id": "group1/M00/x"}"#;
    let face_shared = r#", "face": {"state": "shared", "file_id": "group9/M09/y", "stored_at": 2, "shared_at": 3}"#;
    let face_stored = r#", "face": {"state": "stored", "file_id": "group9/M09/y", "stored_at": 2}"#;
    let face_lost =
        r#", "face": {"state": "share_unknown", "file_id": "group9/M09/y", "stored_at": 2}"#;
    let dry = |extra: &[&str]| {
        let mut args = vec!["publish-design", "rice-terraces", "--dry-run", "--json"];
        args.extend_from_slice(extra);
        json_of(&pixoo_as(&dir).args(&args).assert().success())
    };
    let dry_text = |extra: &[&str]| {
        let mut args = vec!["publish-design", "rice-terraces", "--dry-run"];
        args.extend_from_slice(extra);
        let out = pixoo_as(&dir).args(&args).assert().success();
        String::from_utf8(out.get_output().stdout.clone()).unwrap()
    };

    // All of it went out: nothing to send, and the record's ids are reported.
    record(art_posted, face_shared);
    let v = dry(&[]);
    assert_eq!(v["account"], "owner@example.com");
    assert_eq!(v["art"]["already"], true);
    assert_eq!(v["art"]["gallery_id"], 4555001);
    assert_eq!(v["face"]["already"], true);
    assert_eq!(v["face"]["share"]["shared"], true);
    assert_eq!(v["face"]["share"]["changes"][0], "ClockImg=group9/M09/y");
    assert_eq!(v["record"]["art"]["state"], "posted");
    assert_eq!(v["record_checked"], true);
    let text = dry_text(&[]);
    assert!(text.contains("nothing to send"), "{text}");
    assert!(!text.contains("was not checked"), "{text}");
    // --again sends it all again.
    assert_eq!(dry(&["--again"])["art"]["already"], false);
    assert!(dry_text(&["--again"]).contains("would publish"));

    // The art is posted and the face stored: only the share is left.
    record(art_posted, face_stored);
    assert!(dry_text(&[]).contains("would share rice-terraces's clock face"));
    assert_eq!(dry(&[])["face"]["file_id"], "group9/M09/y");

    // A share whose answer was lost is not sent again without --again.
    record(art_posted, face_lost);
    assert!(dry_text(&[]).contains("the last share's answer was lost"));
    assert!(dry_text(&["--part", "face", "--again"]).contains("would share"));

    // With two accounts in the record, a dry run cannot tell whose profile
    // it is for, so it goes by none; a run goes by the signed-in one.
    write(&format!(
        r#""100000003": {{"account": "owner@example.com", "designs": {{"rice-terraces": {{{art_posted}{face_shared}}}}}}},
            "100000004": {{"account": "other@example.com", "designs": {{}}}}"#
    ));
    let v = dry(&[]);
    assert!(v["account"].is_null(), "{v}");
    assert_eq!(v["art"]["already"], false);
    assert_eq!(v["record_checked"], false);

    // Nor does it borrow the record's only account when there are two
    // profiles, either of which may be it; it says it did not look.
    record(art_posted, face_shared);
    pixoo_in(&dir)
        .args(["profiles", "add", "home"])
        .assert()
        .success();
    let v = dry(&[]);
    assert!(v["account"].is_null(), "{v}");
    assert_eq!(v["art"]["already"], false);
    assert_eq!(v["record_checked"], false);
    let text = dry_text(&[]);
    assert!(
        text.contains("record of what was sent was not checked"),
        "{text}"
    );
    assert!(text.contains("would publish"), "{text}");
    // With nothing on record there was nothing to miss.
    write("");
    assert_eq!(dry(&[])["record_checked"], true);

    // A record this build cannot read is not overwritten.
    std::fs::write(dir.join("pixoo/state/published-designs.json"), "{not json").unwrap();
    pixoo_as(&dir)
        .args(["publish-design", "rice-terraces", "--dry-run"])
        .assert()
        .failure()
        .stderr(predicate::str::contains("could not be read"));
}

#[test]
fn publish_design_refuses_what_the_catalogue_cannot_post() {
    let out = pixoo_account()
        .args(["publish-design", "no-such-design", "--dry-run", "--json"])
        .assert()
        .code(4);
    let e = json_of(&out);
    assert!(
        e["error"]["message"]
            .as_str()
            .unwrap()
            .contains("not a design in the catalogue"),
        "{e}"
    );
    // The Holiday Hearth has no art version, and no colours for a share.
    pixoo_account()
        .args(["publish-design", "fireplace", "--dry-run", "--json"])
        .assert()
        .code(2)
        .stdout(predicate::str::contains(r#""reason": "nothing_to_post""#))
        .stderr(predicate::str::contains("no art version"));
    pixoo_account()
        .args(["publish-design", "fireplace", "--part", "face", "--dry-run"])
        .assert()
        .code(2)
        .stderr(predicate::str::contains("clock and date colours"));
    pixoo_account()
        .args(["publish-design", "hearth", "--part", "nope", "--dry-run"])
        .assert()
        .code(2);
    // No session in the test keychain: refused before anything is sent.
    // Linux CI has no keychain service, which is exit 1.
    let out = pixoo_account()
        .args(["publish-design", "hearth", "--force", "--json"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    assert!(code == Some(3) || code == Some(1), "{code:?}");
}

#[test]
fn unpublish_needs_an_id_and_a_sign_in() {
    pixoo_account()
        .args(["unpublish", "0", "--force"])
        .assert()
        .code(2);
    pixoo_account().args(["unpublish", "abc"]).assert().code(2);
    let out = pixoo_account()
        .args(["unpublish", "7", "--force", "--json"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    assert!(code == Some(3) || code == Some(1), "{code:?}");
}

#[test]
fn face_commands_check_their_arguments_and_ask_before_signing_in() {
    for args in [
        &["face", "settings", "0"][..],
        &["face", "set", "284"],
        &["face", "set", "284", "HourColor", "--force"],
        &["face", "set", "284", "=1", "--force"],
        &[
            "face",
            "share",
            "284",
            "--name",
            " ",
            "--description",
            "x",
            "--force",
        ],
        &[
            "face",
            "share",
            "284",
            "--name",
            "x",
            "--description",
            "",
            "--force",
        ],
        &["face", "add", "abc"],
        &[
            "face",
            "share",
            "284",
            "--name",
            "n",
            "--description",
            "d",
            "HourColor",
            "--force",
        ],
        &["face", "--device-id", "0", "mine"],
        &["face", "mine", "--device-id", "-4"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // A write asks first; with no terminal to answer, that is exit 6.
    for args in [
        &["face", "set", "284", "HourColor=#fff"][..],
        &["face", "add", "284"],
        &["face", "remove", "284"],
        &["face", "share", "284", "--name", "n", "--description", "d"],
        &[
            "face",
            "share",
            "284",
            "--name",
            "n",
            "--description",
            "d",
            "ClockImg=group1/x",
        ],
    ] {
        pixoo_account().args(args).assert().code(6);
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["face", "mine", "--json"][..],
        &["face", "add", "284", "--force"],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn playlist_and_custom_check_their_arguments_and_ask_before_signing_in() {
    let fixtures = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures");
    let sync = fixtures.join("playlists-sync.json");
    let sync = sync.to_str().unwrap();
    let not_a_plan = fixtures.join("custom-time.json");
    let not_a_plan = not_a_plan.to_str().unwrap();
    for args in [
        &["playlist", "show", "0"][..],
        &["playlist", "create", " ", "--force"],
        &["playlist", "create", &"x".repeat(33), "--force"],
        &["playlist", "add", "7"],
        &["playlist", "add", "7", "-1", "--force"],
        &["playlist", "add", "7", "5", "5", "--force"],
        &["playlist", "cover", "7", "not-an-id", "--force"],
        &["playlist", "describe", "7", &"x".repeat(201), "--force"],
        &["playlist", "play", "7", "--seconds", "3601"],
        &["playlist", "play", "7", "--seconds", "30", "--once"],
        &["playlist", "time", "--seconds", "5", "--once"],
        &["playlist", "--device-id", "0", "list"],
        &["playlist", "sync", "/nonexistent/plan.json"],
        &["playlist", "sync", not_a_plan],
        &["custom", "show", "0"],
        &["custom", "show", "11"],
        &["custom", "set", "3"],
        &["custom", "set", "3", "abc", "--force"],
        &["custom", "time", "3"],
        &["custom", "time", "3", "--seconds", "3601"],
        &["playlist", "sync", sync, "--force", "--dry-run"],
        &["custom", "time", "3", "--once", "--sound", "loud"],
        &["custom", "clear", "0", "--force"],
        &["custom", "sync", not_a_plan],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // A write asks first; with no terminal to answer, that is exit 6.
    for args in [
        &["playlist", "create", "n"][..],
        &["playlist", "add", "7", "5"],
        &["playlist", "remove", "7", "5"],
        &["playlist", "rename", "7", "n"],
        &["playlist", "describe", "7", ""],
        &["playlist", "cover", "7", "5"],
        &["playlist", "hide", "7"],
        &["playlist", "unhide", "7"],
        &["playlist", "delete", "7"],
        &["playlist", "play", "7"],
        &["playlist", "time", "--once"],
        &["playlist", "play", "7", "--seconds", "0"],
        &["custom", "time", "3", "--seconds", "0"],
        &["custom", "set", "3", "5", "--pingpong"],
        &["custom", "add", "3", "5"],
        &["custom", "clear", "3"],
        &["custom", "time", "3", "--seconds", "10"],
        &["custom", "play", "3"],
    ] {
        pixoo_account().args(args).assert().code(6);
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["playlist", "list", "--json"][..],
        &["playlist", "delete", "7", "--dry-run"],
        &["playlist", "sync", sync],
        &["custom", "pages", "--json"],
        &["custom", "sync", sync],
        &["custom", "sync", sync, "--dry-run"],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn community_checks_its_arguments_and_asks_before_replying() {
    let long = "x".repeat(501);
    for args in [
        &["community", "comments", "0"][..],
        &["community", "comments", "abc"],
        &["community", "reply", "0", "5", "Thanks!", "--force"],
        &["community", "reply", "7", "-1", "Thanks!", "--force"],
        &["community", "reply", "7", "5", "   ", "--force"],
        &["community", "reply", "7", "5", &long, "--force"],
        &["community", "reply", "7", "5"],
        &["community", "like", "0", "5", "--force"],
        &["community", "like", "7", "-1", "--force"],
        &["community", "like", "7"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // A reply asks first; with no terminal to answer, that is exit 6.
    pixoo_account()
        .args(["community", "reply", "7", "5", "Thanks!"])
        .assert()
        .code(6);
    pixoo_account()
        .args(["community", "reply", "7", "5", "Thanks!", "--like"])
        .assert()
        .code(6);
    // So does a like on its own, and taking it back.
    for args in [&["7", "5"][..], &["7", "5", "--undo"]] {
        pixoo_account()
            .args(["community", "like"])
            .args(args)
            .assert()
            .code(6);
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["community", "posts", "--json"][..],
        &["community", "unanswered", "--json"],
        &["community", "like", "7", "5", "--dry-run", "--json"],
        &[
            "community",
            "reply",
            "7",
            "5",
            "Thanks!",
            "--dry-run",
            "--json",
        ],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn follow_bio_and_messages_check_their_arguments_and_ask_before_signing_in() {
    let long = "x".repeat(501);
    for args in [
        &["community", "follow", "0", "--force"][..],
        &["community", "follow", "abc", "--force"],
        &["community", "follow"],
        &["community", "bio", "set", "Pixoo 64 faces", "--force"],
        &["community", "bio", "set", "Pixoo 64 faces", "--dry-run"],
        &["community", "bio", "set", &long, "--force"],
        &["community", "messages", "--limit", "0"],
        &["community", "posts", "--sort", "shares"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // Digits are refused with the reason and what to do instead.
    let out = pixoo_account()
        .args(["community", "bio", "set", "Pixoo 64", "--json"])
        .assert()
        .code(2);
    let msg = json_of(&out)["error"]["message"]
        .as_str()
        .unwrap()
        .to_string();
    assert!(
        msg.contains("***") && msg.contains("spell numbers out"),
        "{msg}"
    );
    // Follow, unfollow and a new bio ask first; with no terminal, exit 6.
    for args in [
        &["community", "follow", "7"][..],
        &["community", "follow", "7", "--undo"],
        &["community", "bio", "set", "Pixel art clocks"],
        &["community", "bio", "set", ""],
        &["community", "bio", "set", "Pixoo 64", "--allow-digits"],
    ] {
        let out = pixoo_account().args(args).arg("--json").assert().code(6);
        assert_eq!(
            json_of(&out)["error"]["code"],
            "confirmation_required",
            "{args:?}"
        );
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["community", "following", "--json"][..],
        &["community", "messages", "--json"],
        &["community", "bio", "--json"],
        &[
            "community",
            "posts",
            "--sort",
            "views",
            "--public",
            "--json",
        ],
        &["community", "follow", "7", "--dry-run", "--json"],
        &["community", "follow", "7", "--force", "--json"],
        &[
            "community",
            "bio",
            "set",
            "Pixel art clocks",
            "--dry-run",
            "--json",
        ],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn the_social_profile_commands_check_their_arguments_and_ask_before_replying() {
    let long = "x".repeat(501);
    for args in [
        &["community", "comments", "list", "0"][..],
        &["community", "comments", "list", "abc"],
        &["community", "posts", "get", "-3"],
        &["community", "posts", "list", "--since", "2026-13-01"],
        &[
            "community",
            "posts",
            "list",
            "--since",
            "2026-12-09",
            "--until",
            "2026-12-01",
        ],
        &[
            "community",
            "comments",
            "reply",
            "0",
            "5",
            "Thanks!",
            "--force",
        ],
        &[
            "community",
            "comments",
            "reply",
            "7",
            "x",
            "Thanks!",
            "--force",
        ],
        &["community", "comments", "reply", "7", "5", "   ", "--force"],
        &["community", "comments", "reply", "7", "5", &long, "--force"],
        &["community", "comments", "reply", "7"],
        // --post takes the place of the first id: three words beside it is one too many.
        &[
            "community",
            "comments",
            "reply",
            "7",
            "5",
            "Thanks!",
            "--post",
            "7",
            "--force",
        ],
        &[
            "community",
            "comments",
            "reply",
            "5",
            "--post",
            "7",
            "--force",
        ],
        &["community", "comments"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // A reply asks first, in either form; with no terminal to answer, exit 6.
    for args in [
        &["community", "comments", "reply", "7", "5", "Thanks!"][..],
        &[
            "community",
            "comments",
            "reply",
            "5",
            "Thanks!",
            "--post",
            "7",
            "--like",
        ],
    ] {
        pixoo_account().args(args).assert().code(6);
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["community", "posts", "list", "--json"][..],
        &["community", "posts", "get", "7", "--json"],
        &["community", "accounts", "list", "--json"],
        &["community", "comments", "list", "7", "--json"],
        &["community", "comments", "unanswered", "--json"],
        &[
            "community",
            "comments",
            "reply",
            "7",
            "5",
            "Thanks!",
            "--dry-run",
            "--json",
        ],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn rewards_and_contest_check_their_arguments_and_need_a_sign_in() {
    for args in [
        &["community", "rewards", "--shop", "x"][..],
        &["community", "contest", "--shop"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    // No session in the test keychain (Linux CI has no keychain: exit 1).
    for args in [
        &["community", "rewards", "--json"][..],
        &["community", "rewards", "--shop"],
        &["community", "contest", "--json"],
    ] {
        let out = pixoo_account().args(args).assert().failure();
        let code = out.get_output().status.code();
        assert!(code == Some(3) || code == Some(1), "{args:?}: {code:?}");
    }
}

#[test]
fn info_declares_the_social_profile() {
    let v = json_of(&pixoo().args(["info", "--json"]).assert().success());
    assert!(
        v["profiles"]
            .as_array()
            .unwrap()
            .iter()
            .any(|p| p == "social/v1"),
        "{v}"
    );
}

#[test]
fn avatar_checks_its_arguments_and_asks_before_signing_in() {
    let v = json_of(
        &pixoo_account()
            .args(["avatar", "set", "@snowfall", "--dry-run", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-avatar/v1");
    assert_eq!(v["action"], "set");
    assert_eq!(v["dry_run"], true);
    assert!(v["frames"].as_u64().unwrap() >= 1, "{v}");
    assert!(v["file_id"].is_null());
    for args in [
        &["avatar", "set", "@snowfall", "--title", " ", "--dry-run"][..],
        &["avatar", "use"],
        &["avatar", "use", "group1/x", "--gallery-id", "3"],
        &["avatar", "use", "--gallery-id", "0", "--force"],
        &["avatar", "use", "two words", "--force"],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    for args in [
        &["avatar", "set", "@snowfall"][..],
        &["avatar", "use", "group1/x"],
        &["avatar", "use", "--gallery-id", "3"],
    ] {
        pixoo_account().args(args).assert().code(6);
    }
    let out = pixoo_account()
        .args(["avatar", "show", "--json"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    assert!(code == Some(3) || code == Some(1), "{code:?}");
}

#[test]
fn templates_and_scene_tools_work_offline() {
    let v = json_of(
        &pixoo()
            .args(["scene", "templates", "--json"])
            .assert()
            .success(),
    );
    let names: Vec<&str> = v["items"]
        .as_array()
        .unwrap()
        .iter()
        .map(|t| t["name"].as_str().unwrap())
        .collect();
    for t in [
        "fireplace",
        "clock",
        "snowfall",
        "now-playing",
        "notification",
        "status",
        "spring",
        "fourth-of-july",
        "winter",
        "tropical-beach",
        "tropical-beach-art",
    ] {
        assert!(names.contains(&t), "missing template {t}");
    }
    let beach = v["items"]
        .as_array()
        .unwrap()
        .iter()
        .find(|t| t["name"] == "tropical-beach")
        .unwrap();
    assert_eq!(beach["collection"], "coasts");
    assert!(beach["about"]
        .as_str()
        .unwrap()
        .starts_with("Tropical Beach: "));
    let v = json_of(
        &pixoo()
            .args(["scene", "template", "clock", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-scene/v1");
    let v = json_of(
        &pixoo()
            .args(["scene", "schema", "--json"])
            .assert()
            .success(),
    );
    assert!(v.get("properties").is_some() || v.get("$defs").is_some());
    pixoo()
        .args(["scene", "guide"])
        .assert()
        .success()
        .stdout(predicate::str::contains("device_text"));
}

#[test]
fn preview_at_draws_the_clock_at_that_time() {
    let dir = config_dir();
    let shot = |at: &str, file: &str| {
        let out = dir.join(file);
        pixoo_in(&dir)
            .args(["preview", "@fireplace", "--at", at, "-o"])
            .arg(&out)
            .assert()
            .success();
        std::fs::read(&out).unwrap()
    };
    let first = shot("10:08", "a.png");
    assert_eq!(first, shot("10:08", "b.png"));
    assert_ne!(first, shot("11:08", "c.png"));
    pixoo_in(&dir)
        .args(["preview", "@fireplace", "--at", "99:99", "-o"])
        .arg(dir.join("d.png"))
        .assert()
        .code(2);
    pixoo_in(&dir)
        .args([
            "preview",
            "@fireplace",
            "--at",
            "10:08",
            "--as-published",
            "-o",
        ])
        .arg(dir.join("e.png"))
        .assert()
        .code(2);
}

#[test]
fn preview_writes_png_and_gif_without_a_panel() {
    let dir = config_dir();
    for (src, file) in [("@snowfall", "a.png"), ("@clock", "b.gif")] {
        let out = dir.join(file);
        let v = json_of(
            &pixoo_in(&dir)
                .args(["preview", src, "-o"])
                .arg(&out)
                .args(["--scale", "2", "--json"])
                .assert()
                .success(),
        );
        assert_eq!(v["schema"], "pixoo-preview/v1");
        assert!(v["frames"].as_u64().unwrap() >= 1);
        assert!(v["upload_secs"].as_f64().is_some());
        assert!(out.exists(), "{}", out.display());
    }
    let v = json_of(
        &pixoo_in(&dir)
            .args(["preview", "{\"layers\":[{\"type\":\"rect\",\"x\":0,\"y\":0,\"w\":64,\"h\":64,\"color\":\"#f00\",\"fill\":true}]}", "-o"])
            .arg(dir.join("c.png"))
            .arg("--json")
            .assert()
            .success(),
    );
    // A single flat colour is made of 4×4 blocks: it goes up at 16 px.
    assert_eq!(v["upload_width"], 16);
}

#[test]
fn export_writes_a_gif_and_refuses_other_formats() {
    let dir = config_dir();
    let out = dir.join("hearth.gif");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["export", "@fireplace", "-o"])
            .arg(&out)
            .arg("--json")
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-export/v1");
    assert!(v["colors"].as_u64().unwrap() <= 256);
    assert_eq!(v["panel_text_left_out"], true);
    assert!(v["live"].is_boolean());
    assert_eq!(&std::fs::read(&out).unwrap()[..6], b"GIF89a");
    assert!(!dir.join("hearth.gif.part").exists());

    // Text mode: only the path on stdout; the advice goes to stderr, and -q drops it.
    let text = pixoo_in(&dir)
        .args(["export", "@fireplace", "-o"])
        .arg(&out)
        .assert()
        .success();
    let o = text.get_output();
    assert_eq!(
        String::from_utf8_lossy(&o.stdout).trim(),
        out.display().to_string()
    );
    assert!(String::from_utf8_lossy(&o.stderr).contains("Divoom app"));
    let quiet = pixoo_in(&dir)
        .args(["export", "@fireplace", "-q", "-o"])
        .arg(&out)
        .assert()
        .success();
    assert!(quiet.get_output().stderr.is_empty());

    pixoo_in(&dir)
        .args(["export", "@clock", "-o"])
        .arg(dir.join("x.png"))
        .assert()
        .code(2);
    // Never written over its own source.
    pixoo_in(&dir)
        .arg("export")
        .arg(&out)
        .arg("-o")
        .arg(&out)
        .assert()
        .code(2);
    assert_eq!(&std::fs::read(&out).unwrap()[..6], b"GIF89a");
}

#[test]
fn tunes_list_and_render_offline() {
    let dir = config_dir();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["tune", "list", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-tunes/v1");
    let tunes = v["items"].as_array().unwrap();
    assert!(tunes.iter().any(|t| t["id"] == "hearth"));
    assert!(tunes
        .iter()
        .all(|t| t["loop_seconds"].as_f64().unwrap() > 0.0));
    assert!(tunes
        .iter()
        .any(|t| t["id"] == "soundtrack-cozy-nights" && t["kind"] == "soundtrack"));

    let v = json_of(
        &pixoo_in(&dir)
            .args(["tune", "list", "--kind", "soundtrack", "--json"])
            .assert()
            .success(),
    );
    let soundtracks = v["items"].as_array().unwrap();
    assert!(!soundtracks.is_empty());
    assert!(soundtracks.iter().all(|t| t["kind"] == "soundtrack"));

    let v = json_of(
        &pixoo_in(&dir)
            .args(["tune", "arrange", "--check", "--json", "--repo"])
            .arg(env!("CARGO_MANIFEST_DIR"))
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-soundtracks/v1");
    assert_eq!(v["changed"], false);
    assert_eq!(v["items"].as_array().unwrap().len(), soundtracks.len());

    // A stale file fails the check as `pixoo check` fails: exit 1, with the
    // document saying it changed, and nothing written.
    let repo = dir.join("checkout");
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
    for f in [
        "designs/arrangements.json",
        "designs/playlists.json",
        "site/tunes.json",
        "site/soundtracks.json",
    ] {
        std::fs::create_dir_all(repo.join(f).parent().unwrap()).unwrap();
        std::fs::copy(root.join(f), repo.join(f)).unwrap();
    }
    let stale = repo.join("site/soundtracks.json");
    let before = format!("{}\n", std::fs::read_to_string(&stale).unwrap());
    std::fs::write(&stale, &before).unwrap();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["tune", "arrange", "--check", "--json", "--repo"])
            .arg(&repo)
            .assert()
            .code(1)
            .stderr(predicates::str::contains("make soundtracks")),
    );
    assert_eq!(
        (v["changed"].clone(), v["written"].clone()),
        (json!(true), json!(false))
    );
    assert_eq!(std::fs::read_to_string(&stale).unwrap(), before);

    let out = dir.join("hearth.wav");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["tune", "render", "hearth", "--seconds", "2", "--json", "-o"])
            .arg(&out)
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-tune-render/v1");
    let wav = std::fs::read(&out).unwrap();
    assert_eq!((&wav[..4], &wav[8..12]), (&b"RIFF"[..], &b"WAVE"[..]));
    assert_no_part_files(&dir);

    for (args, code) in [
        (vec!["tune", "render", "nope"], 4),
        (vec!["tune", "render", "hearth", "-o", "x.mp3"], 2),
        (vec!["tune", "render", "hearth", "--volume", "2"], 2),
        (vec!["tune", "render", "hearth", "--loops", "0"], 2),
        (vec!["tune", "list", "--kind", "jingle"], 2),
        (
            vec!["tune", "arrange", "--repo", "/nonexistent", "--check"],
            4,
        ),
    ] {
        pixoo_in(&dir).args(&args).assert().code(code);
    }
}

#[test]
fn video_checks_its_arguments_before_any_work() {
    let dir = config_dir();
    let mp4 = dir.join("v.mp4");
    let mp4 = mp4.to_str().unwrap();
    let long = "piekstra.github.io/".repeat(5);
    for (args, code) in [
        (vec!["video", "@hearth-art", "-o", "v.gif"], 2),
        (vec!["video", "@hearth-art", "--volume", "2", "-o", mp4], 2),
        (vec!["video", "@hearth-art", "--length", "3", "-o", mp4], 2),
        (
            vec!["video", "@hearth-art", "--aspect", "4:5", "-o", mp4],
            2,
        ),
        (vec!["video", "@hearth-art", "--gain", "loud", "-o", mp4], 2),
        (
            vec!["video", "@hearth-art", "--backdrop", "nope", "-o", mp4],
            2,
        ),
        (vec!["video", "@hearth-art", "--title=", "-o", mp4], 2),
        (
            vec!["video", "@hearth-art", "--title", "Hearth", "-o", mp4],
            2,
        ),
        (
            vec!["video", "@hearth-art", &format!("--site={long}"), "-o", mp4],
            2,
        ),
        (vec!["video", "@hearth-art", "--tune", "nope", "-o", mp4], 4),
        // Only a design in the catalogue has a title to put there.
        (vec!["video", "@clock", "--title", "-o", mp4], 2),
        (vec!["video", "@nope", "-o", mp4], 4),
        // Something to film, and only one thing.
        (vec!["video", "-o", mp4], 2),
        (vec!["video", "--playlist", "nope", "-o", mp4], 4),
        (
            vec![
                "video",
                "--playlist",
                "cozy-nights",
                "@hearth-art",
                "-o",
                mp4,
            ],
            2,
        ),
        // A playlist's length and music are its soundtrack's.
        (
            vec![
                "video",
                "--playlist",
                "cozy-nights",
                "--length",
                "20",
                "-o",
                mp4,
            ],
            2,
        ),
        (
            vec![
                "video",
                "--playlist",
                "cozy-nights",
                "--tune",
                "hearth",
                "-o",
                mp4,
            ],
            2,
        ),
        (
            vec![
                "video",
                "--playlist",
                "cozy-nights",
                "--style",
                "photo",
                "-o",
                mp4,
            ],
            2,
        ),
        (
            vec!["video", "--playlist", "cozy-nights", "--title=", "-o", mp4],
            2,
        ),
        (vec!["video", "--playlist", "cozy-nights", "-o", "v.gif"], 2),
    ] {
        let out = pixoo_in(&dir)
            .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
            .args(&args)
            .arg("--json")
            .assert()
            .code(code);
        let stdout = String::from_utf8_lossy(&out.get_output().stdout).to_string();
        if !stdout.is_empty() {
            assert!(json_of(&out)["error"]["message"].is_string(), "{args:?}");
        }
    }
    assert!(!dir.join("v.mp4").exists());
}

/// Every box in an MP4 with its path (`/moov/trak/mdia/mdhd`) and its
/// contents after the header, looking inside the boxes that hold others.
fn mp4_boxes(bytes: &[u8]) -> Vec<(String, Vec<u8>)> {
    fn walk(b: &[u8], path: &str, out: &mut Vec<(String, Vec<u8>)>) {
        let mut i = 0;
        while i + 8 <= b.len() {
            let mut size = u32::from_be_bytes(b[i..i + 4].try_into().unwrap()) as usize;
            let tag = String::from_utf8_lossy(&b[i + 4..i + 8]).into_owned();
            let mut head = 8;
            if size == 1 {
                size = u64::from_be_bytes(b[i + 8..i + 16].try_into().unwrap()) as usize;
                head = 16;
            } else if size == 0 {
                size = b.len() - i;
            }
            let body = &b[i + head..(i + size).min(b.len())];
            let here = format!("{path}/{tag}");
            out.push((here.clone(), body.to_vec()));
            // Containers, and the sample entries under stsd (whose own
            // fields come before their boxes).
            let inner = match tag.as_str() {
                "moov" | "trak" | "edts" | "mdia" | "minf" | "stbl" => Some(0),
                "stsd" => Some(8),
                "avc1" => Some(78),
                "mp4a" => Some(28),
                _ => None,
            };
            if let Some(skip) = inner.filter(|&k| k <= body.len()) {
                walk(&body[skip..], &here, out);
            }
            i += size.max(8);
        }
    }
    let mut out = Vec::new();
    walk(bytes, "", &mut out);
    out
}

/// The contents of the boxes whose path ends with `tag` (`"/elst"`).
fn mp4_named<'a>(boxes: &'a [(String, Vec<u8>)], tag: &str) -> Vec<&'a [u8]> {
    boxes
        .iter()
        .filter(|(p, _)| p.ends_with(tag))
        .map(|(_, b)| b.as_slice())
        .collect()
}

/// Nothing half-written is left beside the output.
fn assert_no_part_files(dir: &std::path::Path) {
    for e in std::fs::read_dir(dir).unwrap() {
        let name = e.unwrap().file_name();
        assert!(!name.to_string_lossy().ends_with(".part"), "{name:?} left");
    }
}

#[test]
fn a_bare_title_or_site_leaves_the_source_where_it_is() {
    // `--title` takes its text only after `=`, so a source after it is
    // still the source: these get as far as looking for ffmpeg.
    let dir = config_dir();
    for flag in ["--title", "--site"] {
        let v = json_of(
            &pixoo_in(&dir)
                .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
                .args(["video", flag, "@hearth-art", "--json", "-o"])
                .arg(dir.join("v.mp4"))
                .assert()
                .code(1),
        );
        assert!(
            v["error"]["remedy"].as_str().unwrap().contains("ffmpeg"),
            "{flag}"
        );
    }
}

#[test]
fn video_without_ffmpeg_says_how_to_get_it() {
    let dir = config_dir();
    for what in [
        vec!["@hearth-art"],
        vec!["--playlist", "cozy-nights", "--title", "--site"],
    ] {
        let v = json_of(
            &pixoo_in(&dir)
                .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
                .arg("video")
                .args(&what)
                .args(["--json", "-o"])
                .arg(dir.join("v.mp4"))
                .assert()
                .code(1),
        );
        assert!(
            v["error"]["remedy"].as_str().unwrap().contains("ffmpeg"),
            "{what:?}"
        );
    }
}

#[test]
fn an_unknown_playlist_names_the_ones_there_are() {
    let dir = config_dir();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["video", "--playlist", "nope", "--json", "-o"])
            .arg(dir.join("v.mp4"))
            .assert()
            .code(4),
    );
    let message = v["error"]["message"].as_str().unwrap();
    assert!(
        message.contains("cozy-nights") && message.contains("under-the-water"),
        "{message}"
    );
}

/// The installed ffmpeg, if it can encode the video; tests that need one
/// pass without it (CI has none).
fn ffmpeg_with_h264() -> bool {
    std::process::Command::new("ffmpeg")
        .args(["-hide_banner", "-encoders"])
        .output()
        .map(|o| {
            let list = String::from_utf8_lossy(&o.stdout);
            (list.contains(" libx264 ") || list.contains(" h264_videotoolbox "))
                && list.contains(" aac ")
        })
        .unwrap_or(false)
}

#[test]
fn video_writes_an_mp4_with_its_tune() {
    if !ffmpeg_with_h264() {
        eprintln!("skipped: no ffmpeg with H.264 and AAC");
        return;
    }
    let dir = config_dir();
    let out = dir.join("hearth.mp4");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["video", "@hearth-art", "--length", "5", "--title", "--site"])
            .args(["--json", "-o"])
            .arg(&out)
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-video/v1");
    assert_eq!(
        (v["width"].as_u64(), v["height"].as_u64()),
        (Some(1080), Some(1920))
    );
    assert_eq!(v["fps"], 30);
    assert_eq!(v["tune"]["id"], "hearth");
    assert_eq!(v["title"], "Hearth");
    assert_eq!(v["design"]["loops"].as_f64().unwrap().fract(), 0.0);
    let bytes = std::fs::read(&out).unwrap();
    assert_eq!(&bytes[4..8], b"ftyp");
    // +faststart: the index comes before the media.
    let at = |tag: &[u8]| bytes.windows(4).position(|w| w == tag).unwrap();
    assert!(at(b"moov") < at(b"mdat"));
    assert_eq!(v["bytes"].as_u64(), Some(bytes.len() as u64));
    assert_no_part_files(&dir);
    // What Instagram and Threads ask of an upload beyond the codecs.
    let boxes = mp4_boxes(&bytes);
    assert_eq!(mp4_named(&boxes, "/elst").len(), 0, "no edit lists");
    assert_eq!(
        mp4_named(&boxes, "/ctts").len(),
        0,
        "no frames out of order"
    );
    let colr = mp4_named(&boxes, "/colr");
    assert_eq!(
        &colr[0][..10],
        b"nclx\0\x01\0\x01\0\x01",
        "BT.709 throughout"
    );
    // The sound track's bytes over its length: AAC at 128 kbps.
    let sound = mp4_named(&boxes, "/trak")
        .into_iter()
        .map(mp4_boxes)
        .find(|t| mp4_named(t, "/hdlr").iter().any(|h| &h[8..12] == b"soun"))
        .expect("a sound track");
    let be32 = |b: &[u8], at: usize| u32::from_be_bytes(b[at..at + 4].try_into().unwrap());
    let mdhd = mp4_named(&sound, "/mdhd")[0];
    let seconds = f64::from(be32(mdhd, 16)) / f64::from(be32(mdhd, 12));
    let stsz = mp4_named(&sound, "/stsz")[0];
    let size: u64 = (0..be32(stsz, 8) as usize)
        .map(|i| u64::from(be32(stsz, 12 + 4 * i)))
        .sum();
    let kbps = size as f64 * 8.0 / seconds / 1000.0;
    assert!((100.0..=136.0).contains(&kbps), "{kbps:.1} kbps");

    // A square one with no tune.
    let v = json_of(
        &pixoo_in(&dir)
            .args(["video", "@hearth-art", "--aspect", "1:1", "--tune", "none"])
            .args(["--length", "5", "--json", "-o"])
            .arg(&out)
            .assert()
            .success(),
    );
    assert_eq!(
        (v["width"].as_u64(), v["height"].as_u64()),
        (Some(1080), Some(1080))
    );
    assert!(v["tune"].is_null());
}

#[test]
fn music_layers_preview_for_scenes_and_are_refused_for_pictures() {
    let dir = config_dir();
    let out = |n: &str| dir.join(n);
    let plain = json_of(
        &pixoo_in(&dir)
            .args(["preview", "@fireplace", "--json", "-o"])
            .arg(out("a.png"))
            .assert()
            .success(),
    );
    let music = json_of(
        &pixoo_in(&dir)
            .args(["preview", "@fireplace", "--music", "--json", "-o"])
            .arg(out("b.png"))
            .assert()
            .success(),
    );
    assert_ne!(
        std::fs::read(out("a.png")).unwrap(),
        std::fs::read(out("b.png")).unwrap()
    );
    assert_eq!(plain["frames"], music["frames"]);

    // A scene file takes --music as a template does.
    let scene = json!({"layers": [], "music_layers": [{"type": "rect", "x": 0, "y": 0, "w": 4, "h": 4, "color": "#ff0000"}]});
    std::fs::write(out("s.json"), scene.to_string()).unwrap();
    pixoo_in(&dir)
        .arg("preview")
        .arg(out("s.json"))
        .args(["-o"])
        .arg(out("s1.png"))
        .assert()
        .success();
    pixoo_in(&dir)
        .arg("preview")
        .arg(out("s.json"))
        .args(["--music", "-o"])
        .arg(out("s2.png"))
        .assert()
        .success();
    assert_ne!(
        std::fs::read(out("s1.png")).unwrap(),
        std::fs::read(out("s2.png")).unwrap()
    );
    pixoo_in(&dir)
        .args(["export", "@fireplace", "--music", "-o"])
        .arg(out("m.gif"))
        .assert()
        .success();

    // Pictures refuse it, before any panel is contacted.
    std::fs::write(out("p.png"), std::fs::read(out("a.png")).unwrap()).unwrap();
    for cmd in ["preview", "show"] {
        let r = pixoo_in(&dir)
            .arg(cmd)
            .arg(out("p.png"))
            .arg("--music")
            .assert()
            .code(2);
        let err = String::from_utf8_lossy(&r.get_output().stderr).to_string();
        assert!(err.contains("--music applies to scenes"), "{cmd}: {err}");
    }
    // `ambient` is a feed mode only; music show does not offer it.
    let r = pixoo_in(&dir)
        .args(["music", "show", "--mode", "ambient"])
        .assert()
        .code(2);
    assert!(String::from_utf8_lossy(&r.get_output().stderr).contains("invalid value"));
}

#[test]
fn an_ambient_music_feed_warns_when_nothing_would_change() {
    let dir = config_dir();
    let v = json_of(
        &pixoo_in(&dir)
            .args([
                "feed", "add", "tunes", "--music", "--mode", "ambient", "--json",
            ])
            .assert()
            .success(),
    );
    assert!(
        v["warning"].as_str().unwrap().contains("no ambient scene"),
        "{v}"
    );
    pixoo_in(&dir)
        .args(["ambient", "set", "@fireplace"])
        .assert()
        .success();
    let v = json_of(
        &pixoo_in(&dir)
            .args([
                "feed", "add", "tunes", "--music", "--mode", "ambient", "--json",
            ])
            .assert()
            .success(),
    );
    assert!(v.get("warning").is_none(), "{v}");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["feed", "list", "--json"])
            .assert()
            .success(),
    );
    assert!(v.to_string().contains("ambient"), "{v}");
}

#[test]
fn feeds_are_validated_and_listed() {
    let dir = config_dir();
    pixoo_in(&dir)
        .args([
            "feed",
            "add",
            "builds",
            "--command",
            "echo ok",
            "--interval",
            "60",
        ])
        .assert()
        .success();
    let v = json_of(
        &pixoo_in(&dir)
            .args(["feed", "list", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["items"][0]["name"], "builds");
    pixoo_in(&dir)
        .args(["feed", "add", "bad", "--url", "ftp://x", "--json"])
        .assert()
        .code(2);
    pixoo_in(&dir)
        .args(["feed", "remove", "builds"])
        .assert()
        .success();
    pixoo_in(&dir)
        .args(["feed", "remove", "builds", "--json"])
        .assert()
        .code(4);
}

#[test]
fn daemon_status_reports_none_running() {
    let v = json_of(
        &pixoo()
            .args(["daemon", "status", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["running"], false);
}

/// A pine whose trunk ends four rows above the snow.
const FLOATING: &str = r##"{"background": "#101830", "layers": [
    {"type": "rect", "x": 0, "y": 54, "w": 64, "h": 10, "color": "#DCE6F5"},
    {"type": "sprite", "x": 10, "y": 46, "rows": ["..w..", ".ggg.", "ggggg", "..b.."],
     "legend": {"g": "#1F5A3A", "w": "#E8F0FF", "b": "#4A2A14"}}]}"##;

fn all_output(out: &assert_cmd::assert::Assert) -> String {
    let o = out.get_output();
    format!(
        "{}{}",
        String::from_utf8_lossy(&o.stdout),
        String::from_utf8_lossy(&o.stderr)
    )
}

#[test]
fn check_reports_what_a_viewer_would_see() {
    let v = json_of(
        &pixoo()
            .args(["check", "@snowfall", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-check/v1");
    assert_eq!(v["passed"], true, "{v}");

    // One JSON document, and exit 1: the check failed. 2 is a scene it
    // could not read.
    let v = json_of(&pixoo().args(["check", FLOATING, "--json"]).assert().code(1));
    assert_eq!(v["passed"], false);
    assert_eq!(v["findings"][0]["check"], "floating");
    assert_eq!(v["findings"][0]["severity"], "error");

    let v = json_of(
        &pixoo()
            .args(["check", "@fireplace", "--publish", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["findings"][0]["check"], "panel_text_left_out", "{v}");
    assert_eq!(v["findings"][0]["severity"], "warning");

    pixoo()
        .args(["check", "{\"layers\": [{\"type\": \"nope\"}]}"])
        .assert()
        .code(2);
}

#[test]
fn a_scene_that_fails_the_check_is_not_sent_unless_overridden() {
    // Refused as a send that needs the owner's word: exit 6, reason check_failed.
    let out = pixoo_account()
        .args(["show", FLOATING, "--dry-run", "--json"])
        .assert()
        .code(6);
    let v = json_of(&out);
    assert_eq!(v["error"]["code"], "confirmation_required", "{v}");
    assert_eq!(v["error"]["reason"], "check_failed", "{v}");
    let text = all_output(&out);
    assert!(
        text.contains("floats 4 row(s)") && text.contains("--override-check"),
        "{text}"
    );
    let v = json_of(
        &pixoo_account()
            .args(["show", FLOATING, "--dry-run", "--override-check", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["check"]["passed"], false, "{v}");

    pixoo_account()
        .args(["publish", FLOATING, "--title", "x", "--dry-run"])
        .assert()
        .code(6);
    let v = json_of(
        &pixoo_account()
            .args([
                "publish",
                FLOATING,
                "--title",
                "x",
                "--dry-run",
                "--override-check",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert_eq!(v["check"]["errors"], 1, "{v}");

    // The ambient scene is refused, or saved with the override (no daemon
    // listens on this test's port, so nothing reaches a panel).
    let dir = config_dir();
    pixoo_as(&dir)
        .args(["ambient", "set", FLOATING])
        .assert()
        .code(6);
    let v = json_of(
        &pixoo_as(&dir)
            .args(["ambient", "set", FLOATING, "--override-check", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["via"], "saved", "{v}");
    // A word too wide for the panel at scale 4: refused before any device is looked for.
    let out = pixoo_account()
        .args(["text", "Supercalifragilistic", "--scale", "4"])
        .assert()
        .code(6);
    assert!(all_output(&out).contains("cut off"), "{}", all_output(&out));
}

#[test]
fn preview_as_published_leaves_the_panel_text_out_and_says_so() {
    let dir = config_dir();
    let png = dir.join("hearth.png");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["preview", "@fireplace", "--as-published", "--json", "-o"])
            .arg(&png)
            .assert()
            .success(),
    );
    assert!(png.exists());
    assert_eq!(
        v["check"]["findings"][0]["check"], "panel_text_left_out",
        "{v}"
    );
}

#[test]
fn publish_queue_adds_lists_and_removes_without_signing_in() {
    let dir = config_dir();
    let v = json_of(
        &pixoo_as(&dir)
            .args([
                "publish",
                "@snowfall",
                "--title",
                "Snow",
                "--queue",
                "--force",
                "--share-face",
                "284",
                "--share-name",
                "Snow Clock",
                "--share-description",
                "Snow falling",
                "--share-set",
                "ClockImg={file_id}",
                "--json",
            ])
            .assert()
            .success(),
    );
    assert_eq!(
        (v["job"].as_u64(), v["state"].as_str()),
        (Some(1), Some("queued")),
        "{v}"
    );
    pixoo_as(&dir)
        .args([
            "publish",
            "@fireplace",
            "--title",
            "Hearth",
            "--private",
            "--queue",
            "--force",
        ])
        .assert()
        .success()
        .stdout(predicate::str::contains("queued as job 2"));
    let l = json_of(
        &pixoo_as(&dir)
            .args(["publish-queue", "list", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(l["schema"], "pixoo-publish-queue/v1");
    let jobs = l["jobs"].as_array().unwrap();
    assert_eq!(jobs.len(), 2, "{l}");
    assert_eq!(jobs[0]["state"], "queued");
    assert_eq!(jobs[0]["share"]["face"], 284);
    assert_eq!(jobs[0]["share"]["changes"], json!(["ClockImg={file_id}"]));
    assert_eq!(jobs[1]["visibility"], "private");
    // Posting needs a sign-in; the jobs stay in line. Linux CI has no
    // keychain service, which is exit 1.
    let out = pixoo_as(&dir)
        .args(["publish-queue", "run", "--force", "--gap", "0"])
        .assert()
        .failure();
    let code = out.get_output().status.code();
    assert!(code == Some(3) || code == Some(1), "{code:?}");
    // Only a failed or unknown job is retried.
    pixoo_as(&dir)
        .args(["publish-queue", "retry", "1"])
        .assert()
        .code(2);
    pixoo_as(&dir)
        .args(["publish-queue", "remove", "2"])
        .assert()
        .success();
    pixoo_as(&dir)
        .args(["publish-queue", "remove", "2"])
        .assert()
        .code(4);
    let l = json_of(
        &pixoo_as(&dir)
            .args(["publish-queue", "list", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(l["jobs"].as_array().unwrap().len(), 1);
}

#[test]
fn a_recorded_refusal_shows_in_the_listing_and_queueing_still_works() {
    let dir = config_dir();
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_secs();
    std::fs::create_dir_all(dir.join("pixoo/state")).unwrap();
    std::fs::write(
        dir.join("pixoo/state/publish-queue.json"),
        json!({"version": 1, "pace": {"account": 100000001, "refused_at": now, "backoff_s": 1200}})
            .to_string(),
    )
    .unwrap();
    pixoo_as(&dir)
        .args([
            "publish",
            "@snowfall",
            "--title",
            "Snow",
            "--queue",
            "--force",
        ])
        .assert()
        .success();
    let l = json_of(
        &pixoo_as(&dir)
            .args(["publish-queue", "list", "--json"])
            .assert()
            .success(),
    );
    assert!(l["held_until"].is_string(), "{l}");
    assert_eq!(l["holds"][0]["profiles"], json!([PROFILE]), "{l}");
    assert_eq!(l["holds"][0]["removed_profiles"], json!([]), "{l}");
    assert_eq!(l["jobs"][0]["state"], "queued");
    // By the name the profile has now, and by its storage name once the
    // config has it no more.
    pixoo_in(&dir)
        .args(["profiles", "rename", PROFILE, "family"])
        .assert()
        .success();
    let list = |args: &[&str]| {
        pixoo_in(&dir)
            .args(["publish-queue", "list"])
            .args(args)
            .assert()
            .success()
    };
    let l = json_of(&list(&["--json"]));
    assert_eq!(l["holds"][0]["profiles"], json!(["family"]), "{l}");
    assert_eq!(l["holds"][0]["removed_profiles"], json!([]), "{l}");
    let config = dir.join("pixoo/config.json");
    let mut cfg: Value = serde_json::from_slice(&std::fs::read(&config).unwrap()).unwrap();
    let gone = cfg["profiles"]
        .as_object_mut()
        .unwrap()
        .remove("family")
        .unwrap();
    let storage = gone["storage_name"].as_str().unwrap_or(PROFILE);
    std::fs::write(&config, cfg.to_string()).unwrap();
    let l = json_of(&list(&["--json"]));
    assert_eq!(l["holds"][0]["profiles"], json!([]), "{l}");
    assert_eq!(l["holds"][0]["removed_profiles"], json!([storage]), "{l}");
    let text = String::from_utf8(list(&[]).get_output().stdout.clone()).unwrap();
    let held = text.lines().find(|l| l.contains("refused")).unwrap();
    assert!(held.contains(&format!("{storage} (removed)")), "{text}");
    cfg["profiles"][PROFILE] = gone;
    std::fs::write(&config, cfg.to_string()).unwrap();
    // A file from a newer build is left alone.
    std::fs::write(
        dir.join("pixoo/state/publish-queue.json"),
        json!({"version": 99}).to_string(),
    )
    .unwrap();
    pixoo_as(&dir)
        .args(["publish-queue", "list"])
        .assert()
        .code(1)
        .stderr(predicate::str::contains("newer pixoo"));
}

#[test]
fn publish_queue_and_share_flags_are_checked_before_anything_else() {
    for args in [
        // A share needs a face, and a face needs a name and a text.
        &["publish", "@snowfall", "--title", "x", "--share-name", "n"][..],
        &[
            "publish",
            "@snowfall",
            "--title",
            "x",
            "--share-face",
            "284",
            "--queue",
        ][..],
        &[
            "publish",
            "@snowfall",
            "--title",
            "x",
            "--share-face",
            "284",
            "--share-name",
            "n",
            "--share-description",
            "d",
            "--share-set",
            "no-equals",
            "--queue",
        ][..],
        &["publish", "@snowfall", "--title", "x", "--wait", "--queue"][..],
        &[
            "publish",
            "@snowfall",
            "--title",
            "x",
            "--queue",
            "--dry-run",
        ][..],
        &["publish-queue", "run", "--gap", "soon"][..],
        &["publish-queue", "run", "--linger", "5x"][..],
    ] {
        pixoo_account().args(args).assert().code(2);
    }
    pixoo_account()
        .args(["publish-queue", "run", "--force"])
        .assert()
        .success()
        .stdout(predicate::str::contains("nothing to post"));
}

#[test]
fn observe_checks_its_arguments_before_the_camera() {
    let dir = config_dir();
    let file = dir.join("not-a-folder");
    std::fs::write(&file, "x").unwrap();
    let file = file.to_str().unwrap();
    for (args, code) in [
        (vec!["observe", "--crop", "1,2,3"], 2),
        (vec!["observe", "--crop", "1200,0,200,200"], 2),
        (vec!["observe", "--fps", "0"], 2),
        (vec!["observe", "--fps", "11"], 2),
        (vec!["observe", "--seconds", "0"], 2),
        (vec!["observe", "--seconds", "601"], 2),
        (vec!["observe", "--threshold", "0"], 2),
        (vec!["observe", "--camera", "0:0"], 2),
        (vec!["observe", "--snapshot", "--seconds", "5"], 2),
        (vec!["observe", "--list-cameras", "--snapshot"], 2),
        (vec!["observe", "--out", file], 2),
        (vec!["observe", "--from", "/nonexistent/frames"], 4),
        (vec!["observe", "--match", "@nope"], 4),
    ] {
        let out = pixoo_in(&dir)
            .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
            .env("XDG_CACHE_HOME", dir.join("cache"))
            .args(&args)
            .arg("--json")
            .assert()
            .code(code);
        let stdout = String::from_utf8_lossy(&out.get_output().stdout).to_string();
        if !stdout.is_empty() {
            assert!(json_of(&out)["error"]["message"].is_string(), "{args:?}");
        }
    }
    // A crop from config is checked the same way.
    pixoo_in(&dir)
        .args(["config", "set", "observe.crop", "1,2,3"])
        .assert()
        .code(2);
    pixoo_in(&dir)
        .args(["config", "set", "observe.crop", "1200,0,200,200"])
        .assert()
        .success();
    pixoo_in(&dir)
        .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
        .env("XDG_CACHE_HOME", dir.join("cache"))
        .args(["observe", "--json"])
        .assert()
        .code(2);
    assert!(!dir.join("cache").exists(), "a folder was made");
}

#[test]
fn observe_without_ffmpeg_says_how_to_get_it() {
    let dir = config_dir();
    for args in [
        vec!["observe", "--seconds", "1"],
        vec!["observe", "--list-cameras"],
    ] {
        let v = json_of(
            &pixoo_in(&dir)
                .env("PIXOO_FFMPEG", "/nonexistent/ffmpeg")
                .env("XDG_CACHE_HOME", dir.join("cache"))
                .args(&args)
                .arg("--json")
                .assert()
                .code(1),
        );
        assert!(
            v["error"]["remedy"].as_str().unwrap().contains("ffmpeg"),
            "{args:?}: {v}"
        );
    }
    assert!(!dir.join("cache").exists(), "a folder was made");
}

/// A design for the observe tests, 64×64, at an animation phase: a red
/// field with a flickering ember, or a blue-and-white checker with a
/// sprite walking across.
fn observe_design(which: char, phase: u32) -> image::RgbImage {
    image::RgbImage::from_fn(64, 64, |x, y| {
        let c = match which {
            'A' => {
                let ember = (28..36).contains(&x) && (44..52).contains(&y);
                if ember && phase.is_multiple_of(2) {
                    [250, 200, 60]
                } else {
                    [180, 40, 30]
                }
            }
            _ => {
                let sx = (phase * 6) % 56;
                if (sx..sx + 8).contains(&x) && (4..12).contains(&y) {
                    [240, 220, 40]
                } else if ((x / 8) + (y / 8)) % 2 == 0 {
                    [30, 60, 200]
                } else {
                    [230, 230, 230]
                }
            }
        };
        image::Rgb(c)
    })
}

/// A synthetic camera frame: a dim room 320×180 with the panel at
/// (100, 30), 120×120, showing `d` duller and tinted, with noise.
fn observe_frame(d: &image::RgbImage, seed: &mut u64) -> image::RgbImage {
    let mut noise = || {
        *seed ^= *seed << 13;
        *seed ^= *seed >> 7;
        *seed ^= *seed << 17;
        (*seed % 1000) as f32 / 1000.0 * 16.0 - 8.0
    };
    image::RgbImage::from_fn(320, 180, |x, y| {
        if (100..220).contains(&x) && (30..150).contains(&y) {
            let p = d.get_pixel((x - 100) * 64 / 120, (y - 30) * 64 / 120).0;
            let gain = [0.8, 0.72, 0.65];
            image::Rgb(std::array::from_fn(|c| {
                (p[c] as f32 * gain[c] + 18.0 + noise()).clamp(0.0, 255.0) as u8
            }))
        } else {
            let v = (34.0 + noise()) as u8;
            image::Rgb([v, v, v.saturating_sub(4)])
        }
    })
}

#[test]
fn observe_reads_a_timeline_from_frames_already_taken() {
    let dir = config_dir();
    let run = dir.join("run");
    std::fs::create_dir_all(run.join("frames")).unwrap();
    let mut seed = 0x9e37_79b9_7f4a_7c15u64;
    let mut i = 0;
    for (d, k) in [('A', 6), ('B', 4), ('A', 5)] {
        for p in 0..k {
            i += 1;
            observe_frame(&observe_design(d, p), &mut seed)
                .save(run.join(format!("frames/frame-{i:04}.png")))
                .unwrap();
        }
    }
    // The animated design as a GIF of its two phases, the other as a still.
    let a = dir.join("ember.gif");
    let b = dir.join("checker.png");
    let frames = (0..2).map(|p| {
        let rgba = image::DynamicImage::ImageRgb8(observe_design('A', p)).to_rgba8();
        image::Frame::from_parts(rgba, 0, 0, image::Delay::from_numer_denom_ms(500, 1))
    });
    image::codecs::gif::GifEncoder::new(std::fs::File::create(&a).unwrap())
        .encode_frames(frames)
        .unwrap();
    observe_design('B', 0).save(&b).unwrap();

    let v = json_of(
        &pixoo_in(&dir)
            .env("XDG_CACHE_HOME", dir.join("cache"))
            .args(["observe", "--from"])
            .arg(&run)
            .args(["--fps", "2", "--match"])
            .arg(&a)
            .arg(&b)
            .arg("--json")
            .assert()
            .success(),
    );
    assert_eq!(v["schema"], "pixoo-observe/v1");
    assert_eq!(v["source"], "frames");
    assert_eq!(v["frames"], 15);
    assert_eq!(v["seconds"], 7.5);
    assert_eq!(v["frame_size"], json!([320, 180]));
    let c = &v["crop"];
    assert_eq!(c["from"], "auto");
    for (k, want) in [("x", 100), ("y", 30), ("w", 120), ("h", 120)] {
        let got = c[k].as_i64().unwrap();
        assert!((got - want).abs() <= 4, "crop {k}: {got}, not about {want}");
    }
    assert_eq!(v["timeline"], "ember 3.0s · checker 2.0s · ember 2.5s");
    let segs = v["segments"].as_array().unwrap();
    let shape: Vec<(String, f64, bool)> = segs
        .iter()
        .map(|s| {
            (
                s["design"].as_str().unwrap().to_string(),
                s["seconds"].as_f64().unwrap(),
                s["partial"].as_bool().unwrap(),
            )
        })
        .collect();
    assert_eq!(
        shape,
        vec![
            ("ember".into(), 3.0, true),
            ("checker".into(), 2.0, false),
            ("ember".into(), 2.5, true)
        ]
    );
    assert_eq!(segs[1]["start"], 3.0);
    assert_eq!(segs[1]["first_frame"], "frame-0007.png");
    let pics = v["pictures"].as_array().unwrap();
    assert_eq!(pics.len(), 2);
    assert_eq!(pics[0]["label"], "A");
    assert_eq!(pics[0]["showings"], 2);
    assert_eq!(pics[0]["match"]["design"], "ember");
    assert!(pics[0]["match"]["confidence"].as_f64().unwrap() >= 0.8);
    for k in ["strip", "crop_image"] {
        let p = v[k].as_str().unwrap();
        assert!(image::open(p).is_ok(), "{k}: {p}");
    }
    for p in pics {
        assert!(image::open(p["path"].as_str().unwrap()).is_ok());
    }
    // Written into the run's folder, with the document beside them.
    assert_eq!(v["dir"], run.to_str().unwrap());
    let saved: Value =
        serde_json::from_str(&std::fs::read_to_string(run.join("observe.json")).unwrap()).unwrap();
    assert_eq!(saved["timeline"], v["timeline"]);

    // Again with a threshold no change reaches: one picture, and the
    // earlier analysis's second picture is gone. The rate and crop come
    // from the run's observe.json.
    let v = json_of(
        &pixoo_in(&dir)
            .args(["observe", "--from"])
            .arg(&run)
            .args(["--threshold", "250", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["timeline"], "A 7.5s");
    assert_eq!(v["crop"]["from"], "run");
    assert!(run.join("picture-A.png").exists());
    assert!(!run.join("picture-B.png").exists());

    // A snapshot of the last frame, written elsewhere with -o.
    let snap = dir.join("snap");
    let v = json_of(
        &pixoo_in(&dir)
            .args(["observe", "--snapshot", "--from"])
            .arg(&run)
            .arg("-o")
            .arg(&snap)
            .arg("--match")
            .arg(&a)
            .arg(&b)
            .arg("--json")
            .assert()
            .success(),
    );
    assert_eq!(v["snapshot"], true);
    assert!(v["frame"].as_str().unwrap().ends_with("frame-0015.png"));
    assert_eq!(v["match"]["design"], "ember");
    let picture = PathBuf::from(v["picture"].as_str().unwrap());
    assert!(picture.starts_with(&snap), "{picture:?}");
    let png = image::open(&picture).unwrap();
    assert_eq!((png.width(), png.height()), (120, 120));
    // The run's own analysis is left as it was.
    let kept: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(run.join("observe.json")).unwrap()).unwrap();
    assert_eq!(kept["snapshot"], false);

    // Text: the timeline, then the strip.
    let out = pixoo_in(&dir)
        .args(["observe", "--from"])
        .arg(&run)
        .assert()
        .success();
    let text = String::from_utf8_lossy(&out.get_output().stdout).to_string();
    let mut lines = text.lines();
    assert_eq!(lines.next(), Some("A 3.0s · B 2.0s · A 2.5s"));
    assert!(lines.next().unwrap().ends_with("strip.png"));
}

#[test]
fn config_keeps_the_camera_and_crop_for_observe() {
    let dir = config_dir();
    for (k, val) in [
        ("observe.camera", "MacBook Pro Camera"),
        ("observe.crop", "285,150,600,550"),
    ] {
        pixoo_in(&dir)
            .args(["config", "set", k, val])
            .assert()
            .success();
    }
    let v = json_of(
        &pixoo_in(&dir)
            .args(["config", "show", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["observe"]["camera"], "MacBook Pro Camera");
    assert_eq!(v["observe"]["crop"], "285,150,600,550");
    pixoo_in(&dir)
        .args(["config", "set", "observe.camera", "0:0"])
        .assert()
        .code(2);
    pixoo_in(&dir)
        .args(["config", "unset", "observe.crop"])
        .assert()
        .success();
}

/// Every command that acts on a Divoom account, run without `--profile`,
/// stops with exit 2 before the panel, the network or the keychain, and
/// names the profiles there are. No default: the test config's lone
/// profile is never picked.
#[test]
fn an_account_command_without_a_profile_exits_2_listing_the_profiles() {
    let account_commands: &[&[&str]] = &[
        &["auth", "status"],
        &["auth", "login", "--account", "someone"],
        &["auth", "logout"],
        &["auth", "key", "--no-dialog"],
        &["publish", "@fireplace", "--title", "t", "--dry-run"],
        &["publish-design", "fireplace", "--dry-run"],
        &["publish-queue", "run", "--force"],
        &["unpublish", "1", "--force"],
        &["face", "mine"],
        &["playlist", "list"],
        &["playlist", "sync", "playlists.json"],
        &["custom", "pages"],
        &["avatar", "show"],
        &["community", "followers"],
        &["community", "following"],
        &["community", "follow", "1", "--force"],
        &["community", "like", "1", "2", "--force"],
        &["community", "like", "1", "2", "--undo", "--dry-run"],
        &["community", "unanswered"],
        &["community", "messages"],
        &["community", "posts"],
        &["community", "comments", "1"],
        &["clock", "1"],
        &["api", "Channel/GetIndex", "--cloud", "--dry-run"],
    ];
    for args in account_commands {
        let out = pixoo().args(*args).arg("--json").assert().code(2);
        let message = String::from_utf8(out.get_output().stderr.clone()).unwrap();
        assert!(message.contains("--profile"), "{args:?}: {message}");
        assert!(
            message.contains("no default profile"),
            "{args:?}: {message}"
        );
        assert!(
            message.contains(PROFILE),
            "{args:?} does not name the profiles: {message}"
        );
    }
    // An unknown name is refused the same way.
    pixoo()
        .args(["--profile", "other", "auth", "status"])
        .assert()
        .code(2)
        .stderr(predicate::str::contains(PROFILE));
}

/// Commands that touch no account run without `--profile`: they get past
/// the check (here to "no panel configured", or to their own result).
#[test]
fn device_and_offline_commands_need_no_profile() {
    for args in [
        &["info"][..],
        &["profiles", "list"],
        &["scene", "templates"],
        &["publish-queue", "list"],
        &["mcp", "--list-tools"],
        &["daemon", "status"],
        &["config", "show"],
        &["completions", "zsh"],
    ] {
        pixoo().args(args).arg("--json").assert().success();
    }
    // The GIPHY key is the machine's: `set-credential` gets past the
    // profile check to its own (an empty key on stdin).
    let out = pixoo()
        .args(["auth", "set-credential", "--stdin"])
        .write_stdin("")
        .assert()
        .code(2);
    let stderr = String::from_utf8(out.get_output().stderr.clone()).unwrap();
    assert!(
        !stderr.contains("--profile"),
        "set-credential asked for a profile: {stderr}"
    );
    // Device commands reach the panel lookup, not the profile check.
    for args in [
        &["status"][..],
        &["brightness"],
        &["clock"],
        &["api", "Channel/GetIndex"],
    ] {
        let out = pixoo().args(args).arg("--json").assert().failure();
        let stderr = String::from_utf8(out.get_output().stderr.clone()).unwrap();
        assert!(
            !stderr.contains("--profile"),
            "{args:?} asked for a profile: {stderr}"
        );
    }
}

#[test]
fn profiles_list_add_rename_remove_and_adopt() {
    let dir = config_dir();
    let list = |dir: &PathBuf| -> Vec<String> {
        let v = json_of(
            &pixoo_in(dir)
                .args(["profiles", "list", "--json"])
                .assert()
                .success(),
        );
        assert_eq!(v["schema"], "profile-list/v1");
        v["profiles"]
            .as_array()
            .unwrap()
            .iter()
            .map(|p| p["name"].as_str().unwrap().to_string())
            .collect()
    };
    assert_eq!(list(&dir), [PROFILE]);
    let v = json_of(
        &pixoo_in(&dir)
            .args(["profiles", "add", "home", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["action"], "added");
    pixoo_in(&dir)
        .args(["profiles", "add", "home"])
        .assert()
        .code(2);
    pixoo_in(&dir)
        .args(["profiles", "add", "Bad Name"])
        .assert()
        .code(2);
    assert_eq!(list(&dir), ["home", PROFILE]);
    let v = json_of(
        &pixoo_in(&dir)
            .args(["profiles", "rename", "home", "family", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["action"], "renamed");
    assert_eq!(v["from"], "home");
    assert_eq!(list(&dir), ["family", PROFILE]);
    // Removing asks; without a terminal it needs --force.
    pixoo_in(&dir)
        .args(["profiles", "remove", "family", "--json"])
        .assert()
        .code(6);
    pixoo_in(&dir)
        .args(["profiles", "remove", "family", "--force", "--json"])
        .assert()
        .success();
    assert_eq!(list(&dir), [PROFILE]);
    // `profiles adopt` reads the keychain, which a test's own HOME puts out
    // of reach; src/account.rs tests it over an in-memory keychain.
    // A profile signed in to nothing says so, by name.
    let v = json_of(
        &pixoo_as(&dir)
            .args(["auth", "status", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["profile"], PROFILE);
    assert_eq!(v["divoom_account"], Value::Null);
}

/// A post queued under one profile is not another's to post, whatever is
/// signed in, and a printed command names the profile in use.
#[test]
fn a_queued_post_goes_up_only_as_its_own_profile() {
    let dir = config_dir();
    pixoo_in(&dir)
        .args(["profiles", "add", "home"])
        .assert()
        .success();
    pixoo_as(&dir)
        .args(["publish", "@fireplace", "--title", "Hearth"])
        .args(["--queue", "--force"])
        .assert()
        .success()
        .stdout(predicate::str::contains(
            "`pixoo --profile work publish-queue run` posts it",
        ));
    let v = json_of(
        &pixoo_in(&dir)
            .args(["publish-queue", "list", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["jobs"][0]["profile"], PROFILE);
    // Nothing of home's is waiting, so it stops before its sign-in is read.
    let v = json_of(
        &pixoo_in(&dir)
            .args(["--profile", "home", "publish-queue", "run"])
            .args(["--force", "--json"])
            .assert()
            .success(),
    );
    assert_eq!(v["posted"], 0);
    assert_eq!(v["waiting_other_profiles"], json!({PROFILE: 1}));
    // Work's own run goes on to its sign-in, and has none.
    pixoo_as(&dir)
        .args(["publish-queue", "run", "--force"])
        .assert()
        .failure()
        .stderr(predicate::str::contains("nothing to post").not());
    pixoo_in(&dir)
        .args(["profiles", "remove", PROFILE, "--force"])
        .assert()
        .code(2)
        .stderr(predicate::str::contains("publish queue"));
}

/// The queue names a profile by its storage name; what is printed is the
/// name it has now, also after a rename, and a removed one is marked apart
/// from the name.
#[test]
fn the_queue_shows_a_profile_by_the_name_it_has_now() {
    let dir = config_dir();
    let run = |args: &[&str]| json_of(&pixoo_in(&dir).args(args).arg("--json").assert().success());
    run(&["profiles", "add", "home"]);
    for title in ["Hearth", "Embers"] {
        let args = ["--profile", "home", "publish", "@fireplace", "--title"];
        pixoo_in(&dir)
            .args(args)
            .args([title, "--queue", "--force"])
            .assert()
            .success();
    }
    let path = dir.join("pixoo/state/publish-queue.json");
    let queue: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    let storage = queue["jobs"][0]["profile"].as_str().unwrap().to_string();
    assert!(storage.starts_with("home."), "{storage}");
    run(&["profiles", "rename", "home", "family"]);
    // Another account under the earlier name is not shown as theirs.
    run(&["profiles", "add", "home"]);

    let whose = |v: &Value| (v["profile"].clone(), v["profile_removed"].clone());
    let v = run(&["publish-queue", "list"]);
    assert_eq!(whose(&v["jobs"][0]), (json!("family"), json!(false)));
    let other = ["--profile", "home", "publish-queue", "run", "--force"];
    let v = run(&other);
    assert_eq!(v["waiting_other_profiles"], json!({"family": 2}));
    assert_eq!(v["waiting_removed_profiles"], json!({}));
    pixoo_in(&dir)
        .args(other)
        .assert()
        .success()
        .stdout(predicate::str::contains(
            "waiting for other profiles: family 2",
        ))
        .stderr(predicate::str::contains(
            "`pixoo --profile family publish-queue run` posts 2",
        ));
    let v = run(&["publish-queue", "remove", "2"]);
    assert_eq!(whose(&v["removed"]), (json!("family"), json!(false)));

    // With the profile out of the config, the storage name, marked.
    let config = dir.join("pixoo/config.json");
    let mut cfg: Value = serde_json::from_slice(&std::fs::read(&config).unwrap()).unwrap();
    cfg["profiles"].as_object_mut().unwrap().remove("family");
    std::fs::write(&config, cfg.to_string()).unwrap();
    let v = run(&["publish-queue", "list"]);
    assert_eq!(whose(&v["jobs"][0]), (json!(storage), json!(true)));
    let v = run(&other);
    assert_eq!(v["waiting_other_profiles"], json!({}));
    assert_eq!(v["waiting_removed_profiles"], json!({storage.as_str(): 1}));
    pixoo_in(&dir)
        .args(["publish-queue", "list"])
        .assert()
        .success()
        .stdout(predicate::str::contains(format!("{storage} (removed)")));

    // What `files` counts is said before the question, which nobody is here
    // to answer.
    pixoo_in(&dir)
        .args(["profiles", "leftovers", "--remove", &storage, "--force"])
        .assert()
        .success()
        .stderr(predicate::str::contains(
            "counts 1 post(s) waiting in the publish queue (job 1)",
        ));
    let v = run(&["publish-queue", "list"]);
    assert_eq!(v["jobs"], json!([]));
}

/// The README's "A lost config": a post queued under the profile of the lost
/// one is warned of when it is queued again, also with `--quiet`, and is the profile's again once its storage name is put
/// back. That is so for a profile that was added and for one that had adopted
/// the sign-in from before profiles. `adopt` reads the keychain, so the test
/// marks that one as `adopt` does; `account.rs` runs `adopt` itself.
#[test]
fn a_lost_configs_queued_post_is_put_back_by_its_storage_name() {
    for legacy in [None, Some("divoom-session")] {
        let dir = config_dir();
        let run =
            |args: &[&str]| json_of(&pixoo_in(&dir).args(args).arg("--json").assert().success());
        let config = dir.join("pixoo/config.json");
        let make = || {
            run(&["profiles", "add", "home"]);
            if let Some(legacy) = legacy {
                let text = std::fs::read(&config).unwrap();
                let mut cfg: Value = serde_json::from_slice(&text).unwrap();
                cfg["profiles"]["home"]["legacy_credential"] = legacy.into();
                std::fs::write(&config, cfg.to_string()).unwrap();
            }
        };
        let home = ["--profile", "home"];
        let post = ["publish", "@fireplace", "--title", "Hearth", "--queue"];
        let warning = "warning: the same drawing waits in the queue already (job 1)";
        make();
        let v = run(&[&home[..], &post, &["--force"]].concat());
        assert_eq!(v["waiting_for_no_profile"], json!([]));
        std::fs::remove_file(&config).unwrap();

        make();
        // With nobody to ask it ends there, before anything is looked for.
        pixoo_in(&dir)
            .args(home)
            .args(post)
            .assert()
            .code(6)
            .stderr(predicate::str::contains(warning).not());
        // `--again` queues it without a look.
        let out = pixoo_in(&dir)
            .args(home)
            .args(post)
            .args(["--again", "--force", "--json"])
            .assert()
            .success()
            .stderr(predicate::str::contains("warning").not());
        let v = json_of(&out);
        assert_eq!(v["waiting_for_no_profile"], json!([]));
        run(&["publish-queue", "remove", &v["job"].to_string()]);
        let out = pixoo_in(&dir)
            .args(home)
            .args(post)
            .args(["--force", "--quiet", "--json"])
            .assert()
            .success()
            .stderr(predicate::str::contains(warning));
        let v = json_of(&out);
        assert_eq!(v["waiting_for_no_profile"], json!([1]));
        run(&["publish-queue", "remove", &v["job"].to_string()]);

        let v = run(&["profiles", "leftovers"]);
        let storage = v["leftovers"][0]["storage_name"].clone();
        let mut cfg: Value = serde_json::from_slice(&std::fs::read(&config).unwrap()).unwrap();
        let kept = &cfg["profiles"]["home"]["legacy_credential"];
        assert_eq!(kept.as_str(), legacy, "{cfg}");
        cfg["profiles"]["home"]["storage_name"] = storage;
        std::fs::write(&config, cfg.to_string()).unwrap();
        let v = run(&["publish-queue", "list"]);
        assert_eq!(v["jobs"][0]["profile"], "home");
        assert_eq!(v["jobs"][0]["profile_removed"], false);
        assert_eq!(run(&["profiles", "leftovers"])["leftovers"], json!([]));
    }
}

/// A post queued before profiles is never skipped quietly: with the
/// earlier sign-in adopted by no profile, a run refuses before anything
/// else, whatever flags it has; with it adopted by another profile, the run
/// goes on and says whose those are.
#[test]
fn a_run_refuses_posts_queued_before_profiles_until_one_adopts_them() {
    let dir = config_dir();
    for title in ["Earlier", "Later"] {
        pixoo_as(&dir)
            .args(["publish", "@fireplace", "--title", title])
            .args(["--queue", "--force"])
            .assert()
            .success();
    }
    let path = dir.join("pixoo/state/publish-queue.json");
    let queue = || -> Value { serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap() };
    // As 0.1.x wrote it.
    let mut q = queue();
    q["jobs"][0].as_object_mut().unwrap().remove("profile");
    std::fs::write(&path, q.to_string()).unwrap();
    let before = queue();

    for extra in [&[][..], &["--quiet"], &["--json"], &["--linger", "1m"]] {
        let out = pixoo_as(&dir)
            .args(["publish-queue", "run", "--force"])
            .args(extra)
            .assert()
            .code(2);
        let err = String::from_utf8(out.get_output().stderr.clone()).unwrap();
        for want in [
            "1 job(s)",
            "pixoo profiles adopt <NAME>",
            "publish-queue remove <id>",
        ] {
            assert!(err.contains(want), "{extra:?}: {err}");
        }
        assert_eq!(queue(), before, "{extra:?}");
        if extra.contains(&"--json") {
            let e = json_of(&out);
            assert_eq!(e["error"]["reason"], "queued_before_profiles", "{e}");
        }
    }

    // The list shows it, as having no profile, with and without the flag.
    for mut c in [pixoo_in(&dir), pixoo_as(&dir)] {
        let v = json_of(
            &c.args(["publish-queue", "list", "--json"])
                .assert()
                .success(),
        );
        assert_eq!(v["jobs"].as_array().unwrap().len(), 2);
        assert_eq!(v["jobs"][0]["profile"], Value::Null);
        assert_eq!(v["jobs"][1]["profile"], PROFILE);
    }
    pixoo_as(&dir)
        .args(["publish-queue", "list"])
        .assert()
        .success()
        .stdout(
            predicate::str::contains("(none)")
                .and(predicate::str::contains("1 with no profile"))
                .and(predicate::str::contains("Earlier")),
        );

    // Adopted by another profile: home has nothing to post and runs to its
    // end; the note goes with --quiet.
    let config = dir.join("pixoo/config.json");
    let mut cfg: Value = serde_json::from_slice(&std::fs::read(&config).unwrap()).unwrap();
    cfg["profiles"]["studio"] = json!({"legacy_credential": "divoom-session"});
    cfg["profiles"]["home"] = json!({});
    std::fs::write(&config, cfg.to_string()).unwrap();
    let run = |profile: &str| {
        let mut c = pixoo_in(&dir);
        c.args(["--profile", profile, "publish-queue", "run", "--force"]);
        c
    };
    let out = run("home").arg("--json").assert().success();
    assert_eq!(json_of(&out)["posted"], 0);
    assert_eq!(
        json_of(&out)["waiting_other_profiles"],
        json!({"studio": 1, PROFILE: 1})
    );
    out.stderr(
        predicate::str::contains(
            "note: 1 job(s) wait for profile `studio` (1 queued before profiles)",
        )
        .and(predicate::str::contains(
            "`pixoo --profile work publish-queue run` posts 1",
        )),
    );
    run("home")
        .assert()
        .success()
        .stdout(predicate::str::contains(
            "nothing to post; waiting for other profiles: studio 1, work 1",
        ));
    // --quiet drops the notes; the document still says what is left.
    let out = run("home").args(["--quiet", "--json"]).assert().success();
    assert_eq!(
        json_of(&out)["waiting_other_profiles"],
        json!({"studio": 1, PROFILE: 1})
    );
    out.stderr(predicate::str::is_empty());
    // Work goes on to its own post (and has no sign-in here).
    run(PROFILE)
        .assert()
        .failure()
        .stderr(predicate::str::contains("queued under; nothing").not());
    assert_eq!(queue(), before);
}

/// While a command runs as a profile, that profile is not removed under it.
/// It can be renamed, which moves nothing the command uses.
#[test]
fn a_profile_is_not_removed_under_a_running_command() {
    use std::io::{BufRead, Write};
    let dir = config_dir();
    // Waits for its password on stdin, then finds it empty and stops, so
    // nothing is sent. Its lock file says it has started.
    let mut running = std::process::Command::new(assert_cmd::cargo::cargo_bin("pixoo"))
        .env("XDG_CONFIG_HOME", &dir)
        .env("HOME", &dir)
        .env("PIXOO_KEYCHAIN_SERVICE", "piekstra.pixoo.hermetic-tests")
        .args(["--profile", PROFILE, "auth", "login"])
        .args(["--account", "someone", "--stdin"])
        .stdin(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .unwrap();
    let lock = dir.join("pixoo/state/profiles-in-use/work.lock");
    let held = || std::fs::File::open(&lock).is_ok_and(|f| f.try_lock().is_err());
    for _ in 0..200 {
        if held() {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(50));
    }
    assert!(held(), "the command never held its profile");
    let remove = |name: &str| {
        let mut c = pixoo_in(&dir);
        c.args(["profiles", "remove", name, "--force"]);
        c
    };
    remove(PROFILE)
        .assert()
        .code(2)
        .stderr(predicate::str::contains("running as profile `work`"));
    pixoo_in(&dir)
        .args(["profiles", "rename", PROFILE, "studio"])
        .assert()
        .success();
    remove("studio")
        .assert()
        .code(2)
        .stderr(predicate::str::contains("running as profile `studio`"));
    running.stdin.take().unwrap().write_all(b"\n").unwrap();
    assert_eq!(running.wait().unwrap().code(), Some(2));
    let mut line = String::new();
    std::io::BufReader::new(running.stderr.take().unwrap())
        .read_line(&mut line)
        .unwrap();
    assert!(line.contains("password"), "{line}");
}

/// A run cut off mid-upload leaves its post for a person to look up, also
/// when nothing else of the profile's waits.
#[test]
fn a_run_with_nothing_to_post_still_marks_one_cut_off() {
    let dir = config_dir();
    pixoo_as(&dir)
        .args(["publish", "@fireplace", "--title", "Hearth"])
        .args(["--queue", "--force"])
        .assert()
        .success();
    let path = dir.join("pixoo/state/publish-queue.json");
    let mut q: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert_eq!(q["version"], 2);
    q["jobs"][0]["state"] = json!("sending");
    std::fs::write(&path, q.to_string()).unwrap();
    let v = json_of(
        &pixoo_as(&dir)
            .args(["publish-queue", "run", "--force", "--json"])
            .assert()
            .success(),
    );
    assert_eq!((&v["posted"], &v["needs_a_look"]), (&json!(0), &json!(1)));
    // So it can now be put back in line.
    pixoo_in(&dir)
        .args(["publish-queue", "retry", "1"])
        .assert()
        .success();
}

/// Sign-ins are kept once per user, so a command under another `--config`
/// does not remove one the default config's profile uses; without `--config`, or naming the default,
/// nothing is refused for that.
#[test]
fn another_config_does_not_remove_a_shared_sign_in() {
    use pk_cli_auth::vault::{MemoryKeys, Vault};
    let dir = config_dir();
    // The vault file of work's sign-in, sealed with a key only this test has.
    let vault_dir = dir.join(".config/pixoo/vault");
    Vault::new(MemoryKeys::new(), &vault_dir)
        .put("work/session", &pk_cli_secrets::Secret::new("{}"))
        .unwrap();
    let files = || -> Vec<_> {
        let mut names: Vec<_> = std::fs::read_dir(&vault_dir)
            .unwrap()
            .map(|f| f.unwrap().file_name())
            .filter(|n| n.to_string_lossy().ends_with(".pkv"))
            .collect();
        names.sort();
        names
    };
    let kept = files();
    assert_eq!(kept.len(), 1);
    let other = dir.join("other/config.json");
    std::fs::create_dir_all(other.parent().unwrap()).unwrap();
    let config = r#"{"profiles": {"work": {}}}"#;
    std::fs::write(&other, config).unwrap();
    for args in [
        &["profiles", "remove", "work", "--force"][..],
        &["--profile", "work", "auth", "logout"],
        &["--profile", "work", "auth", "logout", "--forget"],
    ] {
        pixoo_in(&dir)
            .arg("--config")
            .arg(&other)
            .args(args)
            .assert()
            .code(2)
            .stderr(predicate::str::contains("every config on this computer"));
    }
    assert_eq!(std::fs::read_to_string(&other).unwrap(), config);
    assert_eq!(files(), kept);
    // The default config, also by name, is not stopped by this.
    for named in [false, true] {
        let mut c = pixoo_as(&dir);
        if named {
            c.arg("--config").arg(dir.join("pixoo/config.json"));
        }
        let out = c.args(["auth", "logout"]).assert();
        let err = String::from_utf8_lossy(&out.get_output().stderr).to_string();
        assert!(!err.contains("every config"), "{err}");
    }
}

/// Right after an upgrade there is no profile: the error names both ways to
/// a first one.
#[test]
fn with_no_profile_the_error_names_add_and_adopt() {
    let dir = config_dir();
    std::fs::write(dir.join("pixoo/config.json"), "{}").unwrap();
    pixoo_in(&dir)
        .args(["community", "like", "1", "2"])
        .assert()
        .code(2)
        .stderr(
            predicate::str::contains("pixoo profiles add <NAME>")
                .and(predicate::str::contains("pixoo profiles adopt <NAME>")),
        );
}

/// `profiles add` says when this computer posted before profiles, since the
/// new profile does not have that sign-in; only for the first one, and from
/// files alone.
#[test]
fn the_first_profile_added_after_earlier_posts_names_adopt() {
    let dir = config_dir();
    std::fs::write(dir.join("pixoo/config.json"), "{}").unwrap();
    std::fs::create_dir_all(dir.join("pixoo/state")).unwrap();
    std::fs::write(dir.join("pixoo/state/publish-queue.json"), "{}").unwrap();
    let add = |name: &str| {
        pixoo_in(&dir)
            .args(["profiles", "add", name])
            .assert()
            .success()
    };
    add("home").stderr(predicate::str::contains("profiles adopt"));
    add("work").stderr(predicate::str::contains("profiles adopt").not());
    let kept: Vec<_> = std::fs::read_dir(dir.join("pixoo"))
        .unwrap()
        .map(|e| e.unwrap().file_name().into_string().unwrap())
        .filter(|n| n.contains("pre-profiles"))
        .collect();
    assert!(kept.is_empty(), "{kept:?}");
}

/// The shell blocks of the CHANGELOG's rollback steps, in order: setting
/// 0.2.0's files aside, and putting them back.
fn rollback_blocks() -> Vec<String> {
    let text = include_str!("../CHANGELOG.md");
    let start = text.find("### Rolling back to 0.1.x").unwrap();
    let end = start + text[start..].find("\n## ").unwrap();
    let blocks: Vec<String> = text[start..end]
        .split("```sh\n")
        .skip(1)
        .map(|b| b.split("```").next().unwrap().to_string())
        .collect();
    assert_eq!(blocks.len(), 2);
    blocks
}

/// Every file under `dir` with its contents, and every directory.
fn tree(dir: &std::path::Path) -> Vec<(PathBuf, Option<Vec<u8>>)> {
    let mut all = Vec::new();
    for e in std::fs::read_dir(dir).unwrap() {
        let p = e.unwrap().path();
        if p.is_dir() {
            all.push((p.clone(), None));
            all.extend(tree(&p));
        } else {
            let data = std::fs::read(&p).unwrap();
            all.push((p, Some(data)));
        }
    }
    all.sort();
    all
}

/// The documented rollback and way back, each run twice, give back 0.2.0's
/// profiles, queued posts and their drawings, whether or not 0.1.x saved a
/// config, queued posts of its own, or there was a queue at all.
#[cfg(unix)]
#[test]
fn the_documented_rollback_and_way_back_are_safe_to_run_twice() {
    let [aside, back] = &rollback_blocks()[..] else {
        unreachable!()
    };
    for (queued, old_saves, old_queues) in [
        (true, true, true),
        (true, false, false),
        (false, true, true),
        (false, false, false),
    ] {
        let case = format!("queued {queued}, old saves {old_saves}, old queues {old_queues}");
        let home = config_dir();
        let dir = home.join(".config/pixoo");
        std::fs::create_dir_all(dir.join("state")).unwrap();
        // Nothing of this process's environment, so no block can reach an
        // installed pixoo or the real config.
        let sh = |block: &str| {
            let out = std::process::Command::new("/bin/sh")
                .env_clear()
                .env("PATH", "/usr/bin:/bin")
                .env("HOME", &home)
                .args(["-c", block])
                .output()
                .unwrap();
            let err = String::from_utf8_lossy(&out.stderr).to_string();
            (out.status.success(), err)
        };
        let new = |args: &[&str]| {
            Command::cargo_bin("pixoo")
                .unwrap()
                .env_clear()
                .env("PATH", "/usr/bin:/bin")
                .env("HOME", &home)
                .env("PIXOO_KEYCHAIN_SERVICE", "piekstra.pixoo.hermetic-tests")
                .args(args)
                .assert()
                .success()
        };
        let twice = |block: &str| {
            let (ok, err) = sh(block);
            assert!(ok, "{case}: {err}");
            let after = tree(&dir);
            let (ok, err) = sh(block);
            assert!(!ok, "{case}: the second run did not stop");
            assert_eq!(tree(&dir), after, "{case}: {err}");
        };

        for name in ["work", "home"] {
            new(&["profiles", "add", name]);
        }
        new(&["config", "set", "device", "192.0.2.10"]);
        if queued {
            new(&[
                "--profile",
                "home",
                "publish",
                "@fireplace",
                "--title",
                "Hearth",
                "--queue",
                "--force",
            ]);
        }
        let drawing = dir.join("state/publish-queue/1.bin");
        let config = std::fs::read(dir.join("config.json")).unwrap();
        let queue = std::fs::read(dir.join("state/publish-queue.json")).ok();
        let first = std::fs::read(&drawing).ok();
        assert_eq!(first.is_some(), queued);

        twice(aside);
        assert!(!dir.join("state/publish-queue.json").exists(), "{case}");
        // As 0.1.x leaves them: no profiles, and a job 1 of its own.
        let old_config = r#"{"device": "192.0.2.11"}"#;
        if old_saves {
            std::fs::write(dir.join("config.json"), old_config).unwrap();
        }
        if old_queues {
            std::fs::create_dir_all(drawing.parent().unwrap()).unwrap();
            std::fs::write(&drawing, b"another drawing").unwrap();
            std::fs::write(
                dir.join("state/publish-queue.json"),
                r#"{"version": 1, "next_id": 1, "pace": {}, "jobs": []}"#,
            )
            .unwrap();
        }
        twice(back);

        assert_eq!(std::fs::read(dir.join("config.json")).unwrap(), config);
        assert_eq!(
            std::fs::read(dir.join("state/publish-queue.json")).ok(),
            queue,
            "{case}"
        );
        assert_eq!(std::fs::read(&drawing).ok(), first, "{case}");
        // 0.1.x's own files are kept, and only those.
        assert_eq!(
            std::fs::read_to_string(dir.join("saved-0.1/config.json")).ok(),
            old_saves.then(|| old_config.to_string()),
            "{case}"
        );
        assert_eq!(
            dir.join("saved-0.1/publish-queue/1.bin").exists(),
            old_queues,
            "{case}"
        );
        let v = json_of(&new(&["profiles", "list", "--json"]));
        assert_eq!(v["profiles"].as_array().unwrap().len(), 2, "{case}");
        let v = json_of(&new(&["publish-queue", "list", "--json"]));
        assert_eq!(v["jobs"].as_array().unwrap().len(), usize::from(queued));
    }
}
