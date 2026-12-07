//! Sending a command to the panel.
//!
//! On macOS 15 and later, Local Network privacy can refuse a LAN connection
//! from a binary the user has not approved (the connect fails with
//! EHOSTUNREACH, "No route to host"), while Apple's own `/usr/bin/curl` is
//! allowed. In `auto` mode the CLI tries its own HTTP client first and,
//! on that specific failure, sends through curl for the rest of the run.

use std::cell::Cell;
use std::io::Write;
use std::process::{Command, Stdio};
use std::time::Duration;

use pk_cli_core::CliError;
use serde_json::Value;

#[derive(
    Debug,
    Clone,
    Copy,
    PartialEq,
    Eq,
    Default,
    serde::Serialize,
    serde::Deserialize,
    clap::ValueEnum,
)]
#[serde(rename_all = "snake_case")]
pub enum TransportMode {
    /// The built-in client, falling back to curl when macOS blocks it.
    #[default]
    Auto,
    /// The built-in client only.
    Native,
    /// Always /usr/bin/curl.
    Curl,
}

pub struct Transport {
    mode: TransportMode,
    client: reqwest::blocking::Client,
    /// Set once the built-in client was refused this run.
    fell_back: Cell<bool>,
}

const CURL: &str = "/usr/bin/curl";

fn blocked_by_os(e: &reqwest::Error) -> bool {
    let mut src: Option<&(dyn std::error::Error + 'static)> = Some(e);
    while let Some(s) = src {
        if let Some(io) = s.downcast_ref::<std::io::Error>() {
            // EHOSTUNREACH on macOS (65) and Linux (113).
            if matches!(io.raw_os_error(), Some(65) | Some(113)) {
                return true;
            }
        }
        src = s.source();
    }
    let text = format!("{e:?}");
    text.contains("os error 65") || text.contains("No route to host")
}

impl Transport {
    pub fn new(mode: TransportMode) -> Result<Self, CliError> {
        let client = reqwest::blocking::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .no_proxy()
            .build()
            .map_err(|e| CliError::Other(format!("building the HTTP client: {e}")))?;
        Ok(Self {
            mode,
            client,
            fell_back: Cell::new(false),
        })
    }

    pub fn active(&self) -> &'static str {
        match (self.mode, self.fell_back.get()) {
            (TransportMode::Curl, _) | (TransportMode::Auto, true) => "curl",
            _ => "native",
        }
    }

    pub fn post(&self, url: &str, body: &Value, timeout: Duration) -> Result<Value, CliError> {
        if self.active() == "curl" {
            return curl_post(url, body, timeout);
        }
        match self.native(url, body, timeout) {
            Err(Native::Blocked(e)) if self.mode == TransportMode::Auto && std::path::Path::new(CURL).exists() => {
                let _ = e;
                self.fell_back.set(true);
                curl_post(url, body, timeout)
            }
            Err(Native::Blocked(e)) => Err(CliError::Upstream(format!(
                "the connection to {url} was refused by the OS ({e}); on macOS, allow this program under \
                 System Settings → Privacy & Security → Local Network, or set `transport` to `auto`"
            ))),
            Err(Native::Other(e)) => Err(e),
            Ok(v) => Ok(v),
        }
    }

    fn native(&self, url: &str, body: &Value, timeout: Duration) -> Result<Value, Native> {
        let resp = self
            .client
            .post(url)
            .timeout(timeout)
            .json(body)
            .send()
            .map_err(|e| {
                if blocked_by_os(&e) {
                    Native::Blocked(e.to_string())
                } else {
                    Native::Other(unreachable(url, &e.to_string()))
                }
            })?;
        let status = resp.status();
        let text = resp
            .text()
            .map_err(|e| Native::Other(unreachable(url, &e.to_string())))?;
        if !status.is_success() {
            return Err(Native::Other(CliError::Upstream(format!(
                "{url} answered HTTP {status}"
            ))));
        }
        parse(url, &text).map_err(Native::Other)
    }
}

enum Native {
    Blocked(String),
    Other(CliError),
}

fn unreachable(url: &str, detail: &str) -> CliError {
    CliError::Upstream(format!("could not reach the panel at {url}: {detail}"))
}

fn parse(url: &str, text: &str) -> Result<Value, CliError> {
    serde_json::from_str(text).map_err(|_| {
        let head: String = text.chars().take(80).collect();
        CliError::Upstream(format!(
            "{url} answered with something other than JSON: {head:?}"
        ))
    })
}

fn curl_post(url: &str, body: &Value, timeout: Duration) -> Result<Value, CliError> {
    let mut child = Command::new(CURL)
        .args([
            "-sS",
            "--fail-with-body",
            "-m",
            &timeout.as_secs().max(1).to_string(),
            "-X",
            "POST",
            "-H",
            "Content-Type: application/json",
            "--data-binary",
            "@-",
            url,
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| CliError::Other(format!("running {CURL}: {e}")))?;
    let payload = serde_json::to_vec(body).expect("JSON serializes");
    child
        .stdin
        .take()
        .expect("piped stdin")
        .write_all(&payload)
        .map_err(|e| CliError::Other(format!("writing to curl: {e}")))?;
    let out = child
        .wait_with_output()
        .map_err(|e| CliError::Other(format!("waiting for curl: {e}")))?;
    if !out.status.success() {
        let err = String::from_utf8_lossy(&out.stderr);
        return Err(unreachable(url, err.trim().trim_start_matches("curl: ")));
    }
    parse(url, &String::from_utf8_lossy(&out.stdout))
}
