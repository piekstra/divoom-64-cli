//! The repository carries no personal data. This walks every tracked file
//! (`git ls-files`) and looks for shapes, not a list of real values: LAN
//! addresses, hardware addresses, e-mail addresses, and long digit runs such
//! as device ids. Documentation addresses (RFC 5737) and the fixtures'
//! dummy ids are the only ones allowed.

use std::process::Command;

fn tracked_files() -> Vec<String> {
    let out = Command::new("git")
        // Tracked files plus new ones not yet added, so a check before the
        // first commit is not vacuous.
        .args([
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
        ])
        .current_dir(env!("CARGO_MANIFEST_DIR"))
        .output()
        .expect("git");
    String::from_utf8(out.stdout)
        .unwrap()
        .split('\0')
        .filter(|s| !s.is_empty())
        .map(str::to_string)
        .collect()
}

/// Runs of characters satisfying `pred`, with their text.
fn runs(text: &str, pred: impl Fn(char) -> bool) -> Vec<&str> {
    let mut out = Vec::new();
    let mut start = None;
    for (i, c) in text.char_indices() {
        match (pred(c), start) {
            (true, None) => start = Some(i),
            (false, Some(s)) => {
                out.push(&text[s..i]);
                start = None;
            }
            _ => {}
        }
    }
    if let Some(s) = start {
        out.push(&text[s..]);
    }
    out
}

fn ipv4_problem(tok: &str) -> Option<String> {
    let parts: Vec<&str> = tok.split('.').collect();
    if parts.len() != 4 || parts.iter().any(|p| p.is_empty() || p.len() > 3) {
        return None;
    }
    let n: Vec<u32> = parts.iter().filter_map(|p| p.parse().ok()).collect();
    if n.len() != 4 || n.iter().any(|x| *x > 255) {
        return None;
    }
    let documentation = matches!(
        (n[0], n[1], n[2]),
        (192, 0, 2) | (198, 51, 100) | (203, 0, 113)
    );
    let local = n[0] == 127 || n == [0, 0, 0, 0];
    let private =
        n[0] == 10 || (n[0] == 172 && (16..32).contains(&n[1])) || (n[0] == 192 && n[1] == 168);
    (private && !documentation && !local).then(|| format!("LAN address {tok} (use 192.0.2.x)"))
}

fn scan(path: &str, text: &str) -> Vec<String> {
    let mut found = Vec::new();
    for tok in runs(text, |c| c.is_ascii_digit() || c == '.') {
        if let Some(p) = ipv4_problem(tok.trim_matches('.')) {
            found.push(p);
        }
    }
    for tok in runs(text, |c| c.is_ascii_hexdigit() || c == ':') {
        let hex: String = tok.chars().filter(|c| *c != ':').collect();
        let colon_mac = tok.split(':').count() == 6 && tok.split(':').all(|p| p.len() == 2);
        let bare_mac = tok.len() == 12
            && hex.chars().any(|c| c.is_ascii_digit())
            && hex.chars().any(|c| c.is_ascii_alphabetic());
        if (colon_mac || bare_mac) && !hex.starts_with("0000000000") {
            found.push(format!("hardware address {tok}"));
        }
    }
    // Whole alphanumeric words only, so digits inside a commit hash do not count.
    for tok in runs(text, |c| c.is_ascii_alphanumeric())
        .into_iter()
        .filter(|t| t.chars().all(|c| c.is_ascii_digit()))
    {
        // Device ids and phone numbers are long digit runs. Fixture ids are 1000000NN.
        let dummy = tok.starts_with("1000000") || tok.starts_with("0000000000");
        if tok.len() >= 9 && !dummy && !path.ends_with("Cargo.lock") {
            found.push(format!("digit run {tok}"));
        }
    }
    for tok in runs(text, |c| c.is_ascii_alphanumeric() || "@._+-".contains(c)) {
        if let Some((user, domain)) = tok.split_once('@') {
            let domain = domain.trim_end_matches('.');
            let tld_is_word = domain
                .rsplit('.')
                .next()
                .is_some_and(|t| t.len() >= 2 && t.chars().all(|c| c.is_ascii_alphabetic()));
            let ok = user.is_empty()
                || !domain.contains('.')
                || !tld_is_word
                || domain.ends_with("example.com")
                || domain.ends_with("example.org")
                || domain.ends_with("users.noreply.github.com");
            if !ok {
                found.push(format!("e-mail address {tok}"));
            }
        }
    }
    found
}

#[test]
fn tracked_files_carry_no_personal_data() {
    let mut problems = Vec::new();
    for path in tracked_files() {
        let full = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join(&path);
        let Ok(text) = std::fs::read_to_string(&full) else {
            continue;
        };
        for p in scan(&path, &text) {
            problems.push(format!("{path}: {p}"));
        }
    }
    assert!(
        problems.is_empty(),
        "personal-looking values in tracked files:\n{}",
        problems.join("\n")
    );
}

#[test]
fn the_scanner_catches_each_shape() {
    let lan = format!("{}.{}.{}.{}", 192, 168, 1, 23);
    let mac = format!("{}{}", "a1b2c3", "d4e5f6");
    let id = format!("{}{}", 5551, 23456);
    let mail = format!("{}@{}", "someone", "mail.test");
    for (text, want) in [
        (lan, "LAN"),
        (mac, "hardware"),
        (id, "digit run"),
        (mail, "e-mail"),
    ] {
        let found = scan("x.md", &text);
        assert!(found.iter().any(|f| f.contains(want)), "{text}: {found:?}");
    }
    for clean in [
        "192.0.2.10",
        "127.0.0.1",
        "000000000001",
        "100000001",
        "noreply@example.com",
        "@anthropic-ai/mcpb@2.1.2",
        "checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
    ] {
        assert!(
            scan("x.md", clean).is_empty(),
            "{clean}: {:?}",
            scan("x.md", clean)
        );
    }
}
