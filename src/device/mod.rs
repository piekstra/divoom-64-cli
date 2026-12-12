//! The Pixoo 64's local HTTP API: one JSON command per POST.
//!
//! Two API revisions exist in the field. Current firmware answers on
//! `http://<ip>:9000/divoom_api`; older firmware on `http://<ip>:80/post`.
//! Both take the same commands and report success as `ReturnCode: 0`
//! (current) or `error_code: 0` (older). See docs/device-api.md.

pub mod discover;
pub mod tools;
pub mod transport;

use std::time::Duration;

use base64::Engine;
use pk_cli_core::{CliError, Reason};
use serde::Serialize;
use serde_json::{json, Value};

use crate::render::scene::{DeviceText, DeviceTextKind};
use crate::render::{color, font::Align, Animation};
use transport::{Transport, TransportMode};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum ApiRevision {
    /// Port 9000, /divoom_api.
    Current,
    /// Port 80, /post.
    Legacy,
}

impl ApiRevision {
    pub fn url(self, host: &str) -> String {
        match self {
            Self::Current => format!("http://{host}:9000/divoom_api"),
            Self::Legacy => format!("http://{host}/post"),
        }
    }
    pub fn parse(s: &str) -> Option<Self> {
        match s {
            "current" | "9000" => Some(Self::Current),
            "legacy" | "80" => Some(Self::Legacy),
            _ => None,
        }
    }
}

pub struct Device {
    pub host: String,
    pub revision: ApiRevision,
    transport: Transport,
    verbose: bool,
}

/// Channel indices the panel's `Channel/SetIndex` takes.
pub const CHANNELS: &[(&str, u32)] =
    &[("clock", 0), ("cloud", 1), ("visualizer", 2), ("custom", 3)];

pub fn channel_name(i: u64) -> String {
    CHANNELS
        .iter()
        .find(|(_, n)| *n as u64 == i)
        .map(|(s, _)| s.to_string())
        .unwrap_or_else(|| format!("channel-{i}"))
}

/// The face on screen. `Channel/GetClockInfo` answers the clock channel's
/// face on every channel: with a custom page showing it answered the clock
/// face chosen before (2026-12-10). So its answer is the face on screen
/// only on the clock channel (0); elsewhere the face is the one just
/// `selected`, or unknown.
pub fn face_showing(index: u64, reported: Option<u64>, selected: Option<u32>) -> Option<u64> {
    if index == 0 {
        reported
    } else {
        selected.map(u64::from)
    }
}

/// The panel's channel, and the face on screen when that is known.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Showing {
    pub index: u64,
    pub brightness: Option<u64>,
    /// See [`face_showing`].
    pub clock_id: Option<u64>,
    /// What `Channel/GetClockInfo` answered: the clock channel's face.
    pub clock_channel_face: Option<u64>,
}

/// `error.reason` of a request that never reached the panel: the
/// connection failed or timed out. An error without it means the panel
/// answered, or may have.
pub const UNREACHABLE: Reason = Reason::Provider("panel_unreachable");

/// How a command reached the panel.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Route {
    /// Its HTTP API on this network.
    Lan,
    /// Divoom's cloud, as the signed-in account.
    Cloud,
}

/// What [`lan_or_cloud`] did.
#[derive(Debug)]
pub enum Routed<T> {
    /// The panel answered on this network.
    Lan(T),
    /// It could not be reached there, for the reason given, and Divoom's
    /// cloud took the command.
    Cloud(CliError),
}

/// Sends a command over this network (`lan`), and through Divoom's cloud
/// (`cloud`) only when the panel could not be reached there, as the Divoom
/// app routes the commands it may send either way (docs/divoom-app.md).
/// A panel that answered, even with an error, is not sent the command
/// again. When both fail, the error gives both reasons, with the cloud's
/// kind (so its exit code) and remedy.
pub fn lan_or_cloud<T>(
    lan: impl FnOnce() -> Result<T, CliError>,
    cloud: impl FnOnce() -> Result<(), CliError>,
) -> Result<Routed<T>, CliError> {
    match lan() {
        Ok(v) => Ok(Routed::Lan(v)),
        Err(e) if e.reason() == Some(UNREACHABLE) => match cloud() {
            Ok(()) => Ok(Routed::Cloud(e)),
            Err(c) => Err(both_failed(&e, c)),
        },
        Err(e) => Err(e),
    }
}

/// The route [`lan_or_cloud`] would take, from `check`, a read over this
/// network that changes nothing: the LAN when the panel answered, the
/// cloud when it could not be reached. When the check failed otherwise
/// (no panel configured, an answer that is not the panel's), the route is
/// not known. The error comes back for any route but the LAN.
pub fn would_route<T>(check: Result<T, CliError>) -> (Option<Route>, Option<CliError>) {
    match check {
        Ok(_) => (Some(Route::Lan), None),
        Err(e) if e.reason() == Some(UNREACHABLE) => (Some(Route::Cloud), Some(e)),
        Err(e) => (None, Some(e)),
    }
}

fn both_failed(lan: &CliError, cloud: CliError) -> CliError {
    let message = format!(
        "the panel did not answer on this network ({}), and Divoom's cloud failed too: {}",
        lan.message(),
        cloud.message()
    );
    let mut e = match cloud.base() {
        CliError::Usage(_) => CliError::Usage(message),
        CliError::Auth(_) => CliError::Auth(message),
        CliError::NotFound(_) => CliError::NotFound(message),
        CliError::ConfirmationRequired(_) => CliError::ConfirmationRequired(message),
        CliError::Keychain(_) => CliError::Keychain(message),
        CliError::Other(_) => CliError::Other(message),
        _ => CliError::Upstream(message),
    };
    if let Some(r) = cloud.reason() {
        e = e.because(r);
    }
    if let Some(r) = cloud.remedy().or(lan.remedy()) {
        e = e.with_remedy(r);
    }
    e
}

impl Device {
    /// `revision` None probes current then legacy.
    pub fn connect(
        host: &str,
        revision: Option<ApiRevision>,
        mode: TransportMode,
        verbose: bool,
    ) -> Result<Self, CliError> {
        let host = &crate::config::valid_host(host)?;
        let transport = Transport::new(mode)?;
        let mut d = Self {
            host: host.to_string(),
            revision: revision.unwrap_or(ApiRevision::Current),
            transport,
            verbose,
        };
        if revision.is_none() {
            d.revision = d.probe()?;
        }
        Ok(d)
    }

    fn probe(&self) -> Result<ApiRevision, CliError> {
        let body = json!({"Command": "Channel/GetIndex"});
        probe_with(&self.host, |url| {
            self.transport.post(url, &body, Duration::from_secs(4))
        })
    }

    pub fn transport_name(&self) -> &'static str {
        self.transport.active()
    }

    /// Send one command; an answer whose code is not 0 is an upstream error.
    pub fn call(&self, body: Value) -> Result<Value, CliError> {
        self.call_with(body, Duration::from_secs(10))
    }

    fn call_with(&self, body: Value, timeout: Duration) -> Result<Value, CliError> {
        let cmd = body["Command"].as_str().unwrap_or("?").to_string();
        if self.verbose {
            eprintln!("→ {cmd}");
        }
        let v = self
            .transport
            .post(&self.revision.url(&self.host), &body, timeout)?;
        check_reply(&cmd, v)
    }

    pub fn raw(&self, command: &str, mut data: Value) -> Result<Value, CliError> {
        if !data.is_object() {
            return Err(CliError::Usage("--data must be a JSON object".into()));
        }
        data["Command"] = Value::String(command.to_string());
        self.call(data)
    }

    pub fn index(&self) -> Result<u64, CliError> {
        let v = self.call(json!({"Command": "Channel/GetIndex"}))?;
        Ok(v["SelectIndex"].as_u64().unwrap_or(0))
    }

    /// Brightness (0-100) and the selected clock face id.
    pub fn clock_info(&self) -> Result<(Option<u64>, Option<u64>), CliError> {
        let v = self.call(json!({"Command": "Channel/GetClockInfo"}))?;
        Ok((v["Brightness"].as_u64(), v["ClockId"].as_u64()))
    }

    /// The channel and face after `selected` was chosen, if one was. While
    /// the clock channel still answers another face, it is read again for
    /// about a second, as the panel may still be switching.
    pub fn showing(&self, selected: Option<u32>) -> Result<Showing, CliError> {
        let mut tries = 0;
        loop {
            let index = self.index()?;
            let (brightness, reported) = self.clock_info()?;
            let settled = index != 0 || selected.is_none_or(|s| reported == Some(u64::from(s)));
            if settled || tries >= 3 {
                return Ok(Showing {
                    index,
                    brightness,
                    clock_id: face_showing(index, reported, selected),
                    clock_channel_face: reported,
                });
            }
            tries += 1;
            std::thread::sleep(Duration::from_millis(300));
        }
    }

    pub fn set_brightness(&self, b: u8) -> Result<(), CliError> {
        self.call(json!({"Command": "Channel/SetBrightness", "Brightness": b.min(100)}))?;
        Ok(())
    }

    pub fn screen(&self, on: bool) -> Result<(), CliError> {
        self.call(json!({"Command": "Channel/OnOffScreen", "OnOff": if on { 1 } else { 0 }}))?;
        Ok(())
    }

    pub fn set_channel(&self, index: u32) -> Result<(), CliError> {
        self.call(json!({"Command": "Channel/SetIndex", "SelectIndex": index}))?;
        Ok(())
    }

    pub fn set_clock(&self, id: u32) -> Result<(), CliError> {
        self.call(json!({"Command": "Channel/SetClockSelectId", "ClockId": id}))?;
        Ok(())
    }

    pub fn set_rotation(&self, quarter_turns: u8) -> Result<(), CliError> {
        self.call(json!({"Command": "Device/SetScreenRotationAngle", "Mode": quarter_turns % 4}))?;
        Ok(())
    }

    pub fn set_mirror(&self, on: bool) -> Result<(), CliError> {
        self.call(json!({"Command": "Device/SetMirrorMode", "Mode": if on { 1 } else { 0 }}))?;
        Ok(())
    }

    /// 24-hour (`true`) or 12-hour time for every clock the panel draws:
    /// its clock faces and the clock in `device_text`. This firmware's
    /// `Channel/GetAllConf` does not report the setting, so it cannot be read back.
    pub fn set_hour_format(&self, h24: bool) -> Result<(), CliError> {
        self.call(json!({"Command": "Device/SetTime24Flag", "Mode": if h24 { 1 } else { 0 }}))?;
        Ok(())
    }

    pub fn sync_time(&self) -> Result<i64, CliError> {
        let now = jiff::Timestamp::now().as_second();
        self.call(json!({"Command": "Device/SetUTC", "Utc": now}))?;
        Ok(now)
    }

    pub fn buzz(&self, on_ms: u32, off_ms: u32, total_ms: u32) -> Result<(), CliError> {
        self.call(json!({"Command": "Device/PlayBuzzer", "ActiveTimeInCycle": on_ms, "OffTimeInCycle": off_ms, "PlayTotalTime": total_ms}))?;
        Ok(())
    }

    pub fn reboot(&self) -> Result<(), CliError> {
        self.call(json!({"Command": "Device/SysReboot"}))?;
        Ok(())
    }

    /// Upload an animation (or a single picture). The panel keeps a running
    /// picture id; resetting it first keeps its memory from filling.
    /// Replace what is on screen: frames, then panel-drawn text on top.
    pub fn present(&self, anim: &Animation, items: &[DeviceText]) -> Result<(), CliError> {
        self.present_unless(anim, items, &|| false).map(|_| ())
    }

    /// [`Self::present`], giving up between frames once `abort` says so.
    /// Returns whether it finished.
    pub fn present_unless(
        &self,
        anim: &Animation,
        items: &[DeviceText],
        abort: &dyn Fn() -> bool,
    ) -> Result<bool, CliError> {
        // Text overlays from an earlier scene would sit on top of the new one.
        let _ = self.clear_text();
        if !self.send_animation_unless(anim, abort)? {
            return Ok(false);
        }
        if !items.is_empty() {
            // Items sent while the panel is still loading the frames are dropped.
            std::thread::sleep(Duration::from_millis(1500));
            self.send_items(items)?;
        }
        Ok(true)
    }

    fn send_animation_unless(
        &self,
        anim: &Animation,
        abort: &dyn Fn() -> bool,
    ) -> Result<bool, CliError> {
        if anim.frames.is_empty() {
            return Err(CliError::Usage("nothing to show: no frames".into()));
        }
        self.call(json!({"Command": "Draw/ResetHttpGifId"}))?;
        let (width, frames) = anim.wire_frames();
        let n = frames.len();
        for (i, f) in frames.iter().enumerate() {
            if abort() {
                return Ok(false);
            }
            let data = base64::engine::general_purpose::STANDARD.encode(f);
            self.call_with(
                json!({
                    "Command": "Draw/SendHttpGif",
                    "PicNum": n,
                    "PicWidth": width,
                    "PicOffset": i,
                    "PicID": 1,
                    "PicSpeed": anim.delay_ms,
                    "PicData": data,
                }),
                Duration::from_secs(15),
            )?;
        }
        Ok(true)
    }

    /// Remove device-drawn text overlays.
    pub fn clear_text(&self) -> Result<(), CliError> {
        self.call(json!({"Command": "Draw/ClearHttpText"}))?;
        Ok(())
    }

    /// One line of device-drawn, optionally scrolling text over the picture.
    #[allow(clippy::too_many_arguments)]
    pub fn send_text(
        &self,
        id: u32,
        text: &str,
        x: u32,
        y: u32,
        width: u32,
        font: u32,
        color: color::Rgb,
        speed_ms: u32,
        align: Align,
    ) -> Result<(), CliError> {
        self.call(json!({
            "Command": "Draw/SendHttpText",
            "TextId": id,
            "x": x,
            "y": y,
            "dir": 0,
            "font": font,
            "TextWidth": width,
            "speed": speed_ms,
            "TextString": text,
            "color": color::hex(color),
            "align": align_code(align),
        }))?;
        Ok(())
    }

    /// Device-rendered live items (clock, date, weather, text).
    pub fn send_items(&self, items: &[DeviceText]) -> Result<(), CliError> {
        if items.is_empty() {
            return Ok(());
        }
        let list: Vec<Value> = items
            .iter()
            .enumerate()
            .map(|(i, d)| {
                let mut v = json!({
                    "TextId": 20 + i,
                    "type": d.kind.code(),
                    "x": d.x,
                    "y": d.y,
                    "dir": 0,
                    "font": d.font.unwrap_or(2),
                    "TextString": "",
                    "TextWidth": d.w.unwrap_or(64 - d.x.min(63)),
                    "Textheight": d.h.unwrap_or_else(|| crate::render::scene::device_font_height(d.font.unwrap_or(2))),
                    "speed": 100,
                    "align": align_code(d.align.unwrap_or(Align::Left)),
                    "color": d.color.as_deref().map(|c| color::parse(c).map(color::hex)).transpose().ok().flatten().unwrap_or_else(|| "#FFFFFF".into()),
                });
                if d.kind == DeviceTextKind::Text {
                    v["TextString"] = json!(d.text.clone().unwrap_or_default());
                }
                v
            })
            .collect();
        self.call(json!({"Command": "Draw/SendHttpItemList", "ItemList": list}))?;
        Ok(())
    }
}

/// The API revision answering at `host`, by `post`ing to each. When
/// neither port took the connection, the error is [`UNREACHABLE`].
fn probe_with(
    host: &str,
    post: impl Fn(&str) -> Result<Value, CliError>,
) -> Result<ApiRevision, CliError> {
    let mut last = None;
    let mut answered = false;
    for rev in [ApiRevision::Current, ApiRevision::Legacy] {
        match post(&rev.url(host)) {
            Ok(v) if v.get("ReturnCode").is_some() || v.get("error_code").is_some() => {
                return Ok(rev)
            }
            Ok(_) => answered = true,
            Err(e) => {
                answered |= e.reason() != Some(UNREACHABLE);
                last = Some(e);
            }
        }
    }
    let e = CliError::Upstream(format!(
        "no Pixoo answered at {host} on port 9000 or 80{}",
        last.map(|e| format!(" ({})", e.message()))
            .unwrap_or_default()
    ))
    .with_remedy("check the panel is on and on this network; `pixoo discover` finds its address");
    Err(if answered { e } else { e.because(UNREACHABLE) })
}

fn align_code(a: Align) -> u32 {
    match a {
        Align::Left => 1,
        Align::Center => 2,
        Align::Right => 3,
    }
}

/// An answer whose code is not 0 is an upstream error.
/// The panel's `ReturnMessage`, with code 1, for a command it has no handler
/// for, whatever its fields.
const UNKNOWN_COMMAND: &str = "Only accept JSON parameters";

fn check_reply(cmd: &str, v: Value) -> Result<Value, CliError> {
    let code = v
        .get("ReturnCode")
        .or_else(|| v.get("error_code"))
        .and_then(Value::as_i64);
    let message = v
        .get("ReturnMessage")
        .and_then(Value::as_str)
        .filter(|m| !m.is_empty());
    match code {
        Some(0) => Ok(v),
        Some(n) => {
            let e = CliError::Upstream(format!(
                "the panel refused {cmd} (code {n}{})",
                message.map(|m| format!(": {m}")).unwrap_or_default()
            ));
            // The panel answers every command it has no handler for this way.
            Err(if n == 1 && message == Some(UNKNOWN_COMMAND) {
                e.with_remedy(format!(
                    "this panel does not take {cmd} on the local network: the name is wrong, or the Divoom app sends it \
                     through Divoom's cloud (docs/device-api.md lists both kinds)"
                ))
            } else {
                e
            })
        }
        None => Err(CliError::Upstream(format!(
            "the panel's answer to {cmd} has no result code: {v}"
        ))),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_face_is_known_on_the_clock_channel_or_when_just_chosen() {
        // The clock channel's face is what shows there.
        assert_eq!(face_showing(0, Some(1000), None), Some(1000));
        assert_eq!(face_showing(0, Some(1000), Some(1061)), Some(1000));
        // On a custom page the panel still answers the clock channel's face.
        assert_eq!(face_showing(3, Some(1000), None), None);
        assert_eq!(face_showing(3, Some(1000), Some(1061)), Some(1061));
        assert_eq!(face_showing(2, None, None), None);
    }

    #[test]
    fn hosts_are_checked_before_any_request() {
        for bad in ["http://x", "a b", ""] {
            let e = Device::connect(
                bad,
                Some(ApiRevision::Current),
                TransportMode::Native,
                false,
            )
            .err()
            .unwrap();
            assert!(matches!(e, CliError::Usage(_)), "{bad}");
        }
    }

    #[test]
    fn replies_are_judged_by_their_code() {
        let index: Value =
            serde_json::from_str(include_str!("../../tests/fixtures/device-get-index.json"))
                .unwrap();
        assert_eq!(
            check_reply("Channel/GetIndex", index).unwrap()["SelectIndex"],
            0
        );
        let clock: Value =
            serde_json::from_str(include_str!("../../tests/fixtures/device-clock-info.json"))
                .unwrap();
        let v = check_reply("Channel/GetClockInfo", clock).unwrap();
        assert!(v["Brightness"].as_u64().is_some() && v["ClockId"].as_u64().is_some());
        assert!(check_reply("x", json!({"error_code": 0})).is_ok());
        let e = check_reply("x", json!({"ReturnCode": 1, "ReturnMessage": "bad"})).unwrap_err();
        assert!(e.message().contains("code 1: bad"), "{}", e.message());
        assert!(e.remedy().is_none());
        let e = check_reply(
            "Alarm/Get",
            json!({"ReturnCode": 1, "ReturnMessage": UNKNOWN_COMMAND}),
        )
        .unwrap_err();
        assert!(
            e.remedy()
                .is_some_and(|r| r.contains("Alarm/Get on the local network")),
            "{:?}",
            e.remedy()
        );
        assert!(check_reply("x", json!({"hello": 1})).is_err());
    }

    fn unreachable_err() -> CliError {
        CliError::Upstream("could not reach the panel at http://192.0.2.2:9000/divoom_api".into())
            .because(UNREACHABLE)
    }

    #[test]
    fn the_cloud_is_tried_only_when_the_panel_cannot_be_reached() {
        use std::cell::Cell;
        let sent = Cell::new(0);
        let cloud = || {
            sent.set(sent.get() + 1);
            Ok(())
        };
        // The panel took it: the cloud is not asked.
        let r = lan_or_cloud(|| Ok(5), cloud).unwrap();
        assert!(matches!(r, Routed::Lan(5)));
        assert_eq!(sent.get(), 0);
        // It refused the command: an answer, so nothing goes to the cloud.
        let refused = lan_or_cloud(
            || check_reply("Channel/SetClockSelectId", json!({"ReturnCode": 1})),
            cloud,
        )
        .unwrap_err();
        assert!(
            refused.message().contains("refused"),
            "{}",
            refused.message()
        );
        assert_eq!(sent.get(), 0);
        // An answer that is not the panel's, too.
        let odd = || Err::<(), _>(CliError::Upstream("answered HTTP 500".into()));
        assert!(lan_or_cloud(odd, cloud).is_err());
        assert_eq!(sent.get(), 0);
        // It could not be reached: the cloud takes it, and the reason is kept.
        match lan_or_cloud::<()>(|| Err(unreachable_err()), cloud).unwrap() {
            Routed::Cloud(why) => assert!(why.message().contains("could not reach")),
            Routed::Lan(_) => panic!("went over the LAN"),
        }
        assert_eq!(sent.get(), 1);
    }

    #[test]
    fn a_dry_run_names_the_route_it_would_take_or_none() {
        assert_eq!(would_route(Ok(3)).0, Some(Route::Lan));
        let (route, why) = would_route::<u64>(Err(unreachable_err()));
        assert_eq!(route, Some(Route::Cloud));
        assert!(why.unwrap().message().contains("could not reach"));
        // No panel to ask, or an answer that is not the panel's: neither
        // route is known, and the dry run still previews.
        let none = CliError::Usage("no panel configured".into());
        let (route, why) = would_route::<u64>(Err(none));
        assert_eq!(route, None);
        assert!(why.is_some());
        let odd = CliError::Upstream("answered HTTP 404".into());
        assert_eq!(would_route::<u64>(Err(odd)).0, None);
    }

    #[test]
    fn when_both_routes_fail_both_are_reported() {
        let signed_out = || {
            Err(CliError::Auth(
                "not signed in to Divoom; run `pixoo --profile <NAME> auth login --account <account>`".into(),
            ))
        };
        let e = lan_or_cloud::<()>(|| Err(unreachable_err()), signed_out).unwrap_err();
        assert!(
            e.message().contains("could not reach the panel")
                && e.message().contains("not signed in"),
            "{}",
            e.message()
        );
        // The cloud's kind sets the exit code.
        assert_eq!(e.exit_code(), 3);
        let down = || {
            Err(CliError::Upstream(
                "Divoom's Channel/SetClockSelectId answered ReturnCode 1".into(),
            ))
        };
        let lan = || Err::<(), _>(unreachable_err().with_remedy("check the panel is on"));
        let e = lan_or_cloud(lan, down).unwrap_err();
        assert_eq!(e.exit_code(), 5);
        assert!(e.message().contains("ReturnCode 1"), "{}", e.message());
        assert_eq!(e.remedy(), Some("check the panel is on"));
    }

    #[test]
    fn the_probe_says_unreachable_only_when_no_port_answered() {
        let host = "192.0.2.2";
        let current = ApiRevision::Current.url(host);
        // Neither port took the connection.
        let e = probe_with(host, |_| Err(unreachable_err())).unwrap_err();
        assert_eq!(e.reason(), Some(UNREACHABLE));
        assert!(e.remedy().is_some());
        // One answered, with something other than a panel's reply.
        let e = probe_with(host, |url| {
            if url == current {
                Err(unreachable_err())
            } else {
                Err(CliError::Upstream("answered HTTP 404".into()))
            }
        })
        .unwrap_err();
        assert_eq!(e.reason(), None);
        let e = probe_with(host, |url| {
            if url == current {
                Ok(json!({"hello": 1}))
            } else {
                Err(unreachable_err())
            }
        })
        .unwrap_err();
        assert_eq!(e.reason(), None);
        // The legacy port answered as a panel.
        let rev = probe_with(host, |url| {
            if url == current {
                Err(unreachable_err())
            } else {
                Ok(json!({"error_code": 0}))
            }
        });
        assert_eq!(rev.unwrap(), ApiRevision::Legacy);
    }

    #[test]
    fn urls_per_revision() {
        assert_eq!(
            ApiRevision::Current.url("192.0.2.2"),
            "http://192.0.2.2:9000/divoom_api"
        );
        assert_eq!(
            ApiRevision::Legacy.url("192.0.2.2"),
            "http://192.0.2.2/post"
        );
    }
}
