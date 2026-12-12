# The Pixoo 64's local API

What the panel accepts, as confirmed against a Pixoo 64 on current firmware
(December 2026) by sending each command and photographing the panel. Divoom
publishes no complete reference; treat anything not listed here as unknown.

## Endpoint

| Firmware | URL | Success |
| --- | --- | --- |
| Current | `POST http://<ip>:9000/divoom_api` | `"ReturnCode": 0` |
| Older | `POST http://<ip>:80/post` | `"error_code": 0` |

Port 80 is closed on current firmware. `pixoo` probes the current endpoint,
then the older one, with `Channel/GetIndex`. The port may follow the model
rather than the firmware: Divoom's own LAN MCP server
(`DivoomDevelop/mcp-divoom-lan`) uses `:80/post` for its Pixoo 64
hardware 90 and 92, and `:9000/divoom_api` for 96. The Divoom app talks
HTTP to the panel only for the 5G Pixoo 64, which Divoom's cloud lists as
`DeviceType` 96 to 199 ([divoom-app.md](divoom-app.md)).

The body is a JSON object with `Command`; the reply echoes `Command` and carries `DeviceId`, `PacketFlag`,
`DeviceType`, `ReturnCode`, `ReturnMessage` and `WifiSingal` (sic).

## macOS Local Network privacy

macOS blocks binaries without Local Network permission from reaching LAN
addresses: `connect` fails with `EHOSTUNREACH` (os error 65) though the
panel answers `ping`. Apple's `/usr/bin/curl` is allowed. `pixoo`'s
transport (`PIXOO_TRANSPORT` or `config set transport`: `auto`, `native`,
`curl`) tries native HTTP and, in `auto`, falls back to curl on errors 65
and 113, sending the body on stdin (`--data-binary @-`).

## When the panel stops answering

On 2026-12-10, right after `pixoo --profile <NAME> custom sync` changed custom pages
through the cloud, the panel kept showing its face and answered `ping`,
but refused TCP connections on ports 80 and 9000 for over two minutes;
`pixoo status` reported `reachable: false`. Divoom's cloud still reached
it: `Channel/SetClockSelectId` sent there switched the face (confirmed
with the camera). What starts it, and how long it lasts, is not known.

A connection that fails or times out is marked `error.reason`
`panel_unreachable`; an HTTP or JSON answer is not. `pixoo --profile <NAME> clock <id>`
and `pixoo --profile <NAME> custom play` send the face through the cloud only on that
reason ([divoom-app.md](divoom-app.md#showing-a-face-when-the-panel-does-not-answer)).

## Discovery

`POST https://app.divoom-gz.com/Device/ReturnSameLANDevice` (empty JSON body)
returns `DeviceList[]` with `DeviceName`, `DeviceId`, `DevicePrivateIP`,
`DeviceMac`, `Hardware`: panels whose last check-in came from the same
public IP address.

## Reading state

| Command | Returns |
| --- | --- |
| `Channel/GetIndex` | `SelectIndex`: 0 clock, 1 cloud, 2 visualizer, 3 custom |
| `Channel/GetClockInfo` | `ClockId`, `Brightness`. `ClockId` is the clock channel's face on every channel: with a custom page showing it answered the face chosen before (2026-12-10), so `pixoo status` reports `clock_id` only on the clock channel |
| `Channel/GetOnOffScreen` | `OnOff`: 1 when the display is on |
| `Channel/GetEqPosition` | `EqPosition`: the visualizer style |
| `Channel/GetConfig` | `RotationFlag`, `ClockTime`, `GalleryTime`, `SingleGalleyTime` (sic), `ChannelIndex`, `StartUpClockId`, `GalleryShowTimeFlag` |
| `Tools/GetTimer` | `Minute`, `Second`, `Status` (1 counting down). **Brings the timer up on the screen** (below) |
| `Tools/GetStopWatch` | `Status`: 1 running, 0 stopped, 2 reset. May bring the stopwatch up (below) |
| `Tools/GetScoreBoard` | `RedScore`, `BlueScore`. **Brings the scoreboard up on the screen** (below) |
| `Tools/GetNoiseStatus` | `NoiseStatus`: 1 on; 2 was read with the meter off |
| `Device/GetTimeDialFontList` | An empty list on this firmware |

**Reading a tool can put it on the screen.** On 2026-12-08 `pixoo status`
read `Tools/GetTimer`, `Tools/GetStopWatch`, `Tools/GetScoreBoard`,
`Tools/GetNoiseStatus` and `Channel/GetEqPosition`, in that order, while a
scene sent with `Draw/SendHttpGif` was showing. The owner, watching the
panel, saw the scene, then the timer's bomb, then the scoreboard at 000 and
000, which stayed. So `Tools/GetTimer` and `Tools/GetScoreBoard` switch the
screen to their tool. `Tools/GetNoiseStatus` and `Channel/GetEqPosition`
did not move it off the scoreboard. `Tools/GetStopWatch` came between the
two that switched, so whether it switches was not seen; `pixoo` treats it
as if it does. `Channel/GetIndex`, read first, answered 0 (clock) while
the sent scene showed. `status` reads none of the three; each tool's own
command reads it and holds the daemon, since the tool is then on screen.

### Replies that say nothing

Code 1 with `"ReturnMessage": "Only accept JSON parameters"` is the answer to
a command the panel does not know (`Foo/Bar`, `Channel/GetNoSuchThing`), not
to a malformed body. The Divoom app's alarms (`Alarm/Get`), anniversaries
(`Memorial/Get`), schedules (`TimePlan/GetList`) and
`Channel/GetSubscribeGalleryTime` answer the same: the app keeps those in
Divoom's cloud. `pixoo` says so in the error.

These answer code 0 with no fields beyond the envelope: `Channel/GetAllConf`,
`Device/GetDeviceTime`, `Device/GetWeatherInfo`, `Draw/GetHttpGifId`,
`Channel/GetNightView`, `Channel/GetOnOff`, `Sys/GetConf`.

Divoom's cloud answers `Sys/GetConf`, `Channel/GetNightView`,
`Channel/GetOnOff` and `Alarm/Get` with their fields, as the signed-in
account with the panel's `DeviceId` (tried 2026-12-08):
`pixoo --profile <NAME> api --cloud Sys/GetConf --data '{"DeviceId": …}'`.
[divoom-app.md](divoom-app.md) has the settings the cloud keeps.

## Pictures and animations

1. `Draw/ResetHttpGifId` (no fields).
2. One `Draw/SendHttpGif` per frame: `PicNum` (frame count), `PicWidth`,
   `PicOffset` (0-based), `PicID` 1, `PicSpeed` (ms per frame), and
   `PicData`, base64 of raw RGB bytes, row-major.

- The panel plays the animation once it has `PicNum` frames.
- Up to about 60 frames work; `pixoo` caps at 60.
- `PicWidth` 16, 32 and 64 all fill the screen: 16 and 32 are scaled up
  by 4 and 2. A 32-wide checkerboard of 4-pixel squares showed as 8-LED
  squares.
- **Upload is slow, and its cost depends on size.** Measured per frame:
  64 wide 1.4–1.7 s, 32 wide 0.4–1.0 s, 16 wide 0.02 s. Small commands
  answer in 40–100 ms.
  - Time does not depend on content.
  - Sending frames in parallel, or batching them in `Draw/CommandList`,
    takes just as long (4 frames: 5.8 s either way).
  - `pixoo` sends at 32 or 16 when every frame is made of uniform 2×2 or
    4×4 blocks, which loses nothing.

## Text the panel draws

`Draw/SendHttpItemList` with `ItemList[]`. Each item has:

- `TextId` (an item with the same id replaces the earlier one);
- `type`, `x`, `y`, `dir` 0, `font`, `TextWidth`, `Textheight`, `speed`;
- `align`: 1 left, 2 centre, 3 right;
- `color` (`#RRGGBB`) and `TextString`.

Items draw over the current picture and keep updating with no computer
involved. `Draw/ClearHttpText` removes them.

**Items sent while the panel is still taking in frames are dropped.**
Wait about 1.5 s after the last frame (`Device::present` does).

| `type` | Draws (12 h/24 h follows the panel's `Device/SetTime24Flag`, not the cloud's `Time24Flag`; language and units follow the panel's settings) |
| --- | --- |
| 5 | Time, `11:05` |
| 6 | Time with seconds, `11:05:42` |
| 7 | Year, `2026` |
| 8 | Day of month, `07` |
| 9 | Month number, `12` |
| 10 | Month and year |
| 11 | `DEC-7` |
| 12 | `7-DEC-2026` |
| 13 | `MO` |
| 14 | `MON` |
| 15 | `MONDAY` |
| 16 | `DEC` |
| 17 | Current temperature |
| 18 | Today's high |
| 19 | Today's low |
| 20 | Weather in words (`Cloudy`) |
| 21 | A two-digit reading, probably the noise level |
| 22 | `TextString`, fixed text |
| 23–25 | Nothing |

| `font` | Look |
| --- | --- |
| 2 | Small, about 5 px wide digits (default) |
| 4 | Small, thin |
| 18 | Small, compact: 3×5 glyphs from the box top |
| 22 | Large bold: digits about 5 px wide and 11 rows tall from the box top, the clock font |
| 32 | Tall thin, about 10 px |
| 52 | Medium thin, about 8 px |
| 0, 1, 3, 6, 8 | Nothing |

**`Textheight` must fit the font.** In a 10 px box, fonts 32 and 52 drew
nothing; in a 16 px box they drew. A box slightly short clips the bottom
rows. `pixoo` defaults the height per font: 14 for 22, 12 for 32, 11 for 52,
9 otherwise.

The 18 and 22 sizes were counted LED row by LED row in photographs of the
panel (`HH:MM` at y 6 lights rows 6–16; `DEC-7` at y 18 lights rows
18–22). Previews draw those two fonts at these sizes; the others are drawn
in the local 5×7 font.

`Draw/SendHttpText` draws one scrolling line (`TextId`, `x`, `y`, `dir`,
`font`, `TextWidth`, `speed`, `TextString`, `color`, `align`).

## What did not work

`Device/PlayTFGif` with `FileType` 2 and a `FileName` URL answers 0 and
fetches the file (seen in the server log about 4 s later). Both GIFs below
showed Divoom's red "HOT" heart instead, apparently its decode-failure
picture:

- a 64×64 animated GIF from the `image` crate (local colour tables);
- a single-frame ffmpeg GIF with a global palette;
- `pixoo export`'s 16-frame GIF89a: one global palette, no local tables,
  delays in hundredths of a second.

## Other commands used

| Command | Fields |
| --- | --- |
| `Channel/SetBrightness` | `Brightness` 0–100 |
| `Channel/OnOffScreen` | `OnOff` 0/1 |
| `Channel/SetIndex` | `SelectIndex` |
| `Channel/SetClockSelectId` | `ClockId` |
| `Device/SetScreenRotationAngle` | `Mode` 0–3 (×90°) |
| `Device/SetMirrorMode` | `Mode` 0/1 |
| `Device/SetUTC` | `Utc` (seconds) |
| `Device/SetTime24Flag` | `Mode` 1 for 24-hour, 0 for 12-hour time. `Channel/GetAllConf` does not report it |
| `Device/PlayBuzzer` | `ActiveTimeInCycle`, `OffTimeInCycle`, `PlayTotalTime` (ms) |
| `Device/SysReboot` | none |

The panel's tools. Field names and values are from Divoom's published API
and match what the reads above return; these have not yet been sent to this
panel and photographed.

| Command | Fields |
| --- | --- |
| `Tools/SetTimer` | `Minute`, `Second` (0–59 each), `Status` 1 start, 0 stop |
| `Tools/SetStopWatch` | `Status` 1 start, 0 stop, 2 reset |
| `Tools/SetScoreBoard` | `RedScore`, `BlueScore` (0–999) |
| `Tools/SetNoiseStatus` | `NoiseStatus` 1 on, 0 off |
| `Channel/SetEqPosition` | `EqPosition`: 0–11 the built-in visualizers, then the owner's own |

`pixoo timer stop` reads the time left and sends it back with `Status` 0,
since `Tools/SetTimer` always carries a time.

Observed on this firmware: after `Device/SetTime24Flag` the panel dropped
the `Draw/SendHttpItemList` text over the picture and kept the picture, so
`pixoo time-format` sends the text again.
