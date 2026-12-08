# How the Divoom app talks to a Pixoo 64

What the Divoom Android app (version 3.8.50) sends, to Divoom's cloud and
to the panel. Everything here was read from the app's code, decompiled
with jadx, unless it says it was tried. Class names are the decompiled
ones. [divoom-app-commands.md](divoom-app-commands.md) lists every command
the app knows with its fields. [divoom-cloud.md](divoom-cloud.md) covers
sign-in and publishing, and [device-api.md](device-api.md) covers the
panel's own LAN API, which is what the CLI mostly uses.

`pixoo api --cloud <Command> --data '<json>'` sends any of these commands
as the signed-in account (`pixoo auth login` first). A command that
[divoom-app-commands.md](divoom-app-commands.md) does not mark as a read,
or whose name does not read like one, asks first unless `--force`; `--dry-run` prints the request with the token masked.
The sign-in and registration commands are refused.

## Three ways to reach a panel

The app picks one per command (`BaseParams.postSync`):

| Path | Used for | Pixoo 64 models |
| --- | --- | --- |
| HTTP to the panel, `http://<panel>:9000/divoom_api` | the 50 commands in `HttpCommand.DeviceAndServerCmd`, when the panel answered `Photo/TestLocal` | the 5G model only (`DeviceType` 96–199) |
| MQTT through a broker the app runs on the phone (port 1883, no password; topics `DivoomApp`, `DivoomAppBin`, `DivoomDevice`) | the same 50 commands, plus the drawing pad's live packets | the older two (`DeviceType` below 96, and 92) |
| Divoom's cloud, `https://appin.divoom-gz.com/<Command>` | everything else, and those 50 when neither link is up | all |

The cloud keeps a panel's settings, alarms, schedules, custom pages and
clock-face settings, and passes changes on to the panel over its own link.

- **The app's commands are not the panel's published API.** The app never
  sends `Draw/SendHttpGif`, `Draw/SendHttpItemList`, `Draw/SendHttpText`,
  `Draw/CommandList`, `Device/PlayTFGif`, `Channel/GetAllConf`,
  `Device/SetScreenRotationAngle`, `Device/SetMirrorMode`,
  `Device/SetTime24Flag`, `Device/PlayBuzzer` or `Device/SysReboot`. Those
  are the firmware's API for other programs, which this CLI uses.
- **The app switches channels by face id.** It never sends
  `Channel/SetIndex`. It sends `Channel/SetClockSelectId` with the
  `ClockId` of a face, a cloud-channel page, the visualizer or a custom
  page. The ids come from the cloud's lists.
- **The panel's address** comes from `Device/GetListV2` (`DevicePrivateIP`).
  The app never calls `Device/ReturnSameLANDevice`, which `pixoo discover`
  uses.
- **No LAN authentication.** `Device/GetListV2` returns a `LocalToken` for
  each panel, and the app has a field for it, but its setter is empty, so
  the token is never sent.

**Tried,** signed in, with a Pixoo 64 that answers on `:9000`:
`Device/GetListV2` listed it. `Sys/GetConf` answered 36 settings,
`Channel/GetNightView`, `Channel/GetOnOff`, `Alarm/Get`,
`Channel/GetClockInfo` and `Channel/GetConfig` answered with their fields.
On the LAN, [device-api.md](device-api.md) records `Sys/GetConf`,
`Channel/GetNightView` and `Channel/GetOnOff` as empty and `Alarm/Get` as
unknown: these are read from the cloud.

## Requests

Every cloud command is a JSON `POST` to `<host>/<Command>`:

| Field | Value |
| --- | --- |
| `Command` | the command, the same as the path |
| `Token`, `UserId` | from sign-in (`UserLogin`); 0 before it |
| `DeviceId` | the panel the command is about, from `Device/GetListV2`; 0 for none |
| `Language` | sent by most channel commands (`en`) |

There is no signature, cookie or session header. Device-scoped commands
answer `ReturnCode` 3, "Request data is incomplete", without a `DeviceId`
(tried with `Channel/StoreClockGetClassify`).

Paged lists take `StartNum` and `EndNum`, a 1-based inclusive window.

| Host | Used for |
| --- | --- |
| `appin.divoom-gz.com` | every JSON command (`appchina.divoom-gz.com` in China, `apptest.divoom-gz.com` for Divoom's tests) |
| `appusa.divoom-gz.com` | every multipart upload |
| `fin.divoom-gz.com` | files, as `/<FileId>`; a `FileId` is a storage path such as `group1/M00/…` |
| `rongin.divoom-gz.com` | four chat-group commands |
| `wea.divoom-gz.com` | the app's weather screen |
| `ai.divoom-gz.com` | AI pixel art |

The app picks the China hosts when the phone's country is China. For the
11 sign-in and registration commands, a DNS or TLS failure moves every
later request to raw-IP addresses with host-name checks off. The app's
TLS trust manager accepts any certificate on every host
(`OkHttpUtils.initNormalSSL`). This CLI checks certificates as usual.

Only two fields are signed, with HMAC-MD5 under a key in the app: the
server time in `User/NewGuest` (guest accounts) and the `UserId` sent to
`ai.divoom-gz.com`.

### ReturnCode

0 is success. The codes the app tells apart (`HTTP_CODE`):

| Code | Meaning |
| --- | --- |
| 1 | general error |
| 2 | e-mail or phone already registered |
| 3 | request incomplete (a missing field such as `DeviceId`) |
| 4 | no such user |
| 5 | wrong password |
| 10 | unknown command |
| 11 | token rejected; the app signs out after five, as "signed in on another device" |
| 12 | empty request |
| 13 | invalid JSON |
| 16 | the gallery already has this file (`FileMD5`) |
| 19 | uploading too often |
| 22 | held for review |
| 23 | blacklisted |
| 24 | upload limited |
| 25 | banned |
| 9999999 | locked after password errors |

Using the phone app ends this CLI's session: a token has been refused
with 11 after the app was used, and a new sign-in worked.

## Clock faces

A face is not a file. It is a `ClockId` on Divoom's server, plus the
settings the account chose for it on one panel. The panel shows a face by
id and gets its settings from the cloud.

| Need | Command | Fields |
| --- | --- | --- |
| The store's categories | `Channel/StoreClockGetClassify` | `DeviceId`; answers `ClassifyList[{ClassifyId, ClassifyName}]` |
| A category's faces | `Channel/StoreClockGetList` | `DeviceId`, `ClassifyId`, `Flag` 0, `StartNum`, `EndNum`; answers `ClockList[{ClockId, ClockName, ClockType, AddFlag, ImagePixelId}]` |
| My Faces | `Channel/MyClockGetList` | `DeviceId`, `Flag` 0, `StartNum`, `EndNum` |
| A face's settings | `Channel/GetClockConfig` | `DeviceId`, `ClockId`; answers `ItemList[]` and `ItemList2[]` |
| Change them | `Channel/SetClockConfig` | `ClockId` and both lists, each split where `GetClockConfig` split it |
| The face on the panel | `Channel/GetClockInfo` | `DeviceId`; answers `ClockId`, `Brightness` |
| Show a face | `Channel/SetClockSelectId` | `ClockId`; one of the 50 commands the app sends to a 5G panel directly |
| Add to or remove from My Faces | `Channel/MyClockAdd`, `Channel/MyClockRemove` | `ClockId` |
| Make your own | `Channel/NewPixelClock` | `ClockType` 1 cloud channel, 2 visualizer, 3 custom; answers a new `ClockId` |
| Share your settings of a face | `Channel/UploadClockConfig` | `ClockId`, `Name`, `Explain`, `ItemList`; Divoom reviews it |

`Channel/GetDialType` and `Channel/GetDialList`, which answer without
sign-in, are not used by the app. Their lists differ from the store's.

**Tried on 2026-12-08:**

- The store listed 12 categories for the panel: Pixel Art, Normal,
  HOLIDAYS, Social, financial, Nature&Weather, TOOLS, Sport, Game, Smart
  hardware, Custom and Plan.
- The app adds two categories of its own. 100 holds the panel's photo
  albums. 101 holds the faces the account made with the "+" tile
  (`NewPixelClock`). `StoreClockGetList` takes 101 and answers 0, with an
  empty list when there are none.
- My Faces lists the faces the account added, and its custom pages
  (`ClockType` 3).
- The Custom category holds Divoom's DIY faces: DIY Analog Clock (283),
  DIY Digital Clock (284), DIY Digit Pic Clock (285), DIY Weather (306) and
  DIY Net Data Clock (310).

### What a face's settings look like

`GetClockConfig` answers a form. Each item has an `ItemId`, an `ItemType`,
an `ItemName` and its value (`ItemValue`, or the list `ItemValueS`). The
item types are in `WifiChannelClockSettingEnum`. The DIY faces use these:

| `ItemType` | Kind | Example `ItemId`s |
| --- | --- | --- |
| 1 | number | `HourXpos`, `HourYpos`, `HourSpace` (kerning) |
| 2 | switch, `"0"` or `"1"` | `HourSwitch`, `MinSwitch`, `WeaSwitch` |
| 8 | font, a font id | `CustomDialFontList5` |
| 12 | picture, a `FileId` | `ClockImg` (the background), `HourHighPic` (a digit strip) |
| 21 | animation, a `FileId` | `LeftPic`, `MidPic`, `RightPic` |
| 24 | colour, `#rrggbb` | `HourColor` |
| 26 | reset to Divoom's settings | `RestoreId` |
| 0 | text | `UserMessage` |

DIY Digital Clock (284) has a background picture (`ClockImg`), three
optional animations, and separately placed, coloured and fonted hour,
minute, second, year, month (as a number or name), day, weekday,
temperature, weather, noise level and a line of text. Each has a switch,
`…Xpos` and `…Ypos`, a kerning and a colour. DIY Digit Pic Clock (285)
draws the hour and minute digits from picture strips (`HourHighPic`
and the others, with a width and height per digit).

`Channel/GetClockFont` with a `ClockId` lists the fonts a face offers
(`FontList[{FontId, FontPixelImageId}]`, the second a preview picture).

A gallery upload's `FileId` comes from `Cloud/GalleryInfo` with its
`GalleryId`. `Cloud/UploadLocal` (multipart, part `upFile`) stores a
drawing without publishing it and answers a `FileId`.

Not tried yet: whether `ClockImg` takes an animated upload, and whether
the panel shows a changed face at once or only when the face is next
selected.

## Settings kept by the cloud

`Sys/GetConf` answers the panel's system settings, and `Sys/SetConf`
writes them. The app always sends all of them back. The fields include
`Time24Flag`, `DateFormat`, `TemperatureMode`, `TimeZoneName`,
`TimeZoneValue`, `LocationCityName`, `Longitude`, `Latitude`,
`WhiteBalanceR`/`G`/`B`, `ColorTemp`, `HighLight`, `GyrateAngle`
(rotation), `MirrorFlag`, `AutoPowerOff`, `StartUpClockId`,
`StartupFileId`, `Language` and `DisableMic`.

| Setting | Read | Write | Fields |
| --- | --- | --- | --- |
| Night mode | `Channel/GetNightView` | `Channel/SetNightView` | `OnOff`, `StartTime`, `EndTime`, `Brightness` |
| Screen off on a schedule | `Channel/GetOnOff` | `Channel/SetOnOff` | `OnOff`, `StartTime`, `EndTime` |
| Channel settings, startup face | `Channel/GetConfig` | `Channel/SetConfig` | `ChannelIndex`, `ClockTime`, `GalleryTime`, `SingleGalleyTime` (sic), `GalleryShowTimeFlag`, `StartUpClockId`, `StartUpClockOnOff`, `StartUpClockImageFileId` |
| Alarms | `Alarm/Get` | `Alarm/Set`, `Alarm/Del` | `AlarmList[]` |
| Celebrations | `Memorial/Get` | `Memorial/Set` | |
| Time planner | `TimePlan/GetList` | `TimePlan/Set` | |

## Tools

The app reads a tool's state with `Tools/GetTimer`, `Tools/GetStopWatch`,
`Tools/GetScoreBoard` or `Tools/GetNoiseStatus`, once, when its tool
screen opens. It has no other command that opens a tool screen, and no
read that leaves the screen alone. [device-api.md](device-api.md) records
the panel switching to the timer and the scoreboard when they are read.

## Gallery and playlists

Every gallery list takes the same fields: `StartNum`, `EndNum`,
`FileSort` (1 popular, 0 latest), `FileType` (5 all), `FileSize` (a
bitmask: 1 16×16, 2 32×32, 4 64×64, 16 128×128) and `Classify`.

| Need | Command |
| --- | --- |
| A category | `GetCategoryFileListV2` with `Classify` |
| The account's uploads | `GetMyUploadListV3` |
| The account's likes | `GetMyLikeListV3` |
| A search | `SearchGalleryV3` with `Keywords` |
| One upload | `Cloud/GalleryInfo` with `GalleryId` |
| Like | `GalleryLikeV2` with `GalleryId`, `IsLike` |
| Make an upload private or public | `Cloud/SetGalleryPrivate` with `GalleryId`, `PrivateFlag` |
| Playlists | `Playlist/GetMyList`, `Playlist/NewList`, `Playlist/AddImageToList`, `Playlist/SendDevice` (plays one on the panel) |
| Have the cloud channel follow an album, playlist or artists | `Channel/SetSubscribe` |
| Show a `FileId` now, through the cloud | `Draw/SendRemote` |
| Keep a `FileId` on a custom page | `Channel/SetCustom` with `ClockId`, `CustomPageIndex`, `CustomId`, `FileId`; read with `Channel/GetCustomList` |

`Cloud/GalleryInfo` answers an upload's `FileId` and its counts (tried
2026-12-08).

The app sends a drawing to a 5G panel over the LAN as one multipart
`POST` to `http://<panel>:9000/upload`: a `json` part with
`Draw/PixelLocalHttp`, and the drawing in a part named `image-<UserId>-<ms>`,
in a format the app encodes natively. That is one request for the whole
animation, where the CLI sends one `Draw/SendHttpGif` per frame.
