//! The Claude Desktop extension manifest against the binary it packages, so a
//! release cannot ship a manifest naming a tool or version the binary lacks.

use std::process::Command;

use serde_json::Value;

fn manifest() -> Value {
    let path = format!(
        "{}/packaging/mcpb/manifest.json",
        env!("CARGO_MANIFEST_DIR")
    );
    serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap()
}

#[test]
fn the_manifest_version_is_the_crate_version() {
    assert_eq!(manifest()["version"], env!("CARGO_PKG_VERSION"));
    assert_eq!(manifest()["license"], "AGPL-3.0-only");
}

#[test]
fn the_manifest_lists_exactly_the_binarys_tools() {
    let home = tempfile::tempdir().unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_pixoo"))
        .env("HOME", home.path())
        .env("XDG_CONFIG_HOME", home.path())
        .args(["mcp", "--list-tools"])
        .env("PIXOO_KEYCHAIN_SERVICE", "piekstra.pixoo.hermetic-tests")
        .output()
        .unwrap();
    assert!(out.status.success());
    let listed: Value = serde_json::from_slice(&out.stdout).unwrap();
    let tools = listed
        .as_array()
        .cloned()
        .or_else(|| listed["tools"].as_array().cloned())
        .unwrap();
    let mut from_binary: Vec<String> = tools
        .iter()
        .map(|t| t["name"].as_str().unwrap().to_string())
        .collect();
    let mut from_manifest: Vec<String> = manifest()["tools"]
        .as_array()
        .unwrap()
        .iter()
        .map(|t| t["name"].as_str().unwrap().to_string())
        .collect();
    from_binary.sort();
    from_manifest.sort();
    assert_eq!(from_binary, from_manifest);
}

/// AGENTS.md names the cli-common tag; a pin bump that forgets it leaves
/// agents reading the wrong spec.
#[test]
fn agents_md_names_the_pinned_cli_common_tag() {
    let root = env!("CARGO_MANIFEST_DIR");
    let cargo = std::fs::read_to_string(format!("{root}/Cargo.toml")).unwrap();
    let tag = cargo
        .lines()
        .find(|l| l.starts_with("pk-cli-core"))
        .and_then(|l| l.split("tag = \"").nth(1))
        .and_then(|rest| rest.split('"').next())
        .expect("pk-cli-core is pinned to a tag");
    let agents = std::fs::read_to_string(format!("{root}/AGENTS.md")).unwrap();
    assert!(
        agents.contains(&format!("**{tag}**")),
        "AGENTS.md does not name {tag}"
    );
}
