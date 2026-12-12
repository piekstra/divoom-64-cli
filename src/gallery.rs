//! Publishing to the Divoom app's gallery, the way the Android app does it.
//! Divoom publishes no API for this; docs/divoom-cloud.md records what the
//! app (3.8.50) sends and where each detail was read.
//!
//! - Sign-in: `POST {API}/UserLogin` with the account and the MD5 of
//!   the password. The answer's `Token` and `UserId` go in every later
//!   request; the password is not kept.
//! - Publishing: one multipart `POST {UPLOAD}/Cloud/GalleryUploadV3` with the
//!   drawing in Divoom's own format (part `pixelFile`) and the request JSON
//!   (field `json`).

use crate::account::PF;
use std::collections::HashMap;

use image::RgbImage;
use md5::{Digest, Md5};
use pk_cli_core::{CliError, Reason};
use pk_cli_secrets::Secret;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

/// The hosts the app uses outside China. `PIXOO_DIVOOM_API` and
/// `PIXOO_DIVOOM_UPLOAD` replace them (https, or http to this machine), for
/// an account served elsewhere or a stub.
pub const API: &str = "https://appin.divoom-gz.com";
pub const UPLOAD: &str = "https://appusa.divoom-gz.com";

fn host(var: &str, default: &str) -> Result<String, CliError> {
    match std::env::var(var).ok().filter(|v| !v.trim().is_empty()) {
        Some(v) => {
            let v = v.trim().trim_end_matches('/').to_string();
            pk_cli_core::transport::require_secure_url(&v)
                .map_err(|e| CliError::Usage(format!("{var}: {}", e.message())))?;
            Ok(v)
        }
        None => Ok(default.to_string()),
    }
}
/// The keychain item holding the signed-in session (`Session` as JSON).
pub const SESSION_ACCOUNT: &str = "divoom-session";

/// `error.reason` of an upload the gallery refused because the account
/// posts too often (`ReturnCode` 19). Nothing was stored; the same upload
/// can go again once the refusal lifts.
pub const RATE_LIMITED: Reason = Reason::Provider("rate_limited");
/// `error.reason` of an upload that may or may not have landed: the
/// request may have reached the gallery, and no answer came back.
pub const OUTCOME_UNKNOWN: Reason = Reason::Provider("outcome_unknown");
/// `error.reason` of an upload that never left (no connection).
pub const NOT_SENT: Reason = Reason::Provider("not_sent");
/// `error.reason` of an upload refused because the gallery already has
/// these exact pixels (`ReturnCode` 16): an earlier try was posted.
pub const ALREADY_POSTED: Reason = Reason::Provider("already_posted");

/// The app refuses more frames than this for a 64×64 animation.
pub const MAX_FRAMES: usize = 92;
/// The app reduces each frame to this many colours before encoding.
pub const MAX_COLORS: usize = 255;
/// The app's shortest frame time, in milliseconds.
const MIN_SPEED_MS: u32 = 40;
const SIDE: u32 = 64;
const TILE: u32 = 16;

/// Gallery categories the app offers when publishing, with its codes.
pub const CATEGORIES: &[(&str, u8)] = &[
    ("default", 1),
    ("cartoon", 3),
    ("emoji", 4),
    ("everyday", 5),
    ("nature", 6),
    ("symbol", 7),
    ("pattern", 8),
    ("creative", 9),
    ("photo", 12),
    ("gadget", 15),
    ("business", 16),
    ("holiday", 17),
];

pub fn category_code(name: &str) -> Option<u8> {
    CATEGORIES
        .iter()
        .find(|(n, _)| n.eq_ignore_ascii_case(name))
        .map(|(_, c)| *c)
}

/// Bits per palette index for `n` colours: ceil(log2 n), 0 for one colour.
fn index_bits(n: usize) -> usize {
    if n <= 1 {
        0
    } else {
        (usize::BITS - (n - 1).leading_zeros()) as usize
    }
}

/// A frame's pixels in the order the format stores them: 16×16 tiles left to
/// right, then top to bottom, each tile row by row.
fn tile_order(frame: &RgbImage) -> impl Iterator<Item = [u8; 3]> + '_ {
    let tiles = SIDE / TILE;
    (0..tiles).flat_map(move |ty| {
        (0..tiles).flat_map(move |tx| {
            (0..TILE).flat_map(move |y| {
                (0..TILE).map(move |x| frame.get_pixel(tx * TILE + x, ty * TILE + y).0)
            })
        })
    })
}

/// One frame chunk: `AA`, its length (u16 LE), 500 (u16 LE), `0C`, the
/// colour count (u16 LE), the colours in order of first use, then 4096
/// palette indices packed least significant bit first.
fn encode_frame(frame: &RgbImage) -> Result<Vec<u8>, CliError> {
    let mut palette: Vec<[u8; 3]> = Vec::new();
    let mut index: HashMap<[u8; 3], usize> = HashMap::new();
    let indices: Vec<usize> = tile_order(frame)
        .map(|c| {
            *index.entry(c).or_insert_with(|| {
                palette.push(c);
                palette.len() - 1
            })
        })
        .collect();
    if palette.len() > MAX_COLORS {
        return Err(CliError::Other(format!(
            "a frame has {} colours; the gallery format takes {MAX_COLORS}",
            palette.len()
        )));
    }
    let bits = index_bits(palette.len());
    let packed_len = (SIDE * SIDE) as usize * bits / 8;
    let len = 8 + 3 * palette.len() + packed_len;
    let mut out = Vec::with_capacity(len);
    out.push(0xAA);
    out.extend_from_slice(&(len as u16).to_le_bytes());
    out.extend_from_slice(&500u16.to_le_bytes());
    out.push(0x0C);
    out.extend_from_slice(&(palette.len() as u16).to_le_bytes());
    for c in &palette {
        out.extend_from_slice(c);
    }
    let mut packed = vec![0u8; packed_len];
    for (k, &i) in indices.iter().enumerate() {
        for b in 0..bits {
            if (i >> b) & 1 == 1 {
                let pos = k * bits + b;
                packed[pos / 8] |= 1 << (pos % 8);
            }
        }
    }
    out.extend_from_slice(&packed);
    debug_assert_eq!(out.len(), len);
    Ok(out)
}

/// A 64×64 animation in Divoom's file type 26: `1A`, the frame count (u8),
/// the frame time in ms (u16 BE), `04 04` (4×4 tiles), then each frame's
/// length (u32 BE) and chunk.
pub fn encode(frames: &[RgbImage], delay_ms: u32) -> Result<Vec<u8>, CliError> {
    if frames.is_empty() {
        return Err(CliError::Usage("nothing to publish: no frames".into()));
    }
    if frames.len() > MAX_FRAMES {
        return Err(CliError::Usage(format!(
            "{} frames; the gallery takes at most {MAX_FRAMES}",
            frames.len()
        )));
    }
    if let Some(f) = frames.iter().find(|f| f.dimensions() != (SIDE, SIDE)) {
        return Err(CliError::Other(format!(
            "a frame is {}×{}; the gallery takes 64×64",
            f.width(),
            f.height()
        )));
    }
    let speed = delay_ms.clamp(MIN_SPEED_MS, u16::MAX as u32) as u16;
    let mut out = vec![0x1A, frames.len() as u8];
    out.extend_from_slice(&speed.to_be_bytes());
    out.extend_from_slice(&[4, 4]);
    for f in frames {
        let chunk = encode_frame(f)?;
        out.extend_from_slice(&(chunk.len() as u32).to_be_bytes());
        out.extend_from_slice(&chunk);
    }
    Ok(out)
}

fn md5_hex(bytes: &[u8]) -> String {
    Md5::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

/// The `FileMD5` the app sends: the MD5 of the frames' RGB bytes, row by
/// row, frame after frame (not of the encoded file). The gallery refuses a
/// second drawing with the same value.
pub fn frames_md5(frames: &[RgbImage]) -> String {
    let mut h = Md5::new();
    for f in frames {
        h.update(f.as_raw());
    }
    h.finalize().iter().map(|b| format!("{b:02x}")).collect()
}

/// The password as the app hashes it: each UTF-16 unit cut to its low byte,
/// then MD5. The same as the MD5 of the UTF-8 bytes for an ASCII password.
fn password_md5(password: &str) -> String {
    let bytes: Vec<u8> = password.encode_utf16().map(|u| u as u8).collect();
    md5_hex(&bytes)
}

/// A signed-in Divoom account. The token is what the app keeps; the
/// password is never stored.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Session {
    pub email: String,
    pub user_id: i64,
    pub token: i64,
}

/// What to publish, besides the drawing.
#[derive(Debug, Clone)]
pub struct Publication {
    pub title: String,
    pub description: String,
    pub category: u8,
    /// Only the owner sees it.
    pub private: bool,
    /// Others may not edit, save or share it.
    pub locked: bool,
}

/// `#tag` words in the description, without the `#`, each once.
fn hashtags(text: &str) -> Vec<String> {
    let mut tags: Vec<String> = Vec::new();
    for word in text.split_whitespace() {
        if let Some(tag) = word.strip_prefix('#') {
            let tag = tag.trim_end_matches(|c: char| !c.is_alphanumeric() && c != '_');
            if !tag.is_empty() && !tags.iter().any(|t| t == tag) {
                tags.push(tag.to_string());
            }
        }
    }
    tags
}

/// The `json` field of the upload, as the app builds it for a 64×64
/// animation (file type 3, size 4).
pub fn upload_request(
    session: Option<&Session>,
    p: &Publication,
    frames: usize,
    md5: &str,
) -> Value {
    let version = if p.locked {
        12
    } else if frames > 60 {
        9
    } else {
        5
    };
    let mut v = json!({
        "FileName": p.title,
        "Content": p.description,
        "Classify": p.category,
        "FileType": 3,
        "FileSize": 4,
        "Version": version,
        "PrivateFlag": u8::from(p.private),
        "CopyrightFlag": u8::from(p.locked),
        "HideFlag": 0,
        "PhotoFlag": 0,
        "AIFlag": 0,
        "ReviewFlag": 0,
        "OriginalGalleryId": 0,
        "IsAndroid": 1,
        "DeviceId": 0,
        "FileMD5": md5,
    });
    let tags = hashtags(&p.description);
    if !tags.is_empty() {
        v["FileTagArray"] = json!(tags);
    }
    if let Some(s) = session {
        v["Token"] = json!(s.token);
        v["UserId"] = json!(s.user_id);
    }
    v
}

fn client() -> Result<reqwest::blocking::Client, CliError> {
    // The family's client (its User-Agent and 60 s limit). Redirects are
    // off: the token travels in the body, which a 307 or 308 would resend
    // to wherever it points. The app sends OkHttp's User-Agent; whether the
    // server cares is not known, so this one names pixoo.
    pk_cli_http::builder(crate::config::BIN, env!("CARGO_PKG_VERSION"))
        .redirect(reqwest::redirect::Policy::none())
        .build()
        .map_err(|e| CliError::Other(format!("HTTP client: {e}")))
}

/// A transport error with what was being done, its URL cut to the origin.
fn sending(what: &str, e: reqwest::Error) -> CliError {
    CliError::Upstream(format!("{what}: {}", CliError::from(e).message()))
}

fn reply(what: &str, r: reqwest::blocking::Response) -> Result<Value, CliError> {
    let status = r.status();
    let text = r
        .text()
        .map_err(|e| CliError::Upstream(format!("{what}: reading the answer: {e}")))?;
    if !status.is_success() {
        return Err(CliError::Upstream(format!("{what}: HTTP {status}")));
    }
    serde_json::from_str(&text)
        .map_err(|_| CliError::Upstream(format!("{what}: the answer is not JSON")))
}

fn return_code(v: &Value) -> Option<i64> {
    v["ReturnCode"].as_i64()
}

/// Sign in. `time_zone` is the UTC offset in hours as the app sends it ("+1", "-5").
pub fn login(email: &str, password: &Secret, time_zone: &str) -> Result<Session, CliError> {
    let body = json!({
        "Command": "UserLogin",
        "Email": email,
        "Password": password_md5(password.expose()),
        "TimeZone": time_zone,
        "CountryISOCode": "",
        "Language": "en",
        "DeviceId": 0,
    });
    let api = host("PIXOO_DIVOOM_API", API)?;
    let r = client()?
        .post(format!("{api}/UserLogin"))
        .json(&body)
        .send()
        .map_err(|e| sending("signing in to Divoom", e))?;
    login_outcome(email, &reply("signing in to Divoom", r)?)
}

fn login_outcome(email: &str, v: &Value) -> Result<Session, CliError> {
    if return_code(v) != Some(0) {
        let msg = v["ReturnMessage"].as_str().unwrap_or("").trim();
        let why = if msg.is_empty() {
            format!("ReturnCode {}", v["ReturnCode"])
        } else {
            msg.to_string()
        };
        // Divoom names a wrong password; a bare code may be the region instead.
        let hint = if msg.is_empty() {
            ". An account registered in mainland China is served by other hosts: set \
             PIXOO_DIVOOM_API and PIXOO_DIVOOM_UPLOAD"
        } else {
            ""
        };
        return Err(CliError::Auth(format!(
            "Divoom refused the sign-in: {why}{hint}"
        )));
    }
    match (v["Token"].as_i64(), v["UserId"].as_i64()) {
        (Some(token), Some(user_id)) => Ok(Session {
            email: email.to_string(),
            user_id,
            token,
        }),
        _ => Err(CliError::Upstream(
            "Divoom accepted the sign-in but sent no Token or UserId".into(),
        )),
    }
}

/// The gallery's answer to an upload.
#[derive(Debug, Serialize)]
pub struct Published {
    /// `published`, or `in_review` when the gallery holds it for moderation.
    pub state: &'static str,
    pub gallery_id: Option<i64>,
}

/// What an upload's `ReturnCode` means, from the app's own table.
pub fn upload_outcome(v: &Value) -> Result<Published, CliError> {
    let gallery_id = v["GalleryId"].as_i64();
    match return_code(v) {
        Some(0) => Ok(Published {
            state: "published",
            gallery_id,
        }),
        Some(22) => Ok(Published {
            state: "in_review",
            gallery_id,
        }),
        Some(11) => Err(expired()),
        Some(16) => Err(CliError::Upstream(
            "the gallery already has a drawing with exactly these pixels, perhaps an earlier \
             attempt whose outcome was unknown; look in your gallery in the Divoom app"
                .into(),
        )
        .because(ALREADY_POSTED)),
        Some(19) => Err(CliError::Upstream(
            "the gallery says this account is publishing too often; try later".into(),
        )
        .because(RATE_LIMITED)
        .with_remedy(format!(
            "`pixoo {PF} publish --wait` waits it out; `pixoo {PF} publish --queue` adds the post to a \
             queue that `pixoo {PF} publish-queue run` posts paced for the limit"
        ))),
        Some(24) => Err(CliError::Upstream(
            "the gallery does not let this account publish".into(),
        )),
        code => {
            let msg = v["ReturnMessage"].as_str().unwrap_or("").trim();
            Err(CliError::Upstream(format!(
                "the gallery refused the upload (ReturnCode {}){}",
                code.map_or("missing".into(), |c| c.to_string()),
                if msg.is_empty() {
                    String::new()
                } else {
                    format!(": {msg}")
                }
            )))
        }
    }
}

/// Publish `file` (from [`encode`]) with its request JSON (from [`upload_request`]).
pub fn upload(file: Vec<u8>, request: &Value) -> Result<Published, CliError> {
    upload_to(&host("PIXOO_DIVOOM_UPLOAD", UPLOAD)?, file, request)
}

/// A multipart boundary found in none of the parts.
fn boundary(parts: &[&[u8]]) -> String {
    let seed = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or_default();
    boundary_from(seed, parts)
}

fn boundary_from(seed: u128, parts: &[&[u8]]) -> String {
    (0u64..)
        .map(|n| format!("{:032x}-{:x}-{n:x}", seed, std::process::id()))
        .find(|b| {
            parts
                .iter()
                .all(|p| !p.windows(b.len()).any(|w| w == b.as_bytes()))
        })
        .expect("some boundary is absent")
}

/// The upload's multipart body, laid out as reqwest's `multipart::Form`
/// lays it out: the file in part `part` (`pixelFile` for a gallery post,
/// `upFile` for a stored file, named and typed as the app does), then
/// `json`. Built whole so it goes as one fixed body. Reqwest's blocking
/// client streams a form's body through a channel, and when the connection
/// is refused that channel's error can come back before the connect error,
/// which made a request that never left look like one that may have landed.
fn upload_body(boundary: &str, part: &str, file: &[u8], json: &str) -> Vec<u8> {
    let mut b = Vec::with_capacity(file.len() + json.len() + 300);
    b.extend_from_slice(format!("--{boundary}\r\n").as_bytes());
    b.extend_from_slice(
        format!(
            "Content-Disposition: form-data; name=\"{part}\"; filename=\"{part}\"\r\n\
             Content-Type: multipart/form-data\r\n\r\n"
        )
        .as_bytes(),
    );
    b.extend_from_slice(file);
    b.extend_from_slice(format!("\r\n--{boundary}\r\n").as_bytes());
    b.extend_from_slice(b"Content-Disposition: form-data; name=\"json\"\r\n\r\n");
    b.extend_from_slice(json.as_bytes());
    b.extend_from_slice(format!("\r\n--{boundary}--\r\n").as_bytes());
    b
}

fn upload_to(upload: &str, file: Vec<u8>, request: &Value) -> Result<Published, CliError> {
    let json = request.to_string();
    let boundary = boundary(&[&file, json.as_bytes()]);
    let body = upload_body(&boundary, "pixelFile", &file, &json);
    let what = "publishing to the Divoom gallery";
    // Once the request may have reached the server, a failure says nothing
    // about whether the drawing was stored; saying "failed" would invite a
    // retry that the gallery then refuses as a duplicate.
    let unknown = |why: String| {
        CliError::Upstream(format!(
            "{what}: {why}. The outcome is unknown: the drawing may already be posted. \
             Look in your gallery in the Divoom app before publishing it again"
        ))
        .because(OUTCOME_UNKNOWN)
    };
    let r = client()?
        .post(format!("{upload}/Cloud/GalleryUploadV3"))
        .header(
            reqwest::header::CONTENT_TYPE,
            format!("multipart/form-data; boundary={boundary}"),
        )
        .body(body)
        .send()
        .map_err(|e| {
            if e.is_connect() || e.is_builder() {
                sending(what, e).because(NOT_SENT)
            } else {
                unknown(CliError::from(e).message().to_string())
            }
        })?;
    let v = reply(what, r).map_err(|e| unknown(e.message().to_string()))?;
    upload_outcome(&v)
}

/// Store a drawing (from [`encode`]) on Divoom's file host without
/// publishing it, as the app's clock-face editor does for a picture item
/// (`Cloud/UploadLocal`, part `upFile`): no gallery post is made. Answers
/// its `FileId`, which a face's `ClockImg` takes. A failure leaves at most
/// an unused file behind, so it is safe to try again.
pub fn upload_local(session: &Session, file: Vec<u8>) -> Result<String, CliError> {
    upload_local_to(&host("PIXOO_DIVOOM_UPLOAD", UPLOAD)?, session, file)
}

/// The request JSON for [`upload_local`], as the app's `BaseRequestJson`
/// carries it.
pub fn upload_local_request(session: Option<&Session>) -> Value {
    let mut v = json!({"Command": "Cloud/UploadLocal", "DeviceId": 0});
    if let Some(s) = session {
        v["Token"] = json!(s.token);
        v["UserId"] = json!(s.user_id);
    }
    v
}

/// What `Cloud/UploadLocal` answered: the stored file's `FileId`.
pub fn stored_outcome(v: &Value) -> Result<String, CliError> {
    match return_code(v) {
        Some(0) => v["FileId"]
            .as_str()
            .filter(|f| !f.trim().is_empty())
            .map(str::to_string)
            .ok_or_else(|| {
                CliError::Upstream(
                    "storing the drawing: Divoom answered 0 but no FileId: unexpected shape".into(),
                )
            }),
        Some(11) => Err(expired()),
        Some(19) => Err(CliError::Upstream(
            "storing the drawing: Divoom says this account is uploading too often; try later"
                .into(),
        )
        .because(RATE_LIMITED)),
        code => {
            let msg = v["ReturnMessage"].as_str().unwrap_or("").trim();
            Err(CliError::Upstream(format!(
                "storing the drawing: Divoom refused it (ReturnCode {}){}",
                code.map_or("missing".into(), |c| c.to_string()),
                if msg.is_empty() {
                    String::new()
                } else {
                    format!(": {msg}")
                }
            )))
        }
    }
}

fn upload_local_to(upload: &str, session: &Session, file: Vec<u8>) -> Result<String, CliError> {
    let json = upload_local_request(Some(session)).to_string();
    let boundary = boundary(&[&file, json.as_bytes()]);
    let body = upload_body(&boundary, "upFile", &file, &json);
    let what = "storing the drawing on Divoom's file host";
    let r = client()?
        .post(format!("{upload}/Cloud/UploadLocal"))
        .header(
            reqwest::header::CONTENT_TYPE,
            format!("multipart/form-data; boundary={boundary}"),
        )
        .body(body)
        .send()
        .map_err(|e| {
            if e.is_connect() || e.is_builder() {
                sending(what, e).because(NOT_SENT)
            } else {
                CliError::from(e)
            }
        })?;
    stored_outcome(&reply(what, r)?)
}

fn expired() -> CliError {
    CliError::Auth(format!(
        "the Divoom session has expired; sign in again with `pixoo {PF} auth login --account <account>`"
    ))
}

/// The commands that sign in or register: `pixoo --profile <NAME> auth login` signs in, and
/// these must not carry the stored session.
const SIGN_IN: &[&str] = &[
    "UserLogin",
    "ThirdLogin",
    "TwitterLogin",
    "QQLogin",
    "UserRegister",
    "PhoneRegister",
    "PhoneGetRegisterCode",
    "FindPassword",
    "SendIdentifyCode",
    "CheckIdentifyCode",
    "User/NewGuest",
];

/// A cloud command name as the app writes them: `Module/Name` or `Name`,
/// each part letters and digits. Sign-in and registration are refused.
pub fn check_command(command: &str) -> Result<(), CliError> {
    let parts: Vec<&str> = command.split('/').collect();
    if parts.len() > 2
        || parts
            .iter()
            .any(|p| p.is_empty() || !p.chars().all(|c| c.is_ascii_alphanumeric()))
    {
        return Err(CliError::Usage(format!(
            "`{command}` is not a cloud command (they look like Channel/MyClockGetList or GetMyUploadListV3)"
        )));
    }
    if SIGN_IN.contains(&command) {
        return Err(CliError::Usage(format!(
            "{command} signs in or registers; sign in with `pixoo {PF} auth login --account <account>`"
        )));
    }
    Ok(())
}

/// docs/divoom-app-commands.md: every command the app knows, with whether
/// the app uses it to read or to write.
const CATALOGUE: &str = include_str!("../docs/divoom-app-commands.md");

/// Verbs that change something, at the start of a command's name.
const WRITE_VERBS: &[&str] = &[
    "Set", "Add", "Del", "Remove", "Send", "Bind", "New", "Upload", "Report", "Clean", "Cover",
    "Reset", "Start", "Stop", "Exit", "Enter", "Rename", "Insert", "Post", "Change", "Buy", "Join",
    "Quit", "Hide", "Like", "Follow", "Notify", "Play", "Listen",
];

/// Reads whose names do not say so, each checked to change nothing. The
/// catalogue must still mark them `read`.
const NAMED_READS: &[&str] = &[
    // The day's missions: read twice on 2026-12-10, and reading left the
    // login mission undone.
    "EveryDayMission",
];

/// The commands the catalogue marks as reads.
fn catalogue_reads() -> impl Iterator<Item = &'static str> {
    CATALOGUE.lines().filter_map(|l| {
        let cells: Vec<&str> = l.strip_prefix("| `")?.split('|').map(str::trim).collect();
        (cells.get(3) == Some(&"read")).then(|| cells[0].trim_end_matches('`'))
    })
}

/// Whether a command only reads, failing closed: the catalogue must mark
/// it a read, and its name must read like one (`Get`, `Search`, `Info` or
/// `List` in it, no write verb first) or be one of `NAMED_READS`. Anything
/// else may change the account or the panel.
pub fn reads_only(command: &str) -> bool {
    let name = command.rsplit('/').next().unwrap_or(command);
    let looks_read = ["Get", "Search", "Info", "List"]
        .iter()
        .any(|w| name.contains(w))
        && !WRITE_VERBS.iter().any(|v| name.starts_with(v));
    (looks_read || NAMED_READS.contains(&command)) && catalogue_reads().any(|c| c == command)
}

/// The request `call` would send, with the token masked.
pub fn masked_request(session: &Session, command: &str, fields: &Value) -> Result<Value, CliError> {
    let mut body = envelope(session, command, fields)?;
    body["Token"] = json!("<session token>");
    Ok(body)
}

/// Any cloud command, as the app sends it: `POST {API}/<command>` with
/// `Command`, the session's `Token` and `UserId`, then `fields` on top.
/// Answers the reply when `ReturnCode` is 0.
/// The drawing's FileId in a `Cloud/GalleryInfo` answer.
pub fn file_id(info: &Value) -> Result<String, CliError> {
    info["FileId"]
        .as_str()
        .filter(|f| !f.is_empty())
        .map(str::to_string)
        .ok_or_else(|| CliError::Upstream("Cloud/GalleryInfo answered no FileId".into()))
}

pub fn call(session: &Session, command: &str, fields: &Value) -> Result<Value, CliError> {
    check_command(command)?;
    let body = envelope(session, command, fields)?;
    let api = host("PIXOO_DIVOOM_API", API)?;
    let what = format!("Divoom's {command}");
    let r = client()?
        .post(format!("{api}/{command}"))
        .json(&body)
        .send()
        .map_err(|e| sending(&what, e))?;
    call_outcome(&what, reply(&what, r)?)
}

/// `call` for a write that must not be made twice, such as a public reply.
/// Once the request may have reached Divoom, a failure to read its answer
/// says nothing about whether it was made: the error says the outcome is
/// unknown and how to `check`, instead of inviting a retry. A refusal
/// (a `ReturnCode`) is still a plain failure.
pub fn call_once(
    session: &Session,
    command: &str,
    fields: &Value,
    check: &str,
) -> Result<Value, CliError> {
    call_once_at(
        &host("PIXOO_DIVOOM_API", API)?,
        session,
        command,
        fields,
        check,
    )
}

fn call_once_at(
    api: &str,
    session: &Session,
    command: &str,
    fields: &Value,
    check: &str,
) -> Result<Value, CliError> {
    check_command(command)?;
    let body = envelope(session, command, fields)?;
    let what = format!("Divoom's {command}");
    let unknown = |why: String| {
        CliError::Upstream(format!(
            "{what}: {why}. The outcome is unknown: it may already be made. {check} before trying again"
        ))
        .because(OUTCOME_UNKNOWN)
    };
    let r = client()?
        .post(format!("{api}/{command}"))
        .json(&body)
        .send()
        .map_err(|e| {
            if e.is_connect() || e.is_builder() {
                sending(&what, e)
            } else {
                unknown(CliError::from(e).message().to_string())
            }
        })?;
    let v = reply(&what, r).map_err(|e| unknown(e.message().to_string()))?;
    call_outcome(&what, v)
}

fn envelope(session: &Session, command: &str, fields: &Value) -> Result<Value, CliError> {
    let mut body = json!({
        "Command": command,
        "Token": session.token,
        "UserId": session.user_id,
    });
    match fields {
        Value::Null => {}
        Value::Object(extra) => {
            for (k, v) in extra {
                if matches!(k.as_str(), "Command" | "Token" | "UserId") {
                    return Err(CliError::Usage(format!(
                        "{k} comes from the command and the session, not --data"
                    )));
                }
                body[k] = v.clone();
            }
        }
        _ => return Err(CliError::Usage("--data is a JSON object".into())),
    }
    Ok(body)
}

fn call_outcome(what: &str, v: Value) -> Result<Value, CliError> {
    match return_code(&v) {
        Some(0) => Ok(v),
        Some(11) => Err(expired()),
        Some(10) => Err(CliError::NotFound(format!(
            "{what}: Divoom does not know the command (ReturnCode 10)"
        ))),
        code => Err(CliError::Upstream(format!(
            "{what} answered ReturnCode {}{}",
            code.map_or("missing".into(), |c| c.to_string()),
            v["ReturnMessage"]
                .as_str()
                .filter(|m| !m.is_empty())
                .map(|m| format!(": {m}"))
                .unwrap_or_default()
        ))),
    }
}

/// Remove a drawing this account published: `POST {API}/DeleteGalleryV2`.
pub fn delete(session: &Session, gallery_id: i64) -> Result<(), CliError> {
    let body = json!({
        "Command": "DeleteGalleryV2",
        "GalleryId": gallery_id,
        "Token": session.token,
        "UserId": session.user_id,
    });
    let api = host("PIXOO_DIVOOM_API", API)?;
    let r = client()?
        .post(format!("{api}/DeleteGalleryV2"))
        .json(&body)
        .send()
        .map_err(|e| sending("removing the drawing", e))?;
    delete_outcome(&reply("removing the drawing", r)?)
}

fn delete_outcome(v: &Value) -> Result<(), CliError> {
    match return_code(v) {
        Some(0) => Ok(()),
        Some(11) => Err(expired()),
        code => Err(CliError::Upstream(format!(
            "the gallery did not remove it (ReturnCode {})",
            code.map_or("missing".into(), |c| c.to_string())
        ))),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use image::Rgb;

    /// A port of APIxoo's `AnimMulti64Decoder` (the open-source reader of
    /// this format), so the encoder is checked against a reader it did not
    /// shape. Returns (frame time, frames).
    fn decode(data: &[u8]) -> (u16, Vec<RgbImage>) {
        assert_eq!(data[0], 0x1A);
        let total = data[1] as usize;
        let speed = u16::from_be_bytes([data[2], data[3]]);
        assert_eq!((data[4], data[5]), (4, 4));
        let mut pos = 6;
        let mut frames = Vec::new();
        for _ in 0..total {
            let size = u32::from_be_bytes(data[pos..pos + 4].try_into().unwrap()) as usize;
            pos += 4;
            let chunk = &data[pos..pos + size];
            pos += size;
            assert_eq!(chunk[5], 0x0C);
            // APIxoo reads the colour count from one byte and its bit width
            // from the highest set bit.
            let n = chunk[6] as usize;
            let (bits, pal_len) = if n == 0 {
                (8, 768)
            } else {
                let mut b: i32 = -1;
                for i in 0..8 {
                    if n >> i & 1 == 1 {
                        b = if b == -1 { i } else { i + 1 };
                    }
                }
                (b as usize, n * 3)
            };
            let base = 8 + pal_len;
            let mut linear = Vec::with_capacity(4096);
            for k in 0..4096usize {
                let bit = k * bits;
                let mut idx = 0usize;
                for b in 0..bits {
                    let p = bit + b;
                    idx |= ((chunk[base + p / 8] >> (p % 8)) as usize & 1) << b;
                }
                let c = 8 + idx * 3;
                linear.push([chunk[c], chunk[c + 1], chunk[c + 2]]);
            }
            // APIxoo's `_compact`: 16×16 tiles, left to right, then down.
            let mut img = RgbImage::new(64, 64);
            for (k, px) in linear.iter().enumerate() {
                let tile = k / 256;
                let (x, y) = ((k % 256) % 16, (k % 256) / 16);
                let (gx, gy) = (tile % 4, tile / 4);
                img.put_pixel((gx * 16 + x) as u32, (gy * 16 + y) as u32, Rgb(*px));
            }
            frames.push(img);
        }
        assert_eq!(pos, data.len(), "trailing bytes");
        (speed, frames)
    }

    fn frame(colors: u32, seed: u32) -> RgbImage {
        RgbImage::from_fn(64, 64, |x, y| {
            let i = (x * 7 + y * 13 + seed) % colors;
            Rgb([(i * 37 % 256) as u8, (i * 91 % 256) as u8, i as u8])
        })
    }

    /// What a script reads to tell a post made before from a failure.
    #[test]
    fn pixels_the_gallery_has_are_refused_as_already_posted() {
        let e = upload_outcome(&json!({"ReturnCode": 16})).unwrap_err();
        assert_eq!(e.exit_code(), 5);
        assert_eq!(e.to_json()["error"]["reason"], "already_posted");
    }

    #[test]
    fn frames_round_trip_through_an_independent_reader() {
        for colors in [1, 2, 3, 4, 5, 16, 17, 128, 129, 255] {
            let frames = vec![frame(colors, 0), frame(colors, 3)];
            let file = encode(&frames, 120).unwrap();
            let (speed, back) = decode(&file);
            assert_eq!(speed, 120);
            assert_eq!(back, frames, "{colors} colours");
        }
    }

    #[test]
    fn the_chunk_header_matches_the_app() {
        let file = encode(&[frame(5, 0)], 100).unwrap();
        let chunk = &file[10..];
        assert_eq!(chunk[0], 0xAA);
        assert_eq!(u16::from_le_bytes([chunk[1], chunk[2]]), 8 + 15 + 512 * 3);
        assert_eq!(u16::from_le_bytes([chunk[3], chunk[4]]), 500);
        assert_eq!(u16::from_le_bytes([chunk[6], chunk[7]]), 5);
        assert_eq!(
            u32::from_be_bytes(file[6..10].try_into().unwrap()) as usize,
            chunk.len()
        );
    }

    #[test]
    fn index_widths_follow_the_colour_count() {
        let want = [
            (1, 0),
            (2, 1),
            (3, 2),
            (4, 2),
            (5, 3),
            (16, 4),
            (17, 5),
            (255, 8),
        ];
        for (n, bits) in want {
            assert_eq!(index_bits(n), bits, "{n}");
        }
    }

    #[test]
    fn limits_are_checked() {
        assert!(encode(&[], 100).is_err());
        let many = vec![frame(2, 0); MAX_FRAMES + 1];
        assert!(encode(&many, 100).is_err());
        let rich = RgbImage::from_fn(64, 64, |x, y| Rgb([x as u8, y as u8, 0]));
        assert!(encode(&[rich], 100).is_err(), "4096 colours in one frame");
        let edge = |n: u32| RgbImage::from_fn(64, 64, |x, y| Rgb([((y * 64 + x) % n) as u8, 0, 1]));
        assert!(encode(&[edge(255)], 100).is_ok());
        assert!(
            encode(&[edge(256)], 100).is_err(),
            "256 colours in one frame"
        );
        let small = RgbImage::new(32, 32);
        assert!(encode(&[small], 100).is_err());
        let (speed, _) = decode(&encode(&[frame(2, 0)], 10).unwrap());
        assert_eq!(speed, 40, "the app's shortest frame time");
    }

    #[test]
    fn the_password_is_hashed_as_the_app_does() {
        // RFC 1321's test vector for "abc".
        assert_eq!(password_md5("abc"), "900150983cd24fb0d6963f7d28e17f72");
        // Each UTF-16 unit cut to its low byte: Latin-1 bytes here, not UTF-8.
        // From Python: md5("pässwörd".encode("latin-1")).
        assert_eq!(password_md5("pässwörd"), "2ca67a2dbf3a2f52ef5126a2ae8f8a2f");
    }

    #[test]
    fn sign_in_answers_are_read_by_return_code() {
        let s = login_outcome(
            "someone@example.com",
            &json!({"ReturnCode": 0, "Token": 100000002, "UserId": 100000001}),
        )
        .unwrap();
        assert_eq!((s.token, s.user_id), (100000002, 100000001));
        assert_eq!(s.email, "someone@example.com");
        let refused = login_outcome("a@example.com", &json!({"ReturnCode": 1}));
        assert!(matches!(&refused, Err(CliError::Auth(m))
            if m.contains("ReturnCode 1") && m.contains("PIXOO_DIVOOM_UPLOAD")));
        let named = login_outcome(
            "a@example.com",
            &json!({"ReturnCode": 2, "ReturnMessage": "wrong password"}),
        );
        assert!(matches!(&named, Err(CliError::Auth(m))
            if m.contains("wrong password") && !m.contains("China")));
        assert!(matches!(
            login_outcome("a@example.com", &json!({"ReturnCode": 0, "UserId": 1})),
            Err(CliError::Upstream(_))
        ));
        assert!(login_outcome("a@example.com", &json!({})).is_err());
    }

    /// A one-request server on 127.0.0.1 answering `status` and `body`.
    fn answer_once(status: u16, body: &'static str) -> String {
        let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let addr = format!("http://{}", server.server_addr().to_ip().unwrap());
        std::thread::spawn(move || {
            if let Ok(mut req) = server.recv() {
                let mut sink = Vec::new();
                let _ = std::io::Read::read_to_end(req.as_reader(), &mut sink);
                let _ =
                    req.respond(tiny_http::Response::from_string(body).with_status_code(status));
            }
        });
        addr
    }

    /// A one-request server on 127.0.0.1 that hands back the request's
    /// Content-Type and body.
    fn capture_once() -> (String, std::sync::mpsc::Receiver<(String, Vec<u8>)>) {
        let server = tiny_http::Server::http("127.0.0.1:0").unwrap();
        let addr = format!("http://{}", server.server_addr().to_ip().unwrap());
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            if let Ok(mut req) = server.recv() {
                let ct = req
                    .headers()
                    .iter()
                    .find(|h| h.field.equiv("Content-Type"))
                    .map(|h| h.value.to_string())
                    .unwrap_or_default();
                let mut body = Vec::new();
                let _ = std::io::Read::read_to_end(req.as_reader(), &mut body);
                let _ = req.respond(tiny_http::Response::from_string("{}"));
                let _ = tx.send((ct, body));
            }
        });
        (addr, rx)
    }

    #[test]
    fn the_upload_body_is_what_reqwest_s_form_sends() {
        // Bytes that look like framing, to show nothing is escaped.
        let file = b"GIF89a\x00\xff\r\n--x\r\n".to_vec();
        let json = r#"{"FileName":"a \"b\"","Tag":[1]}"#;
        let form = reqwest::blocking::multipart::Form::new()
            .part(
                "pixelFile",
                reqwest::blocking::multipart::Part::bytes(file.clone())
                    .file_name("pixelFile")
                    .mime_str("multipart/form-data")
                    .unwrap(),
            )
            .text("json", json);
        let b = form.boundary().to_string();
        let (addr, rx) = capture_once();
        reqwest::blocking::Client::new()
            .post(addr)
            .multipart(form)
            .send()
            .unwrap();
        let (ct, body) = rx.recv().unwrap();
        assert_eq!(ct, format!("multipart/form-data; boundary={b}"));
        assert_eq!(
            String::from_utf8_lossy(&upload_body(&b, "pixelFile", &file, json)),
            String::from_utf8_lossy(&body)
        );
        assert_eq!(upload_body(&b, "pixelFile", &file, json), body);
    }

    #[test]
    fn a_stored_file_goes_up_as_the_app_s_face_editor_sends_it() {
        let s = Session {
            email: "owner@example.com".into(),
            user_id: 42,
            token: 7,
        };
        let (addr, rx) = capture_once();
        // capture_once answers `{}`: no ReturnCode, so the call fails, but
        // the request is what is checked here.
        let r = upload_local_to(&addr, &s, b"FRAMES".to_vec());
        assert!(r.is_err());
        let (ct, body) = rx.recv().unwrap();
        let b = ct
            .strip_prefix("multipart/form-data; boundary=")
            .expect("a multipart body");
        let json = upload_local_request(Some(&s)).to_string();
        assert_eq!(body, upload_body(b, "upFile", b"FRAMES", &json));
        let sent: Value = serde_json::from_str(&json).unwrap();
        assert_eq!(sent["Command"], "Cloud/UploadLocal");
        assert_eq!(
            (sent["Token"].as_i64(), sent["UserId"].as_i64()),
            (Some(7), Some(42))
        );
        assert!(upload_local_request(None).get("Token").is_none());
    }

    #[test]
    fn a_stored_file_s_answer_is_its_file_id_or_why_not() {
        assert_eq!(
            stored_outcome(&json!({"ReturnCode": 0, "FileId": "group1/M00/00/01/abc"})).unwrap(),
            "group1/M00/00/01/abc"
        );
        for missing in [
            json!({"ReturnCode": 0}),
            json!({"ReturnCode": 0, "FileId": " "}),
        ] {
            let e = stored_outcome(&missing).unwrap_err();
            assert!(e.message().contains("no FileId"), "{}", e.message());
        }
        assert!(matches!(
            stored_outcome(&json!({"ReturnCode": 11})),
            Err(CliError::Auth(_))
        ));
        assert_eq!(
            stored_outcome(&json!({"ReturnCode": 19}))
                .unwrap_err()
                .reason(),
            Some(RATE_LIMITED)
        );
        let refused = stored_outcome(
            &json!({"ReturnCode": 3, "ReturnMessage": "Request data is incomplete"}),
        )
        .unwrap_err();
        assert!(
            refused.message().contains("ReturnCode 3"),
            "{}",
            refused.message()
        );
        assert!(
            refused.message().contains("incomplete"),
            "{}",
            refused.message()
        );
    }

    #[test]
    fn the_boundary_is_in_none_of_the_parts() {
        let first = boundary_from(7, &[b"abc"]);
        assert!(first.len() >= 32 && first.ends_with("-0"), "{first}");
        // A part holding the first candidate moves it on to the next.
        let part = format!("GIF89a{first}");
        let next = boundary_from(7, &[b"abc", part.as_bytes()]);
        assert!(next.ends_with("-1") && !part.contains(&next), "{next}");
    }

    #[test]
    fn an_upload_that_may_have_landed_says_its_outcome_is_unknown() {
        let unknown = |r: Result<Published, CliError>| match r {
            Err(e) => {
                let said = e.message().contains("outcome is unknown");
                assert_eq!(said, e.reason() == Some(OUTCOME_UNKNOWN), "{}", e.message());
                said
            }
            Ok(_) => false,
        };
        let req = json!({});
        // Nothing listens: the request never left, so it is safe to retry.
        // Port 1 needs root to listen on, so no parallel test can take it,
        // as one can take a port freed by a dropped listener.
        let r = upload_to("http://127.0.0.1:1", vec![1], &req);
        assert_eq!(
            r.as_ref().err().and_then(CliError::reason),
            Some(NOT_SENT),
            "a refused connection never left"
        );
        assert!(!unknown(r), "a refused connection is a plain failure");
        // The server took it and then failed, or answered nonsense.
        assert!(unknown(upload_to(&answer_once(500, "{}"), vec![1], &req)));
        assert!(unknown(upload_to(
            &answer_once(200, "<html>"),
            vec![1],
            &req
        )));
        // A clear answer is reported as such.
        let ok = upload_to(
            &answer_once(200, r#"{"ReturnCode":0,"GalleryId":5}"#),
            vec![1],
            &req,
        );
        assert_eq!(ok.unwrap().gallery_id, Some(5));
    }

    #[test]
    fn a_write_that_may_have_landed_says_its_outcome_is_unknown() {
        let unknown = |r: Result<Value, CliError>| match r {
            Err(e) => {
                let said = e.message().contains("outcome is unknown");
                assert_eq!(said, e.reason() == Some(OUTCOME_UNKNOWN), "{}", e.message());
                said
            }
            Ok(_) => false,
        };
        let s = Session {
            email: "owner@example.com".into(),
            user_id: 100000003,
            token: 100000002,
        };
        let send = |api: &str| {
            call_once_at(
                api,
                &s,
                "ReportCommentV2",
                &json!({"Comment": "Thank you"}),
                "Look first",
            )
        };
        // Nothing listens: the reply never left.
        let r = send("http://127.0.0.1:1");
        assert!(
            r.is_err() && !unknown(r),
            "a refused connection is a plain failure"
        );
        // The server took it and then failed, or answered nonsense.
        assert!(unknown(send(&answer_once(500, "{}"))));
        assert!(unknown(send(&answer_once(200, "<html>"))));
        // A refusal is known, and so is a success.
        let refused = send(&answer_once(200, r#"{"ReturnCode":1}"#));
        assert!(refused.is_err() && !unknown(refused));
        let ok = send(&answer_once(200, r#"{"ReturnCode":0,"CommentId":7}"#)).unwrap();
        assert_eq!(ok["CommentId"], 7);
    }

    #[test]
    fn hosts_can_be_replaced_only_with_secure_urls() {
        assert_eq!(host("PIXOO_TEST_UNSET_HOST", API).unwrap(), API);
        std::env::set_var("PIXOO_TEST_PLAIN_HOST", "http://example.com");
        assert!(host("PIXOO_TEST_PLAIN_HOST", API).is_err());
        std::env::set_var("PIXOO_TEST_LOCAL_HOST", "http://127.0.0.1:9/");
        assert_eq!(
            host("PIXOO_TEST_LOCAL_HOST", API).unwrap(),
            "http://127.0.0.1:9"
        );
    }

    #[test]
    fn the_file_md5_covers_the_pixels_not_the_file() {
        let frames = vec![frame(3, 0)];
        let mut raw = Vec::new();
        raw.extend_from_slice(frames[0].as_raw());
        assert_eq!(frames_md5(&frames), md5_hex(&raw));
        assert_eq!(frames_md5(&frames).len(), 32);
    }

    #[test]
    fn the_request_matches_the_apps_fields() {
        let p = Publication {
            title: "Hearth".into(),
            description: "Cozy #christmas fire #pixelart #christmas".into(),
            category: 17,
            private: false,
            locked: false,
        };
        let want: Value = serde_json::from_str(include_str!(
            "../tests/fixtures/gallery-upload-request.json"
        ))
        .unwrap();
        let s = Session {
            email: "someone@example.com".into(),
            user_id: 100000001,
            token: 100000002,
        };
        assert_eq!(upload_request(Some(&s), &p, 16, &"0".repeat(32)), want);
        let locked = Publication {
            locked: true,
            ..p.clone()
        };
        assert_eq!(upload_request(None, &locked, 16, "x")["Version"], 12);
        assert_eq!(upload_request(None, &p, 61, "x")["Version"], 9);
        let plain = Publication {
            description: "no tags".into(),
            ..p
        };
        assert!(upload_request(None, &plain, 1, "x")
            .get("FileTagArray")
            .is_none());
    }

    #[test]
    fn upload_answers_are_read_by_return_code() {
        let ok = upload_outcome(&json!({"ReturnCode": 0, "GalleryId": 7})).unwrap();
        assert_eq!((ok.state, ok.gallery_id), ("published", Some(7)));
        assert_eq!(
            upload_outcome(&json!({"ReturnCode": 22})).unwrap().state,
            "in_review"
        );
        assert!(matches!(
            upload_outcome(&json!({"ReturnCode": 11})),
            Err(CliError::Auth(_))
        ));
        for code in [16, 19, 24, 99] {
            let e = upload_outcome(&json!({"ReturnCode": code})).unwrap_err();
            assert_eq!(e.exit_code(), 5, "{code}");
            assert_eq!(e.reason() == Some(RATE_LIMITED), code == 19, "{code}");
        }
        assert!(upload_outcome(&json!({})).is_err());
    }

    #[test]
    fn delete_answers_are_read_by_return_code() {
        assert!(delete_outcome(&json!({"ReturnCode": 0})).is_ok());
        assert!(matches!(
            delete_outcome(&json!({"ReturnCode": 11})),
            Err(CliError::Auth(_))
        ));
        assert!(matches!(
            delete_outcome(&json!({"ReturnCode": 1})),
            Err(CliError::Upstream(_))
        ));
    }

    #[test]
    fn a_cloud_call_carries_the_session_under_its_fields() {
        let s = Session {
            email: "someone@example.com".into(),
            user_id: 100000001,
            token: 100000002,
        };
        let body = envelope(&s, "Channel/MyClockGetList", &json!({"StartNum": 1})).unwrap();
        assert_eq!(
            body,
            json!({"Command": "Channel/MyClockGetList", "Token": 100000002,
                   "UserId": 100000001, "StartNum": 1})
        );
        assert_eq!(
            envelope(&s, "X/Y", &Value::Null).unwrap()["UserId"],
            100000001
        );
        for bad in [json!({"Token": 1}), json!({"Command": "Z/Z"}), json!([1])] {
            assert!(matches!(envelope(&s, "X/Y", &bad), Err(CliError::Usage(_))));
        }
    }

    #[test]
    fn a_post_s_file_id_is_read_from_its_info() {
        let f = "group1/M00/00/00/dummy-fileid";
        assert_eq!(file_id(&json!({"ReturnCode": 0, "FileId": f})).unwrap(), f);
        for bad in [
            json!({"FileId": ""}),
            json!({"FileId": 7}),
            json!({"ReturnCode": 0}),
        ] {
            assert_eq!(file_id(&bad).unwrap_err().exit_code(), 5, "{bad}");
        }
    }

    #[test]
    fn cloud_command_names_are_checked() {
        for ok in ["Sys/GetConf", "GetMyUploadListV3", "Channel/MyClockGetList"] {
            assert!(check_command(ok).is_ok(), "{ok}");
        }
        for bad in [
            "",
            "/",
            "//x",
            "A//B",
            "A/",
            "/A",
            "A/B/C",
            "../X",
            "a b",
            "Sys/Get Conf",
        ] {
            assert!(
                matches!(check_command(bad), Err(CliError::Usage(_))),
                "{bad:?}"
            );
        }
        for sign_in in ["UserLogin", "User/NewGuest", "PhoneGetRegisterCode"] {
            let Err(e) = check_command(sign_in) else {
                panic!("{sign_in} is refused")
            };
            assert!(e.message().contains("auth login"), "{}", e.message());
        }
    }

    #[test]
    fn reads_are_told_from_writes_by_name() {
        for read in [
            "Sys/GetConf",
            "Alarm/Get",
            "Channel/MyClockGetList",
            "Channel/StoreClockGetClassify",
            "Device/GetListV2",
            "GetMyUploadListV3",
            "SearchGalleryV3",
            "Cloud/GalleryInfo",
            "GetSomeoneInfoV2",
            "Message/GetUnReadCnt",
            "GetFansListV2",
            "GetFollowListV2",
            "Message/GetConversationList",
            "Playlist/GetMyList",
            "Playlist/GetMyImageList",
            "Channel/GetCustomList",
            "Channel/GetCustomGalleryTime",
            "Channel/GetSubscribeGalleryTime",
            "Channel/StoreClockGetList",
            "Device/GetStorageStatus",
            "EveryDayMission",
            "Mall/GetListV2",
            "Cloud/GetMatchInfo",
            "Tag/GetTagInfo",
            "Forum/GetList",
        ] {
            assert!(reads_only(read), "{read}");
        }
        for write in [
            "SetUserInfo",
            "Draw/SetInfo",
            "Channel/SetRGBInfo",
            "Channel/DeviceGetMyClock",
            "User/BindPhoneGetCode",
            "PhoneGetRegisterCode",
            "Channel/GetDialType",
            "Channel/SetClockConfig",
            "DeleteGalleryV2",
            "Cloud/SetGalleryPrivate",
            "Draw/SendRemote",
            "Playlist/NewList",
            "Playlist/Hide",
            "Playlist/AddImageToList",
            "Playlist/RemoveImage",
            "Playlist/Rename",
            "Playlist/SetDescribe",
            "Playlist/SetCover",
            "Playlist/DeleteList",
            "Playlist/SendDevice",
            "Channel/SetCustom",
            "Channel/CleanCustom",
            "Channel/SetCustomGalleryTime",
            "Channel/SetSubscribeGalleryTime",
            "GalleryLikeV2",
            "Channel/MyClockAdd",
            "FollowExpertV2",
            "User/SetUserNewSign",
            "Message/SetConversation",
            // Reading these marks the owner's messages read.
            "Message/GetCommentList",
            "Message/GetLikeList",
            "Message/GetFansList",
        ] {
            assert!(!reads_only(write), "{write}");
        }
    }

    #[test]
    fn the_catalogue_is_read_for_its_reads() {
        let reads: Vec<&str> = catalogue_reads().collect();
        assert!(reads.len() > 150, "{} reads", reads.len());
        assert!(reads.contains(&"Sys/GetConf"));
        assert!(!reads.contains(&"Channel/SetClockConfig"));
    }

    #[test]
    fn a_dry_run_masks_the_token() {
        let s = Session {
            email: "someone@example.com".into(),
            user_id: 100000001,
            token: 100000002,
        };
        let v = masked_request(&s, "Channel/SetClockConfig", &json!({"ClockId": 284})).unwrap();
        assert_eq!(v["Token"], "<session token>");
        assert_eq!(v["ClockId"], 284);
        assert!(!v.to_string().contains("100000002"));
    }

    #[test]
    fn cloud_answers_are_read_by_return_code() {
        let ok = call_outcome("t", json!({"ReturnCode": 0, "ClockId": 5})).unwrap();
        assert_eq!(ok["ClockId"], 5);
        assert!(matches!(
            call_outcome("t", json!({"ReturnCode": 11})),
            Err(CliError::Auth(_))
        ));
        assert!(matches!(
            call_outcome("t", json!({"ReturnCode": 10})),
            Err(CliError::NotFound(_))
        ));
        let Err(e) = call_outcome("t", json!({"ReturnCode": 13, "ReturnMessage": "bad json"}))
        else {
            panic!("ReturnCode 13 is an error")
        };
        assert!(e.message().contains("13: bad json"), "{}", e.message());
        assert!(call_outcome("t", json!({})).is_err());
    }

    #[test]
    fn categories_resolve_by_name() {
        assert_eq!(category_code("Holiday"), Some(17));
        assert_eq!(category_code("nope"), None);
    }
}
