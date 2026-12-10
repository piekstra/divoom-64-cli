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
            ))
            .because(super::UNREACHABLE)),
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
                    Native::Other(failed(url, &e))
                }
            })?;
        let status = resp.status();
        // The panel has answered: a failure reading the rest, a timeout
        // included, is not one that never reached it.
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

/// A request that failed before any answer. One that could not connect,
/// or timed out before the panel answered, is marked
/// [`super::UNREACHABLE`]; any other failure may have reached the panel.
fn failed(url: &str, e: &reqwest::Error) -> CliError {
    let err = unreachable(url, &e.to_string());
    if e.is_connect() || e.is_timeout() {
        err.because(super::UNREACHABLE)
    } else {
        err
    }
}

/// curl's exit codes for a host it could not resolve (6), a connection it
/// could not make (7) and a timeout (28).
fn curl_unreachable(code: Option<i32>) -> bool {
    matches!(code, Some(6 | 7 | 28))
}

/// The line `--write-out` adds to curl's stderr: the HTTP status, `000`
/// when no answer came.
const CURL_STATUS: &str = "pixoo-http-status=";

/// curl's error without the status line, and whether the panel answered.
fn curl_failure(stderr: &str) -> (String, bool) {
    let mut answered = false;
    let mut lines = Vec::new();
    for line in stderr.lines().map(str::trim).filter(|l| !l.is_empty()) {
        match line.strip_prefix(CURL_STATUS) {
            Some(code) => answered = code != "000",
            None => lines.push(line.trim_start_matches("curl: ")),
        }
    }
    (lines.join("; "), answered)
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
            "--write-out",
            &format!("%{{stderr}}\n{CURL_STATUS}%{{http_code}}\n"),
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
        let (detail, answered) = curl_failure(&String::from_utf8_lossy(&out.stderr));
        let err = unreachable(url, &detail);
        return Err(if !answered && curl_unreachable(out.status.code()) {
            err.because(super::UNREACHABLE)
        } else {
            err
        });
    }
    parse(url, &String::from_utf8_lossy(&out.stdout))
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn unreachable_said(r: Result<Value, CliError>) -> bool {
        r.err().and_then(|e| e.reason()) == Some(super::super::UNREACHABLE)
    }

    /// A one-request server on 127.0.0.1 answering `status` and `body`.
    fn answer_once(status: u16, body: &'static str) -> String {
        let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let url = format!(
            "http://{}/divoom_api",
            server.server_addr().to_ip().unwrap()
        );
        std::thread::spawn(move || {
            if let Ok(mut req) = server.recv() {
                let mut sink = Vec::new();
                let _ = std::io::Read::read_to_end(req.as_reader(), &mut sink);
                let _ =
                    req.respond(tiny_http::Response::from_string(body).with_status_code(status));
            }
        });
        url
    }

    /// A server that takes the connection and never answers.
    fn silent() -> String {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}/divoom_api", listener.local_addr().unwrap());
        std::thread::spawn(move || {
            if let Ok((stream, _)) = listener.accept() {
                std::thread::sleep(Duration::from_secs(5));
                drop(stream);
            }
        });
        url
    }

    /// A server that answers with its headers and then stalls in the body.
    fn stalls_after_headers() -> String {
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let url = format!("http://{}/divoom_api", listener.local_addr().unwrap());
        std::thread::spawn(move || {
            if let Ok((mut stream, _)) = listener.accept() {
                let mut buf = [0u8; 4096];
                let _ = std::io::Read::read(&mut stream, &mut buf);
                let _ = stream.write_all(
                    b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 64\r\n\r\n{",
                );
                let _ = stream.flush();
                std::thread::sleep(Duration::from_secs(5));
            }
        });
        url
    }

    // Port 1 needs root to listen on, so nothing answers there.
    const REFUSED: &str = "http://127.0.0.1:1/divoom_api";

    #[test]
    fn a_panel_that_cannot_be_reached_is_told_from_one_that_answered() {
        let t = Transport::new(TransportMode::Native).unwrap();
        let body = json!({"Command": "Channel/GetIndex"});
        let quick = Duration::from_millis(500);
        assert!(unreachable_said(t.post(REFUSED, &body, quick)), "refused");
        assert!(
            unreachable_said(t.post(&silent(), &body, quick)),
            "timed out"
        );
        // It answered: whatever it said, the command may have reached it.
        assert!(!unreachable_said(t.post(
            &answer_once(500, "{}"),
            &body,
            quick
        )));
        assert!(!unreachable_said(t.post(
            &answer_once(200, "<html>"),
            &body,
            quick
        )));
        let stalled = t.post(&stalls_after_headers(), &body, quick);
        assert!(
            stalled.is_err() && !unreachable_said(stalled),
            "answered, then stalled"
        );
        let ok = t.post(&answer_once(200, r#"{"ReturnCode":0}"#), &body, quick);
        assert_eq!(ok.unwrap()["ReturnCode"], 0);
    }

    #[test]
    fn curl_says_the_same() {
        assert!(curl_unreachable(Some(7)) && curl_unreachable(Some(28)));
        assert!(!curl_unreachable(Some(22)) && !curl_unreachable(None));
        let (detail, answered) = curl_failure(
            "curl: (7) Failed to connect to 192.0.2.2 port 9000\n\npixoo-http-status=000\n",
        );
        assert_eq!(detail, "(7) Failed to connect to 192.0.2.2 port 9000");
        assert!(!answered);
        assert!(curl_failure("curl: (28) timed out\npixoo-http-status=200\n").1);
        if !std::path::Path::new(CURL).exists() {
            return;
        }
        let t = Transport::new(TransportMode::Curl).unwrap();
        let body = json!({"Command": "Channel/GetIndex"});
        let quick = Duration::from_secs(1);
        assert!(unreachable_said(t.post(REFUSED, &body, quick)), "refused");
        assert!(
            unreachable_said(t.post(&silent(), &body, quick)),
            "timed out"
        );
        assert!(!unreachable_said(t.post(
            &answer_once(500, "{}"),
            &body,
            quick
        )));
        let stalled = t.post(&stalls_after_headers(), &body, quick);
        assert!(
            stalled.is_err() && !unreachable_said(stalled),
            "answered, then stalled"
        );
        let ok = t.post(&answer_once(200, r#"{"ReturnCode":0}"#), &body, quick);
        assert_eq!(ok.unwrap()["ReturnCode"], 0);
    }
}
