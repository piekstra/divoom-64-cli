//! Reading the camera with ffmpeg: directly, or through Terminal when the
//! app this runs in may not use the camera.
//!
//! macOS asks the user once whether an app may use the camera, and stops
//! (SIGABRT) a process whose app cannot ask: one without a camera usage
//! description, such as a terminal host made for agents. Terminal can ask,
//! so the capture is written as a `.command` script, opened in Terminal, and
//! waited on through the file it writes when ffmpeg ends. Nothing here asks
//! twice: one attempt each way, and waiting watches files, never the camera.

use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, ExitStatus, Stdio};
use std::time::{Duration, Instant};

use pk_cli_core::CliError;
use serde::Serialize;

/// The size and rate the camera is opened at.
pub const VIDEO_SIZE: (u32, u32) = (1280, 720);
const CAMERA_FPS: &str = "30";
/// With no frame by then, macOS is probably asking whether the app may use
/// the camera.
const PROMPT_AFTER: Duration = Duration::from_secs(20);
/// Waiting allows this much beyond the capture's own length.
pub const SLACK: Duration = Duration::from_secs(60);
const POLL: Duration = Duration::from_millis(250);

/// How the camera was reached.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Route {
    /// ffmpeg run by this process.
    Direct,
    /// ffmpeg run in a Terminal window, which has the camera permission.
    Terminal,
}

/// One capture: `seconds` of the camera at `fps` frames a second into
/// `frames_dir` as `frame-0001.jpg`…, with `work_dir` for the Terminal
/// route's script and log.
pub struct Request {
    pub ffmpeg: PathBuf,
    pub camera: String,
    pub seconds: f64,
    pub fps: f64,
    pub frames_dir: PathBuf,
    pub work_dir: PathBuf,
}

/// How one attempt ended.
enum Outcome {
    Done,
    /// The camera was refused: macOS stopped ffmpeg, or ffmpeg said it is
    /// not allowed to use it.
    Refused(String),
    Failed(String),
    /// The time ran out; frames may have arrived before it did.
    TimedOut,
}

fn no_ffmpeg(why: String) -> CliError {
    CliError::Other(why).with_remedy(
        "install ffmpeg (macOS: `brew install ffmpeg`; Debian or Ubuntu: `apt install ffmpeg`), \
         or set PIXOO_FFMPEG to one",
    )
}

/// The installed ffmpeg (`PIXOO_FFMPEG`, else `ffmpeg` on the PATH), as an
/// absolute path, so a Terminal window with another PATH runs the same one.
pub fn ffmpeg() -> Result<PathBuf, CliError> {
    let program = crate::render::media::ffmpeg_program();
    Command::new(&program)
        .arg("-version")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map_err(|e| no_ffmpeg(format!("cannot run {}: {e}", program.display())))?;
    Ok(absolute(&program).unwrap_or(program))
}

fn absolute(program: &Path) -> Option<PathBuf> {
    if program.components().count() > 1 {
        return std::fs::canonicalize(program).ok();
    }
    std::env::split_paths(&std::env::var_os("PATH")?)
        .map(|d| d.join(program))
        .find(|p| p.is_file())
}

/// A camera as `--camera` or config `observe.camera` names it: its index,
/// or its name as the camera list shows it (on Linux, a device path).
pub fn valid_camera(s: &str) -> Result<String, String> {
    let s = s.trim();
    if s.is_empty() || s.contains(':') || s.chars().any(char::is_control) {
        return Err(format!(
            "`{s}` is not a camera: give its index or its name from `pixoo observe --list-cameras`"
        ));
    }
    Ok(s.to_string())
}

/// ffmpeg's input arguments for `camera`.
fn input(camera: &str) -> Vec<String> {
    let size = format!("{}x{}", VIDEO_SIZE.0, VIDEO_SIZE.1);
    let (format, device) = if cfg!(target_os = "macos") {
        ("avfoundation", format!("{camera}:none"))
    } else if camera.chars().all(|c| c.is_ascii_digit()) {
        ("v4l2", format!("/dev/video{camera}"))
    } else {
        ("v4l2", camera.to_string())
    };
    [
        "-f",
        format,
        "-framerate",
        CAMERA_FPS,
        "-video_size",
        &size,
        "-i",
        &device,
    ]
    .map(String::from)
    .to_vec()
}

fn args(r: &Request) -> Vec<String> {
    let mut a: Vec<String> = ["-hide_banner", "-loglevel", "error", "-nostdin"]
        .map(String::from)
        .to_vec();
    a.extend(input(&r.camera));
    a.extend(
        [
            "-t".to_string(),
            format!("{:.2}", r.seconds),
            "-vf".to_string(),
            format!("fps={}", r.fps),
            "-q:v".to_string(),
            "4".to_string(),
            "-y".to_string(),
        ]
        .into_iter()
        .chain([r.frames_dir.join("frame-%04d.jpg").display().to_string()]),
    );
    a
}

/// The frame files in `dir` (`frame-NNNN.jpg`), in order.
pub fn frame_files(dir: &Path) -> Vec<PathBuf> {
    let mut v: Vec<PathBuf> = std::fs::read_dir(dir)
        .map(|rd| {
            rd.filter_map(|e| e.ok().map(|e| e.path()))
                .filter(|p| {
                    p.file_name()
                        .and_then(|n| n.to_str())
                        .is_some_and(|n| n.starts_with("frame-") && n.ends_with(".jpg"))
                })
                .collect()
        })
        .unwrap_or_default();
    v.sort();
    v
}

/// Read the camera into `r.frames_dir`. Tries ffmpeg directly; when macOS
/// refuses this app the camera, runs it in Terminal instead, saying so on
/// stderr. Waits at most the capture's length plus a minute.
pub fn capture(r: &Request, quiet: bool) -> Result<Route, CliError> {
    let limit = Duration::from_secs_f64(r.seconds) + SLACK;
    match direct(r, limit)? {
        Outcome::Done => Ok(Route::Direct),
        Outcome::Refused(why) if cfg!(target_os = "macos") => {
            if !quiet {
                eprintln!(
                    "this app may not use the camera ({why}); reading it through Terminal, which may"
                );
            }
            clear_frames(&r.frames_dir);
            match via_terminal(r, limit)? {
                Outcome::Done => Ok(Route::Terminal),
                Outcome::Refused(why) => Err(refused_in_terminal(&why)),
                Outcome::Failed(why) => Err(failed(&why)),
                Outcome::TimedOut => timed_out(r, limit, Route::Terminal, quiet),
            }
        }
        Outcome::Refused(why) => Err(CliError::Other(format!(
            "ffmpeg may not read the camera: {why}"
        ))),
        Outcome::Failed(why) => Err(failed(&why)),
        Outcome::TimedOut => timed_out(r, limit, Route::Direct, quiet),
    }
}

/// The time ran out and ffmpeg was stopped: frames that came are used, with
/// a note; none is an error. The newest is dropped, as ffmpeg may have been
/// stopped writing it.
fn timed_out(r: &Request, limit: Duration, route: Route, quiet: bool) -> Result<Route, CliError> {
    let mut frames = frame_files(&r.frames_dir);
    if let Some(newest) = frames.pop() {
        let _ = std::fs::remove_file(newest);
    }
    if frames.is_empty() {
        let who = match route {
            Route::Terminal => "Terminal",
            Route::Direct => "the app this runs in",
        };
        return Err(
            CliError::Other(format!("no frame from the camera in {} s", limit.as_secs()))
                .with_remedy(format!(
            "macOS may be asking whether {who} may use the camera: answer it on the Mac, or turn \
             {who} on under System Settings > Privacy & Security > Camera, then run this again"
        )),
        );
    }
    if !quiet {
        eprintln!(
            "the camera ran past {} s and was stopped; using the {} frames it gave",
            limit.as_secs(),
            frames.len()
        );
    }
    Ok(route)
}

fn refused_in_terminal(why: &str) -> CliError {
    CliError::Other(format!("Terminal may not use the camera: {why}")).with_remedy(
        "turn Terminal on under System Settings > Privacy & Security > Camera, then run this again",
    )
}

fn failed(why: &str) -> CliError {
    let lower = why.to_ascii_lowercase();
    if lower.contains("invalid device index") || lower.contains("device not found") {
        return CliError::NotFound(format!("no such camera: {why}"))
            .with_remedy("`pixoo observe --list-cameras` lists them");
    }
    if lower.contains("not supported by the device") {
        return CliError::Other(format!(
            "the camera cannot give {}x{} at {CAMERA_FPS} fps: {why}",
            VIDEO_SIZE.0, VIDEO_SIZE.1
        ))
        .with_remedy("choose another camera with --camera");
    }
    CliError::Other(format!("ffmpeg could not read the camera: {why}"))
}

fn clear_frames(dir: &Path) {
    for f in frame_files(dir) {
        let _ = std::fs::remove_file(f);
    }
}

/// What ffmpeg said, its last few lines on one line.
fn said(text: &str) -> String {
    let lines: Vec<&str> = text
        .lines()
        .map(str::trim)
        .filter(|l| !l.is_empty())
        .collect();
    let tail = &lines[lines.len().saturating_sub(3)..];
    if tail.is_empty() {
        "no message".into()
    } else {
        tail.join(" / ")
    }
}

/// Whether ffmpeg's words or its end say the camera was refused.
fn refused(code: Option<i32>, signal: Option<i32>, text: &str) -> Option<String> {
    let lower = text.to_ascii_lowercase();
    if signal == Some(6) || code == Some(134) {
        return Some("macOS stopped ffmpeg (SIGABRT) for want of camera permission".into());
    }
    // Not a bare "permission": "Permission denied" writing the frames is
    // a folder's problem, not the camera's.
    let words = [
        "not authorized",
        "not authorised",
        "failed to create av capture input device",
    ];
    words.iter().any(|w| lower.contains(w)).then(|| said(text))
}

fn ended(status: ExitStatus, text: &str) -> Outcome {
    #[cfg(unix)]
    let signal = std::os::unix::process::ExitStatusExt::signal(&status);
    #[cfg(not(unix))]
    let signal = None;
    if let Some(why) = refused(status.code(), signal, text) {
        return Outcome::Refused(why);
    }
    if status.success() {
        Outcome::Done
    } else {
        Outcome::Failed(said(text))
    }
}

/// Says once, after `PROMPT_AFTER` with no frame yet, that macOS is probably
/// asking for the camera.
struct PromptNote {
    start: Instant,
    who: &'static str,
    said: bool,
}

impl PromptNote {
    fn check(&mut self, frames_dir: &Path) {
        if !self.said && self.start.elapsed() >= PROMPT_AFTER && frame_files(frames_dir).is_empty()
        {
            eprintln!(
                "no frame yet after {} s: macOS is probably asking whether {} may use the camera; \
                 the owner has to answer it on the Mac",
                PROMPT_AFTER.as_secs(),
                self.who
            );
            self.said = true;
        }
    }
}

fn direct(r: &Request, limit: Duration) -> Result<Outcome, CliError> {
    let mut child = Command::new(&r.ffmpeg)
        .args(args(r))
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| no_ffmpeg(format!("cannot run {}: {e}", r.ffmpeg.display())))?;
    let mut stderr = child.stderr.take().expect("stderr is piped at the spawn");
    let drain = std::thread::spawn(move || {
        let mut s = String::new();
        let _ = stderr.read_to_string(&mut s);
        s
    });
    let mut note = PromptNote {
        start: Instant::now(),
        who: "the app this runs in",
        said: false,
    };
    let status = loop {
        if let Some(s) = child
            .try_wait()
            .map_err(|e| CliError::Other(format!("waiting for ffmpeg: {e}")))?
        {
            break Some(s);
        }
        if note.start.elapsed() >= limit {
            let _ = child.kill();
            let _ = child.wait();
            break None;
        }
        note.check(&r.frames_dir);
        std::thread::sleep(POLL);
    };
    let text = drain.join().unwrap_or_default();
    Ok(match status {
        Some(s) => ended(s, &text),
        None => Outcome::TimedOut,
    })
}

/// Single-quoted for sh.
fn sh_quote(s: &str) -> String {
    format!("'{}'", s.replace('\'', r"'\''"))
}

/// The script Terminal runs: nothing when `pixoo` has given up waiting
/// (`cancel`), else ffmpeg in the background so its process id can be kept,
/// then its exit status written to `done` (through a rename, so `done` is
/// never read half-written).
fn script(r: &Request, ctl: &Path) -> String {
    let q = |p: &Path| sh_quote(&p.display().to_string());
    let mut cmd = vec![q(&r.ffmpeg)];
    cmd.extend(args(r).iter().map(|a| sh_quote(a)));
    format!(
        "#!/bin/sh\n\
         # Written by `pixoo observe`: reads the camera from Terminal, which may use it.\n\
         [ -e {} ] && exit 0\n\
         {} 2> {} &\n\
         echo $! > {}\n\
         wait $!\n\
         echo \"exit=$?\" > {} && mv {} {}\n",
        q(&ctl.join("cancel")),
        cmd.join(" "),
        q(&ctl.join("ffmpeg.log")),
        q(&ctl.join("pid")),
        q(&ctl.join("done.part")),
        q(&ctl.join("done.part")),
        q(&ctl.join("done")),
    )
}

/// A new, empty `dir` that only this user may open, in place of anything
/// there before (a symbolic link is removed, not followed).
fn fresh_private_dir(dir: &Path) -> std::io::Result<()> {
    match std::fs::symlink_metadata(dir) {
        Ok(m) if m.is_dir() => std::fs::remove_dir_all(dir)?,
        Ok(_) => std::fs::remove_file(dir)?,
        Err(_) => {}
    }
    let mut b = std::fs::DirBuilder::new();
    #[cfg(unix)]
    std::os::unix::fs::DirBuilderExt::mode(&mut b, 0o700);
    b.create(dir)
}

/// Write `text` to `path`, a file that must not exist yet, runnable by
/// this user alone.
fn write_new_script(path: &Path, text: &str) -> std::io::Result<()> {
    let mut o = std::fs::OpenOptions::new();
    o.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut o, 0o700);
    std::io::Write::write_all(&mut o.open(path)?, text.as_bytes())
}

/// How long to wait for the script to finish after stopping ffmpeg.
const STOP_GRACE: Duration = Duration::from_secs(5);

fn via_terminal(r: &Request, limit: Duration) -> Result<Outcome, CliError> {
    // Terminal runs the script as this user: it goes into a folder made new
    // for it, that no one else may write to, as a new file.
    let ctl = r.work_dir.join(".capture");
    let io = |e: std::io::Error| CliError::Other(format!("writing {}: {e}", ctl.display()));
    fresh_private_dir(&ctl).map_err(io)?;
    let path = ctl.join("capture.command");
    write_new_script(&path, &script(r, &ctl)).map_err(io)?;
    let opened = Command::new("open")
        .args(["-g", "-a", "Terminal"])
        .arg(&path)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .output()
        .map_err(|e| CliError::Other(format!("opening Terminal: {e}")))?;
    if !opened.status.success() {
        return Err(CliError::Other(format!(
            "opening Terminal: {}",
            said(&String::from_utf8_lossy(&opened.stderr))
        )));
    }
    let mut note = PromptNote {
        start: Instant::now(),
        who: "Terminal",
        said: false,
    };
    let done = ctl.join("done");
    loop {
        if done.is_file() {
            break;
        }
        if note.start.elapsed() >= limit {
            stop_script(&ctl);
            return Ok(Outcome::TimedOut);
        }
        note.check(&r.frames_dir);
        std::thread::sleep(POLL);
    }
    let status = std::fs::read_to_string(&done).unwrap_or_default();
    let code: Option<i32> = status
        .trim()
        .strip_prefix("exit=")
        .and_then(|c| c.parse().ok());
    let log = std::fs::read_to_string(ctl.join("ffmpeg.log")).unwrap_or_default();
    if let Some(why) = refused(code, None, &log) {
        return Ok(Outcome::Refused(why));
    }
    if code == Some(0) {
        let _ = std::fs::remove_dir_all(&ctl);
        Ok(Outcome::Done)
    } else {
        Ok(Outcome::Failed(format!(
            "{} (exit {}; {} has the log)",
            said(&log),
            code.map_or("unknown".into(), |c| c.to_string()),
            ctl.join("ffmpeg.log").display()
        )))
    }
}

/// Stop the Terminal capture: tell a script yet to start not to, stop
/// ffmpeg once its process id is known, and wait a little for the script
/// to finish, so no frame is still being written.
fn stop_script(ctl: &Path) {
    let _ = std::fs::write(ctl.join("cancel"), "");
    let start = Instant::now();
    let mut stopped = false;
    while start.elapsed() < STOP_GRACE && !ctl.join("done").is_file() {
        if !stopped {
            let pid = std::fs::read_to_string(ctl.join("pid")).ok();
            if let Some(pid) = pid
                .and_then(|p| p.trim().parse::<u32>().ok())
                .filter(|&p| p > 1)
            {
                let _ = Command::new("kill").arg(pid.to_string()).status();
                stopped = true;
            }
        }
        std::thread::sleep(POLL);
    }
}

/// A camera ffmpeg can open.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Camera {
    pub index: u32,
    pub name: String,
}

/// The cameras: on macOS, AVFoundation's video devices as ffmpeg lists
/// them; elsewhere the `/dev/video*` devices.
pub fn cameras(ffmpeg: &Path) -> Result<Vec<Camera>, CliError> {
    if !cfg!(target_os = "macos") {
        let mut v: Vec<Camera> = std::fs::read_dir("/dev")
            .map(|rd| {
                rd.filter_map(|e| e.ok())
                    .filter_map(|e| {
                        let name = e.file_name().to_string_lossy().to_string();
                        let index = name.strip_prefix("video")?.parse().ok()?;
                        Some(Camera {
                            index,
                            name: format!("/dev/{name}"),
                        })
                    })
                    .collect()
            })
            .unwrap_or_default();
        v.sort_by_key(|c| c.index);
        return Ok(v);
    }
    let out = Command::new(ffmpeg)
        .args([
            "-hide_banner",
            "-f",
            "avfoundation",
            "-list_devices",
            "true",
            "-i",
            "",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .output()
        .map_err(|e| no_ffmpeg(format!("cannot run {}: {e}", ffmpeg.display())))?;
    let text = String::from_utf8_lossy(&out.stderr);
    #[cfg(unix)]
    let signal = std::os::unix::process::ExitStatusExt::signal(&out.status);
    #[cfg(not(unix))]
    let signal = None;
    if signal == Some(6) {
        return Err(
            CliError::Other("macOS stopped ffmpeg (SIGABRT) listing the cameras".into())
                .with_remedy("run `pixoo observe --list-cameras` in Terminal"),
        );
    }
    Ok(parse_cameras(&text))
}

/// AVFoundation's video devices from ffmpeg's `-list_devices` output: the
/// `[N] Name` lines between "video devices:" and "audio devices:", without
/// the `[uid:…]` newer versions add.
pub fn parse_cameras(text: &str) -> Vec<Camera> {
    let mut out = Vec::new();
    let mut video = false;
    for line in text.lines() {
        // Past the `[AVFoundation indev @ 0x…]` prefix.
        let rest = line.split_once("] ").map_or(line, |(_, r)| r).trim();
        if rest.ends_with("video devices:") {
            video = true;
            continue;
        }
        if rest.ends_with("audio devices:") {
            video = false;
            continue;
        }
        if !video {
            continue;
        }
        let Some((index, name)) = rest
            .strip_prefix('[')
            .and_then(|r| r.split_once("] "))
            .and_then(|(i, n)| Some((i.parse::<u32>().ok()?, n)))
        else {
            continue;
        };
        let name = name.split("  [uid:").next().unwrap_or(name).trim();
        out.push(Camera {
            index,
            name: name.to_string(),
        });
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn request() -> Request {
        Request {
            ffmpeg: PathBuf::from("/opt/ffmpeg/bin/ffmpeg"),
            camera: "0".into(),
            seconds: 11.0,
            fps: 2.0,
            frames_dir: PathBuf::from("/tmp/obs dir/frames"),
            work_dir: PathBuf::from("/tmp/obs dir"),
        }
    }

    #[cfg(unix)]
    #[test]
    fn the_terminal_script_is_written_new_into_a_private_folder() {
        use std::os::unix::fs::PermissionsExt;
        let root = std::env::temp_dir().join(format!("pixoo-ctl-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        let elsewhere = root.join("elsewhere");
        std::fs::create_dir_all(&elsewhere).unwrap();
        // Someone's link in place of the folder is removed, not followed.
        let ctl = root.join(".capture");
        std::os::unix::fs::symlink(&elsewhere, &ctl).unwrap();
        fresh_private_dir(&ctl).unwrap();
        let meta = std::fs::symlink_metadata(&ctl).unwrap();
        assert!(meta.is_dir() && !meta.file_type().is_symlink());
        assert_eq!(meta.permissions().mode() & 0o777, 0o700);
        assert!(elsewhere.is_dir());
        let script = ctl.join("capture.command");
        write_new_script(&script, "#!/bin/sh\n").unwrap();
        let mode = std::fs::metadata(&script).unwrap().permissions().mode() & 0o777;
        assert_eq!(mode, 0o700);
        // A file already there is not written over.
        assert!(write_new_script(&script, "other").is_err());
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn a_capture_stopped_at_the_limit_drops_its_newest_frame() {
        let root = std::env::temp_dir().join(format!("pixoo-stopped-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&root);
        let frames = root.join("frames");
        std::fs::create_dir_all(&frames).unwrap();
        let r = Request {
            frames_dir: frames.clone(),
            work_dir: root.clone(),
            ..request()
        };
        for i in 1..=3 {
            std::fs::write(frames.join(format!("frame-{i:04}.jpg")), "x").unwrap();
        }
        let limit = Duration::from_secs(70);
        assert!(timed_out(&r, limit, Route::Direct, true).is_ok());
        assert_eq!(frame_files(&frames).len(), 2);
        // One frame, perhaps half-written, is as good as none.
        clear_frames(&frames);
        std::fs::write(frames.join("frame-0001.jpg"), "x").unwrap();
        let e = timed_out(&r, limit, Route::Terminal, true).unwrap_err();
        assert!(e.to_string().contains("no frame"), "{e}");
        let _ = std::fs::remove_dir_all(&root);
    }

    #[test]
    fn the_camera_list_is_read_from_ffmpeg() {
        let text = include_str!("../../tests/fixtures/ffmpeg-avfoundation-list-devices.txt");
        let cams = parse_cameras(text);
        let names: Vec<(u32, &str)> = cams.iter().map(|c| (c.index, c.name.as_str())).collect();
        assert_eq!(
            names,
            vec![
                (0, "MacBook Pro Camera"),
                (1, "MacBook Pro Desk View Camera"),
                (2, "Capture screen 0"),
            ]
        );
    }

    #[test]
    fn a_camera_is_an_index_or_a_name() {
        assert_eq!(valid_camera(" 1 ").unwrap(), "1");
        assert_eq!(
            valid_camera("MacBook Pro Camera").unwrap(),
            "MacBook Pro Camera"
        );
        for bad in ["", "0:0", "cam\nera"] {
            assert!(valid_camera(bad).is_err(), "{bad:?}");
        }
    }

    #[test]
    fn a_refusal_is_told_from_a_failure() {
        assert!(refused(None, Some(6), "").is_some());
        assert!(refused(Some(134), None, "").is_some());
        assert!(refused(
            Some(1),
            None,
            "[AVFoundation indev @ 0x1] Failed to create AV capture input device: Cannot use MacBook Pro Camera"
        )
        .is_some());
        assert!(refused(Some(1), None, "[avfoundation] Invalid device index").is_none());
        assert!(refused(Some(1), None, "frame-0001.jpg: Permission denied").is_none());
        assert!(refused(Some(0), None, "").is_none());
        let e = failed("Invalid device index");
        assert_eq!(e.exit_code(), 4);
    }

    #[test]
    fn the_capture_reads_the_camera_at_the_size_and_rate_asked() {
        let a = args(&request());
        let at = |flag: &str| a[a.iter().position(|x| x == flag).unwrap() + 1].clone();
        assert_eq!(at("-t"), "11.00");
        assert_eq!(at("-vf"), "fps=2");
        assert_eq!(at("-video_size"), "1280x720");
        assert_eq!(at("-framerate"), "30");
        if cfg!(target_os = "macos") {
            assert_eq!(at("-f"), "avfoundation");
            assert_eq!(at("-i"), "0:none");
        } else {
            assert_eq!(at("-i"), "/dev/video0");
        }
        assert_eq!(a.last().unwrap(), "/tmp/obs dir/frames/frame-%04d.jpg");
    }

    #[test]
    fn the_terminal_script_quotes_every_argument_and_reports_its_end() {
        let r = request();
        let s = script(&r, &r.work_dir.join(".capture"));
        assert!(s.starts_with("#!/bin/sh\n"));
        // A script Terminal starts after `pixoo` gave up does nothing.
        assert!(
            s.contains("[ -e '/tmp/obs dir/.capture/cancel' ] && exit 0\n'/opt/ffmpeg/bin/ffmpeg'")
        );
        assert!(s.contains("'/opt/ffmpeg/bin/ffmpeg' '-hide_banner'"));
        assert!(s.contains(
            "'/tmp/obs dir/frames/frame-%04d.jpg' 2> '/tmp/obs dir/.capture/ffmpeg.log' &"
        ));
        assert!(s.contains("echo $! > '/tmp/obs dir/.capture/pid'"));
        assert!(s.contains(
            "echo \"exit=$?\" > '/tmp/obs dir/.capture/done.part' && mv '/tmp/obs dir/.capture/done.part' '/tmp/obs dir/.capture/done'"
        ));
        assert_eq!(sh_quote("it's"), r"'it'\''s'");
    }
}
