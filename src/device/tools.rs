//! The panel's built-in tools (countdown timer, stopwatch, scoreboard, noise
//! meter), its visualizer style and its screen state. The Divoom app sends
//! these commands to the panel over the local network; field names and
//! values are in docs/device-api.md.

use pk_cli_core::CliError;
use serde::Serialize;
use serde_json::{json, Value};

use super::Device;

/// The countdown timer's longest setting: the panel takes minutes and
/// seconds, each 0-59.
pub const TIMER_MAX_SECS: u32 = 59 * 60 + 59;

/// Scoreboard scores run 0-999.
pub const SCORE_MAX: u16 = 999;

/// Built-in visualizer styles, in the app's order: `EqPosition` 0-11. Higher
/// positions are visualizers the owner made in the app.
pub const BUILT_IN_VISUALIZERS: u8 = 12;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct TimerState {
    pub minutes: u64,
    pub seconds: u64,
    pub running: bool,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum StopwatchState {
    Running,
    Stopped,
    Reset,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Scores {
    pub red: u64,
    pub blue: u64,
}

/// What the stopwatch should do: `Tools/SetStopWatch`'s `Status`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StopwatchAction {
    Start,
    Stop,
    Reset,
}

impl StopwatchAction {
    fn status(self) -> u8 {
        match self {
            Self::Stop => 0,
            Self::Start => 1,
            Self::Reset => 2,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TimerAction {
    /// Count down this many seconds.
    Start(u32),
    Stop,
}

/// One use of a tool: an action, or `None` to read its state.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ToolRequest {
    Timer(Option<TimerAction>),
    Stopwatch(Option<StopwatchAction>),
    Scoreboard {
        red: Option<u16>,
        blue: Option<u16>,
        reset: bool,
    },
    /// Turn the noise meter on (`true`) or off.
    NoiseMeter(Option<bool>),
    /// Switch to the visualizer channel, in this style if given.
    Visualizer(Option<u8>),
}

impl ToolRequest {
    /// Parse `pixoo_settings`' `tool`: `timer 5m` (or `timer stop`),
    /// `stopwatch start|stop|reset`, `scoreboard 3-2` (or `scoreboard reset`;
    /// `scores` works too),
    /// `noise on|off`, `visualizer` or `visualizer 3`. Checked before
    /// anything is sent.
    pub fn parse(s: &str) -> Result<Self, CliError> {
        let usage = |m: String| CliError::Usage(m);
        let (name, arg) = s.trim().split_once(' ').unwrap_or((s.trim(), ""));
        let arg = arg.trim();
        Ok(match name {
            "timer" => Self::Timer(Some(match arg {
                "stop" => TimerAction::Stop,
                d => TimerAction::Start(parse_duration(d)?),
            })),
            "stopwatch" => Self::Stopwatch(Some(match arg {
                "start" => StopwatchAction::Start,
                "stop" => StopwatchAction::Stop,
                "reset" => StopwatchAction::Reset,
                other => return Err(usage(format!("stopwatch takes start, stop or reset, not `{other}`"))),
            })),
            "scoreboard" | "scores" if arg == "reset" => Self::Scoreboard { red: None, blue: None, reset: true },
            "scoreboard" | "scores" => {
                let bad = || usage(format!("scoreboard takes red-blue, each 0-{SCORE_MAX} (scoreboard 3-2), or reset; not `{arg}`"));
                let (r, b) = arg.split_once('-').ok_or_else(bad)?;
                let side = |n: &str| n.trim().parse::<u16>().ok().filter(|n| *n <= SCORE_MAX).ok_or_else(bad);
                Self::Scoreboard { red: Some(side(r)?), blue: Some(side(b)?), reset: false }
            }
            "noise" => Self::NoiseMeter(Some(match arg {
                "on" => true,
                "off" => false,
                other => return Err(usage(format!("noise takes on or off, not `{other}`"))),
            })),
            "visualizer" if arg.is_empty() => Self::Visualizer(None),
            "visualizer" => Self::Visualizer(Some(arg.parse().map_err(|_| {
                usage(format!("visualizer takes a style, 0-255, not `{arg}`"))
            })?)),
            other => {
                return Err(usage(format!(
                    "`{other}` is not a tool: timer 5m, timer stop, stopwatch start, scoreboard 3-2, noise on or visualizer 3"
                )))
            }
        })
    }

    /// Whether this brings the tool onto the panel's screen. Reading the
    /// timer or the scoreboard brings it up, as setting it does, and the
    /// stopwatch is taken to as well (docs/device-api.md), so every request
    /// for those three shows the tool.
    pub fn shows(&self) -> bool {
        match self {
            Self::Timer(_) | Self::Stopwatch(_) | Self::Scoreboard { .. } => true,
            Self::NoiseMeter(on) => *on == Some(true),
            Self::Visualizer(_) => true,
        }
    }

    /// The tool's screen name, as the daemon's `/hold` and the output schema take it.
    pub fn screen(&self) -> &'static str {
        match self {
            Self::Timer(_) => "timer",
            Self::Stopwatch(_) => "stopwatch",
            Self::Scoreboard { .. } => "scoreboard",
            Self::NoiseMeter(_) => "noise-meter",
            Self::Visualizer(_) => "visualizer",
        }
    }
}

/// A countdown length: `90`, `90s`, `5m`, `5m30s` or `5:30`. 1 second to
/// 59:59, the panel's range.
pub fn parse_duration(s: &str) -> Result<u32, CliError> {
    let bad = || {
        CliError::Usage(format!(
            "`{s}` is not a duration: write 90, 90s, 5m, 5m30s or 5:30"
        ))
    };
    let t = s.trim().to_ascii_lowercase();
    let out_of_range = || CliError::Usage(format!("the timer runs 1 second to 59:59, not `{s}`"));
    // Minutes past 59 are refused before they are multiplied, so no input
    // can overflow into a valid-looking length.
    let minutes_and = |m: &str, sec: u32| -> Result<u32, CliError> {
        let m: u32 = m.parse().map_err(|_| bad())?;
        if sec > 59 {
            return Err(bad());
        }
        if m > 59 {
            return Err(out_of_range());
        }
        Ok(m * 60 + sec)
    };
    let secs = if let Some((m, sec)) = t.split_once(':') {
        minutes_and(m, sec.parse().map_err(|_| bad())?)?
    } else if let Some((m, rest)) = t.split_once('m') {
        let sec = match rest.strip_suffix('s').unwrap_or(rest) {
            "" => 0,
            n => n.parse().map_err(|_| bad())?,
        };
        minutes_and(m, sec)?
    } else {
        t.strip_suffix('s')
            .unwrap_or(&t)
            .parse()
            .map_err(|_| bad())?
    };
    if secs == 0 || secs > TIMER_MAX_SECS {
        return Err(out_of_range());
    }
    Ok(secs)
}

impl TimerState {
    /// The time left, to stop the countdown where it is: `Tools/SetTimer`
    /// always carries a time.
    pub fn left_secs(&self) -> u32 {
        let secs = self.minutes.saturating_mul(60).saturating_add(self.seconds);
        u32::try_from(secs).unwrap_or(u32::MAX).min(TIMER_MAX_SECS)
    }
}

impl Scores {
    /// The scores to send when only some sides are named: the others keep
    /// theirs.
    pub fn with(&self, red: Option<u16>, blue: Option<u16>) -> (u16, u16) {
        let keep = |n: u64| u16::try_from(n).unwrap_or(SCORE_MAX).min(SCORE_MAX);
        (
            red.unwrap_or(keep(self.red)),
            blue.unwrap_or(keep(self.blue)),
        )
    }
}

// The bodies of the tool writes, apart from sending them so a test can check
// every field name and value.

fn timer_body(secs: u32, start: bool) -> Value {
    let secs = secs.min(TIMER_MAX_SECS);
    json!({"Command": "Tools/SetTimer", "Minute": secs / 60, "Second": secs % 60, "Status": u8::from(start)})
}

fn stopwatch_body(action: StopwatchAction) -> Value {
    json!({"Command": "Tools/SetStopWatch", "Status": action.status()})
}

fn scores_body(red: u16, blue: u16) -> Value {
    json!({"Command": "Tools/SetScoreBoard", "RedScore": red.min(SCORE_MAX), "BlueScore": blue.min(SCORE_MAX)})
}

fn noise_body(on: bool) -> Value {
    json!({"Command": "Tools/SetNoiseStatus", "NoiseStatus": u8::from(on)})
}

fn visualizer_body(position: u8) -> Value {
    json!({"Command": "Channel/SetEqPosition", "EqPosition": position})
}

fn timer_state(v: &Value) -> TimerState {
    TimerState {
        minutes: v["Minute"].as_u64().unwrap_or(0),
        seconds: v["Second"].as_u64().unwrap_or(0),
        running: v["Status"].as_u64().unwrap_or(0) != 0,
    }
}

fn stopwatch_state(v: &Value) -> StopwatchState {
    match v["Status"].as_u64() {
        Some(1) => StopwatchState::Running,
        Some(2) => StopwatchState::Reset,
        _ => StopwatchState::Stopped,
    }
}

fn scores(v: &Value) -> Scores {
    Scores {
        red: v["RedScore"].as_u64().unwrap_or(0),
        blue: v["BlueScore"].as_u64().unwrap_or(0),
    }
}

/// The noise meter is on only at `NoiseStatus` 1. The app sets 0 to turn it
/// off, and the panel has been seen to report 2 while it was off.
fn noise_on(v: &Value) -> bool {
    v["NoiseStatus"].as_u64() == Some(1)
}

impl Device {
    /// Start a countdown of `secs` seconds, or stop the running one.
    pub fn set_timer(&self, secs: u32, start: bool) -> Result<(), CliError> {
        self.call(timer_body(secs, start))?;
        Ok(())
    }

    pub fn timer(&self) -> Result<TimerState, CliError> {
        Ok(timer_state(
            &self.call(json!({"Command": "Tools/GetTimer"}))?,
        ))
    }

    pub fn set_stopwatch(&self, action: StopwatchAction) -> Result<(), CliError> {
        self.call(stopwatch_body(action))?;
        Ok(())
    }

    pub fn stopwatch(&self) -> Result<StopwatchState, CliError> {
        Ok(stopwatch_state(
            &self.call(json!({"Command": "Tools/GetStopWatch"}))?,
        ))
    }

    pub fn set_scores(&self, red: u16, blue: u16) -> Result<(), CliError> {
        self.call(scores_body(red, blue))?;
        Ok(())
    }

    pub fn scores(&self) -> Result<Scores, CliError> {
        Ok(scores(
            &self.call(json!({"Command": "Tools/GetScoreBoard"}))?,
        ))
    }

    /// The noise meter shows the room's loudness from the panel's microphone.
    pub fn set_noise_meter(&self, on: bool) -> Result<(), CliError> {
        self.call(noise_body(on))?;
        Ok(())
    }

    pub fn noise_meter(&self) -> Result<bool, CliError> {
        Ok(noise_on(
            &self.call(json!({"Command": "Tools/GetNoiseStatus"}))?,
        ))
    }

    /// Choose the visualizer channel's style: 0-11 built in, then the
    /// owner's own.
    pub fn set_visualizer_style(&self, position: u8) -> Result<(), CliError> {
        self.call(visualizer_body(position))?;
        Ok(())
    }

    pub fn visualizer_style(&self) -> Result<Option<u64>, CliError> {
        Ok(self.call(json!({"Command": "Channel/GetEqPosition"}))?["EqPosition"].as_u64())
    }

    /// Whether the display is on.
    pub fn screen_on(&self) -> Result<Option<bool>, CliError> {
        Ok(
            self.call(json!({"Command": "Channel/GetOnOffScreen"}))?["OnOff"]
                .as_u64()
                .map(|n| n != 0),
        )
    }

    /// The tool states `status` reads: see [`status_tools`].
    pub fn tool_states(&self) -> Value {
        status_tools(|body| self.call(body))
    }
}

/// The tool states `status` may read: the noise meter and the visualizer
/// style. Reading the timer or the scoreboard brings that tool up on the
/// panel, so a status check would change what is showing
/// (docs/device-api.md); those, and the stopwatch, are read only by their
/// own commands. A read that fails is left out, so one slow answer does not
/// hide the rest.
fn status_tools(call: impl Fn(Value) -> Result<Value, CliError>) -> Value {
    let mut v = json!({});
    if let Ok(r) = call(json!({"Command": "Tools/GetNoiseStatus"})) {
        v["noise_meter"] = json!(if noise_on(&r) { "on" } else { "off" });
    }
    if let Ok(r) = call(json!({"Command": "Channel/GetEqPosition"})) {
        if let Some(style) = r["EqPosition"].as_u64() {
            v["visualizer_style"] = json!(style);
        }
    }
    v
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn status_reads_no_tool_that_takes_over_the_screen() {
        // Reading the timer and then the scoreboard put each on the panel
        // over a scene (docs/device-api.md), so status must not send them.
        let sent = std::cell::RefCell::new(Vec::new());
        let v = status_tools(|body| {
            let command = body["Command"].as_str().unwrap().to_string();
            sent.borrow_mut().push(command.clone());
            Ok(match command.as_str() {
                "Tools/GetNoiseStatus" => fixture("device-get-noise-status.json"),
                "Channel/GetEqPosition" => fixture("device-get-eq-position.json"),
                other => panic!("status sent {other}"),
            })
        });
        assert_eq!(
            *sent.borrow(),
            ["Tools/GetNoiseStatus", "Channel/GetEqPosition"]
        );
        assert!(v["noise_meter"].is_string(), "{v}");
        assert!(v["visualizer_style"].is_u64(), "{v}");
        for tool in ["timer", "stopwatch", "scoreboard"] {
            assert!(v.get(tool).is_none(), "{v}");
        }
    }

    fn fixture(name: &str) -> Value {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("tests/fixtures")
            .join(name);
        let v: Value = serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
        super::super::check_reply(v["Command"].as_str().unwrap(), v.clone()).unwrap()
    }

    #[test]
    fn durations_read_as_people_write_them() {
        for (s, secs) in [
            ("90", 90),
            ("90s", 90),
            ("5m", 300),
            ("5m30s", 330),
            ("5m30", 330),
            ("5:30", 330),
            (" 1M ", 60),
            ("59:59", TIMER_MAX_SECS),
        ] {
            assert_eq!(parse_duration(s).unwrap(), secs, "{s}");
        }
        for s in [
            "0",
            "0:00",
            "60:00",
            "1:60",
            "5m60s",
            "",
            "m",
            "5h",
            "-1",
            "1.5m",
            // Each would overflow a u32 if the minutes were multiplied first.
            "99999999m",
            "71582789:00",
        ] {
            assert!(
                matches!(parse_duration(s), Err(CliError::Usage(_))),
                "{s} should be refused"
            );
        }
        // The largest minutes a u32 holds, and one past it.
        for s in [
            format!("{}:00", u32::MAX),
            format!("{}m", u64::from(u32::MAX) + 1),
        ] {
            assert!(
                matches!(parse_duration(&s), Err(CliError::Usage(_))),
                "{s} should be refused"
            );
        }
    }

    #[test]
    fn tool_writes_carry_the_fields_divoom_documents() {
        assert_eq!(
            timer_body(330, true),
            json!({"Command": "Tools/SetTimer", "Minute": 5, "Second": 30, "Status": 1})
        );
        assert_eq!(
            timer_body(TIMER_MAX_SECS + 1, false),
            json!({"Command": "Tools/SetTimer", "Minute": 59, "Second": 59, "Status": 0})
        );
        for (a, status) in [
            (StopwatchAction::Start, 1),
            (StopwatchAction::Stop, 0),
            (StopwatchAction::Reset, 2),
        ] {
            assert_eq!(
                stopwatch_body(a),
                json!({"Command": "Tools/SetStopWatch", "Status": status})
            );
        }
        assert_eq!(
            scores_body(1000, 3),
            json!({"Command": "Tools/SetScoreBoard", "RedScore": 999, "BlueScore": 3})
        );
        assert_eq!(
            noise_body(true),
            json!({"Command": "Tools/SetNoiseStatus", "NoiseStatus": 1})
        );
        assert_eq!(
            noise_body(false),
            json!({"Command": "Tools/SetNoiseStatus", "NoiseStatus": 0})
        );
        assert_eq!(
            visualizer_body(4),
            json!({"Command": "Channel/SetEqPosition", "EqPosition": 4})
        );
    }

    #[test]
    fn stopping_keeps_the_time_left_and_an_unnamed_side_keeps_its_score() {
        let t = |minutes, seconds| TimerState {
            minutes,
            seconds,
            running: true,
        };
        assert_eq!(t(4, 12).left_secs(), 252);
        assert_eq!(t(0, 0).left_secs(), 0);
        assert_eq!(t(u64::MAX, 59).left_secs(), TIMER_MAX_SECS);

        let now = Scores { red: 7, blue: 3 };
        assert_eq!(now.with(Some(8), None), (8, 3));
        assert_eq!(now.with(None, Some(4)), (7, 4));
        assert_eq!(now.with(Some(0), Some(0)), (0, 0));
        assert_eq!(
            Scores { red: 5000, blue: 1 }.with(None, Some(2)),
            (SCORE_MAX, 2)
        );
    }

    #[test]
    fn the_settings_tool_field_parses_or_is_refused() {
        let p = |s| ToolRequest::parse(s);
        assert_eq!(
            p("timer 5m").unwrap(),
            ToolRequest::Timer(Some(TimerAction::Start(300)))
        );
        assert_eq!(
            p(" timer  stop ").unwrap(),
            ToolRequest::Timer(Some(TimerAction::Stop))
        );
        assert_eq!(
            p("stopwatch reset").unwrap(),
            ToolRequest::Stopwatch(Some(StopwatchAction::Reset))
        );
        assert_eq!(
            p("scoreboard 3-12").unwrap(),
            ToolRequest::Scoreboard {
                red: Some(3),
                blue: Some(12),
                reset: false
            }
        );
        assert_eq!(
            p("scoreboard reset").unwrap(),
            ToolRequest::Scoreboard {
                red: None,
                blue: None,
                reset: true
            }
        );
        assert_eq!(
            p("noise off").unwrap(),
            ToolRequest::NoiseMeter(Some(false))
        );
        assert_eq!(
            p("scores 1-0").unwrap(),
            ToolRequest::Scoreboard {
                red: Some(1),
                blue: Some(0),
                reset: false
            },
            "`scores` is kept as another name"
        );
        assert_eq!(p("visualizer").unwrap(), ToolRequest::Visualizer(None));
        assert_eq!(p("visualizer 3").unwrap(), ToolRequest::Visualizer(Some(3)));
        for bad in [
            "timer",
            "timer 2h",
            "stopwatch lap",
            "stopwatch",
            "scores 3",
            "scores 1000-1",
            "scores a-b",
            "noise loud",
            "visualizer 256",
            "visualizer x",
            "alarm 7:00",
            "",
        ] {
            assert!(
                matches!(p(bad), Err(CliError::Usage(_))),
                "{bad:?} should be refused"
            );
        }
    }

    #[test]
    fn only_requests_that_bring_a_tool_on_screen_hold_the_daemon() {
        // Any request for the timer, stopwatch or scoreboard reads it, and
        // reading brings it up; `timer stop` reads the time left first.
        let scoreboard = |reset| ToolRequest::Scoreboard {
            red: None,
            blue: None,
            reset,
        };
        for req in [
            ToolRequest::Timer(Some(TimerAction::Start(60))),
            ToolRequest::Timer(Some(TimerAction::Stop)),
            ToolRequest::Timer(None),
            ToolRequest::Stopwatch(Some(StopwatchAction::Stop)),
            ToolRequest::Stopwatch(None),
            scoreboard(true),
            scoreboard(false),
            ToolRequest::NoiseMeter(Some(true)),
            ToolRequest::Visualizer(None),
        ] {
            assert!(req.shows(), "{}", req.screen());
        }
        assert!(!ToolRequest::NoiseMeter(Some(false)).shows());
        assert!(!ToolRequest::NoiseMeter(None).shows());
    }

    #[test]
    fn tool_answers_read_from_captured_replies() {
        assert_eq!(
            timer_state(&fixture("device-get-timer.json")),
            TimerState {
                minutes: 1,
                seconds: 0,
                running: false
            }
        );
        assert_eq!(
            stopwatch_state(&fixture("device-get-stopwatch.json")),
            StopwatchState::Reset
        );
        assert_eq!(
            scores(&fixture("device-get-scoreboard.json")),
            Scores { red: 0, blue: 0 }
        );
        assert!(!noise_on(&fixture("device-get-noise-status.json")));
        assert_eq!(
            fixture("device-get-eq-position.json")["EqPosition"].as_u64(),
            Some(0)
        );
        assert_eq!(
            fixture("device-get-onoff-screen.json")["OnOff"].as_u64(),
            Some(1)
        );
    }

    #[test]
    fn states_map_every_status() {
        assert!(timer_state(&json!({"Minute": 2, "Second": 5, "Status": 1})).running);
        assert_eq!(
            stopwatch_state(&json!({"Status": 1})),
            StopwatchState::Running
        );
        assert_eq!(
            stopwatch_state(&json!({"Status": 0})),
            StopwatchState::Stopped
        );
        assert_eq!(stopwatch_state(&json!({})), StopwatchState::Stopped);
        assert!(noise_on(&json!({"NoiseStatus": 1})));
        assert!(!noise_on(&json!({"NoiseStatus": 0})));
        assert_eq!(StopwatchAction::Start.status(), 1);
        assert_eq!(StopwatchAction::Stop.status(), 0);
        assert_eq!(StopwatchAction::Reset.status(), 2);
    }
}
