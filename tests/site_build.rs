//! The deployable site: `site/build.sh` puts every file the page loads into
//! its output, so the published site cannot reference one that was left out
//! (a module, a stylesheet, or a JSON file such as playlists.json).

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};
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
    // The tests run in parallel in one process, and macOS's clock counts whole
    // microseconds: the counter keeps two builds in the same one apart.
    static BUILDS: AtomicUsize = AtomicUsize::new(0);
    let n = BUILDS.fetch_add(1, Ordering::Relaxed);
    let out = std::env::temp_dir().join(format!("pixoo-site-{}-{nanos}-{n}", std::process::id()));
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

/// The string literals in `text` right after `marker` (`from`, `src=`...),
/// spaces between, in any of JavaScript's quotes; a template literal only
/// when nothing is filled into it.
fn quoted_after(text: &str, marker: &str) -> Vec<String> {
    text.match_indices(marker)
        .filter_map(|(i, _)| {
            let rest = text[i + marker.len()..].trim_start();
            let quote = rest
                .chars()
                .next()
                .filter(|c| matches!(c, '\'' | '"' | '`'))?;
            let body = &rest[1..];
            let lit = &body[..body.find(quote)?];
            (!(quote == '`' && lit.contains("${"))).then(|| lit.to_string())
        })
        .collect()
}

fn is_local(path: &str) -> bool {
    !path.is_empty()
        && !path.contains("://")
        && !path.starts_with('#')
        && !path.starts_with("data:")
        && !path.starts_with("mailto:")
}

/// `path` as a file of the site: from `base` (a directory of the site,
/// "" for its top), `./` and `../` worked out.
fn site_path(base: &str, path: &str) -> String {
    let mut parts: Vec<&str> = if path.starts_with('/') {
        Vec::new()
    } else {
        base.split('/').filter(|p| !p.is_empty()).collect()
    };
    for part in path.split('/') {
        match part {
            "" | "." => {}
            ".." => {
                parts.pop();
            }
            p => parts.push(p),
        }
    }
    parts.join("/")
}

/// Every JavaScript file under `dir`, as a path within it.
fn scripts(dir: &Path, within: &str, out: &mut Vec<String>) {
    for e in std::fs::read_dir(dir).unwrap() {
        let path = e.unwrap().path();
        let name = path.file_name().unwrap().to_string_lossy().into_owned();
        let here = site_path(within, &name);
        if path.is_dir() {
            scripts(&path, &here, out);
        } else if name.ends_with(".js") {
            out.push(here);
        }
    }
}

#[test]
fn the_built_site_has_every_file_it_loads() {
    let out = build();
    let dir = &out.0;
    let mut wanted = BTreeSet::new();

    let html = std::fs::read_to_string(dir.join("index.html")).unwrap();
    for marker in ["src=", "href="] {
        for path in quoted_after(&html, marker) {
            if is_local(&path) {
                wanted.insert(site_path("", &path));
            }
        }
    }

    let mut js_files = Vec::new();
    scripts(dir, "", &mut js_files);
    assert!(!js_files.is_empty(), "no scripts in the built site");
    for script in &js_files {
        let js = std::fs::read_to_string(dir.join(script)).unwrap();
        let module_dir = script.rsplit_once('/').map_or("", |(d, _)| d);
        // A module's imports are found from the module; what it fetches,
        // from the page.
        for (marker, base) in [
            ("from", module_dir),
            ("import", module_dir),
            ("import(", module_dir),
            ("fetch(", ""),
            ("load(", ""),
            ("from:", ""),
        ] {
            for path in quoted_after(&js, marker) {
                if is_local(&path) && (path.ends_with(".js") || path.ends_with(".json")) {
                    wanted.insert(site_path(base, &path));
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
            "found no reference to {file}: the site no longer loads it, or loads it in a way \
             this test does not recognise; update the test to match"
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
fn the_scan_finds_a_file_in_any_quotes_and_from_any_directory() {
    let js = "import a from \"./a.js\";\nimport { b } from'../b.js';\nimport './c.js';\n\
              fetch(`d.json`); fetch(`${x}.json`); load( 'e.json' ); x.fromHash('f');";
    assert_eq!(quoted_after(js, "from"), ["./a.js", "../b.js"]);
    assert_eq!(quoted_after(js, "import"), ["./c.js"]);
    assert_eq!(quoted_after(js, "fetch("), ["d.json"]);
    assert_eq!(quoted_after(js, "load("), ["e.json"]);
    assert_eq!(site_path("lib/x", "../b.js"), "lib/b.js");
    assert_eq!(site_path("lib", "./a.js"), "lib/a.js");
    assert_eq!(site_path("lib", "/top.json"), "top.json");
}

#[test]
fn the_built_site_carries_the_library_playlists_unchanged() {
    let out = build();
    let built = std::fs::read(out.0.join("playlists.json")).unwrap();
    let source = std::fs::read(root().join("designs/playlists.json")).unwrap();
    assert_eq!(built, source);
}
