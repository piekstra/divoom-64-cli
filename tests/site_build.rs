//! The deployable site: `site/build.sh` puts every file the page loads into
//! its output, so the published site cannot reference one that was left out
//! (a module, a stylesheet, or a JSON file such as playlists.json).

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
}

struct Out(PathBuf);

impl Drop for Out {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn build() -> Out {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let out = std::env::temp_dir().join(format!("pixoo-site-{}-{nanos}", std::process::id()));
    let status = Command::new("sh")
        .arg(root().join("site/build.sh"))
        .arg(&out)
        .output()
        .expect("run site/build.sh");
    assert!(
        status.status.success(),
        "site/build.sh failed: {}",
        String::from_utf8_lossy(&status.stderr)
    );
    Out(out)
}

/// The quoted strings in `text` that follow `marker` (`from '`, `src="`...).
fn quoted_after(text: &str, marker: &str) -> Vec<String> {
    let quote = marker.chars().last().unwrap();
    text.match_indices(marker)
        .filter_map(|(i, _)| {
            let rest = &text[i + marker.len()..];
            rest.find(quote).map(|end| rest[..end].to_string())
        })
        .collect()
}

fn is_local(path: &str) -> bool {
    !path.is_empty()
        && !path.contains("://")
        && !path.starts_with('#')
        && !path.starts_with("data:")
}

#[test]
fn the_built_site_has_every_file_it_loads() {
    let out = build();
    let dir = &out.0;
    let mut wanted = BTreeSet::new();

    let html = std::fs::read_to_string(dir.join("index.html")).unwrap();
    for marker in ["src=\"", "href=\""] {
        for path in quoted_after(&html, marker) {
            if is_local(&path) && !path.starts_with("mailto:") {
                wanted.insert(path);
            }
        }
    }

    let scripts: Vec<PathBuf> = std::fs::read_dir(dir)
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|x| x == "js"))
        .collect();
    assert!(!scripts.is_empty(), "no scripts in the built site");
    for script in &scripts {
        let js = std::fs::read_to_string(script).unwrap();
        for marker in ["from '", "fetch('", "load('", "from: '"] {
            for path in quoted_after(&js, marker) {
                if is_local(&path) && (path.ends_with(".js") || path.ends_with(".json")) {
                    wanted.insert(path.trim_start_matches("./").to_string());
                }
            }
        }
    }

    for file in [
        "playlists.json",
        "soundtracks.json",
        "tunes.json",
        "catalogue.json",
        "playlists.js",
        "timeline.js",
    ] {
        assert!(
            wanted.contains(file),
            "the site no longer loads {file}; update this test"
        );
    }
    let missing: Vec<&String> = wanted
        .iter()
        .filter(|p| !Path::new(dir).join(p).is_file())
        .collect();
    assert!(
        missing.is_empty(),
        "the built site loads files it does not have: {missing:?}"
    );

    // Tools for working on the site stay out of it.
    for gone in ["build.sh", "TUNES.md", "dev"] {
        assert!(!dir.join(gone).exists(), "{gone} is in the built site");
    }
}

#[test]
fn the_built_site_carries_the_library_playlists_unchanged() {
    let out = build();
    let built = std::fs::read(out.0.join("playlists.json")).unwrap();
    let source = std::fs::read(root().join("designs/playlists.json")).unwrap();
    assert_eq!(built, source);
}
