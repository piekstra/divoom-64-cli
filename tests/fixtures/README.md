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
| `cloud-select-face-request.json` | The fields sent with `Channel/SetClockSelectId` through the cloud (`pixoo --profile <NAME> api --cloud`, 2026-12-10), which switched a panel that refused LAN connections |
| `face-config.json` | `Channel/GetClockConfig` for DIY Digital Clock (284), cut to a few items of each kind, with a weekday item (`ItemType` 28, from the app's code) and a missing `ControlOtherItemShow` added |
| `community-uploads.json` | `GetMyUploadListV3` (`FileSize` 127), cut to three posts: one with comments, one private, one without |
| `community-comments.json` | `Comment/GetCommentListV3` for one post, its comments and replies rebuilt from the captured shapes into four cases: answered, unanswered, a follow-up after the owner's reply, the owner's own comment |
| `community-inbox-comments.json`, `community-inbox-likes.json`, `community-inbox-followers.json` | `Message/GetCommentList`, `Message/GetLikeList`, `Message/GetFansList`, two entries each |
| `community-followers.json` | `GetFansListV2` |
| `community-someone-info.json` | `GetSomeoneInfoV2` on the signed-in account (its `WebUrl` keeps the captured address's form, with the fixture's user id) |
| `community-gallery-info.json` | `Cloud/GalleryInfo` on the first post of `community-uploads.json`: the upload list's fields without `GalleryId`, with `ShareCnt` 2 |
| `community-following.json` | `GetFollowListV2` with `StartNum` 1 and `EndNum` 100, two entries: `viewer-15`, who is in `community-followers.json`, and `viewer-17`, who is not |
| `community-someone-followed.json` | `GetSomeoneInfoV2` on an account the signed-in one follows and that follows it back (`IsFollow` 1, `Relation` 3), its medals cut to two |
| `community-conversations.json` | `Message/GetConversationList`, two threads, newest first; `SendTime` is in milliseconds |
| `community-set-bio.json` | `User/SetUserNewSign`'s answer, from `pixoo --profile <NAME> api --cloud` |
| `playlist-my-list.json` | `Playlist/GetMyList`, two playlists: one hidden with a description and cover, one with neither |
| `playlist-items.json` | `Playlist/GetMyImageList` with `Version` 19: two of the account's posts and one by `viewer-12` |
| `playlist-time.json` | `Channel/GetSubscribeGalleryTime`, each item once through (0) |
| `playlists-sync.json` | Not captured: a `pixoo-playlists/v1` sync file in the shape the owner's plan uses, with a title item and a pingpong page |
| `custom-my-faces.json` | `Channel/MyClockGetList`, cut to a face and Custom 1 (`ClockType` 3) |
| `custom-store-pages.json` | `Channel/StoreClockGetList` on the store's first category, cut to the cloud channel, visualizer and Custom 1 to 3 |
| `custom-list.json` | `Channel/GetCustomList` with `CustomPageIndex`: two items and a deleted one (`IsDel` 1) |
| `custom-time.json` | `Channel/GetCustomGalleryTime`: 15 s per item, sound on |
| `rewards-missions.json` | `EveryDayMission`, three missions done, level and experience invented |
| `rewards-shop.json` | `Mall/GetListV2` with `Langue` "en", cut to three items, one renamed |
| `contest-match.json` | `Cloud/GetMatchInfo`, with an invented key |
| `contest-tag.json` | `Tag/GetTagInfo` on the contest's key, `UserList` cut to two |
| `contest-forum.json` | `Forum/GetList`, cut to three posts: one pinned first, then the others; titles and authors invented |
| `ffmpeg-avfoundation-list-devices.txt` | `ffmpeg -f avfoundation -list_devices true -i ""` on a MacBook Pro (ffmpeg 9.1), stderr; the devices' `uid`s and the log's object addresses replaced with dummies |

Scrubbing policy, enforced by `fixtures_carry_only_dummy_identities` in
`src/device/discover.rs`:

- IP addresses are from the documentation ranges `192.0.2.0/24` (the LAN)
  and `198.51.100.0/24` (public).
- Device ids, user ids and session tokens are `1000000NN` (a `DeviceId` of 0
  means no panel); MAC addresses are `0000000000NN`.
- Names are the model name, never a person's or a room's. People are
  `owner` or `viewer-NN`, with user id `1000000NN`; comments, titles and
  descriptions are invented, FileIds are `group1/M00/00/00/dummy-…`, gallery
  ids are `9000NN`, dates are one fixed day.
- Every other value (codes, flags, settings) is a plausible dummy.
| `upgrade/config-0.1.json`, `upgrade/publish-queue-0.1.json` | Not captures: a config and a publish queue (layout 1) as 0.1.x writes them |
| `upgrade/config-profiles.json`, `upgrade/publish-queue-profiles.json` | Not captures: the same (layout 2) as written by the first builds with profiles, before storage names: `work` adopted the earlier sign-in, `home` signed in itself |
