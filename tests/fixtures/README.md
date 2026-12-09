# Test fixtures

Scrubbed copies of real responses, kept for their shape: keys, nesting and
types match what the services returned when captured (December 2026, a
Pixoo 64 on current firmware, and Divoom's LAN lookup service).

| File | Source |
| --- | --- |
| `same-lan-devices.json` | `POST https://app.divoom-gz.com/Device/ReturnSameLANDevice` |
| `device-get-index.json` | `Channel/GetIndex` on the panel's `:9000/divoom_api` |
| `device-clock-info.json` | `Channel/GetClockInfo` on the panel |
| `device-get-timer.json`, `device-get-stopwatch.json`, `device-get-scoreboard.json`, `device-get-noise-status.json` | `Tools/GetTimer`, `Tools/GetStopWatch`, `Tools/GetScoreBoard`, `Tools/GetNoiseStatus` on the panel, every tool idle |
| `device-get-eq-position.json`, `device-get-onoff-screen.json` | `Channel/GetEqPosition`, `Channel/GetOnOffScreen` on the panel |
| `gallery-upload-request.json` | Not a capture: the `json` field `publish` sends, built field by field from the Divoom app's code (`docs/divoom-cloud.md`) |
| `cloud-device-list.json` | `Device/GetListV2` on Divoom's cloud, signed in, with a second panel added |
| `face-config.json` | `Channel/GetClockConfig` for DIY Digital Clock (284), cut to a few items of each kind, with a weekday item (`ItemType` 28, from the app's code) and a missing `ControlOtherItemShow` added |

Scrubbing policy, enforced by `fixtures_carry_only_dummy_identities` in
`src/device/discover.rs`:

- IP addresses are from the documentation ranges `192.0.2.0/24` (the LAN)
  and `198.51.100.0/24` (public).
- Device ids, user ids and session tokens are `1000000NN` (a `DeviceId` of 0
  means no panel); MAC addresses are `0000000000NN`.
- Names are the model name, never a person's or a room's.
- Every other value (codes, flags, settings) is a plausible dummy.
