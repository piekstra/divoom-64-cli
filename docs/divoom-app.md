# How the Divoom app talks to a Pixoo 64

What the Divoom Android app (version 3.8.50) sends, to Divoom's cloud and
to the panel. Everything here was read from the app's code, decompiled
with jadx, unless it says it was tried. Class names are the decompiled
ones. [divoom-app-commands.md](divoom-app-commands.md) lists every command
the app knows with its fields. [divoom-cloud.md](divoom-cloud.md) covers
sign-in and publishing, and [device-api.md](device-api.md) covers the
panel's own LAN API, which is what the CLI mostly uses.

`pixoo --profile <NAME> api --cloud <Command> --data '<json>'` sends any of
these commands as that profile's account (`pixoo --profile <NAME> auth login`
first). `pixoo --profile <NAME> face`,
`pixoo --profile <NAME> avatar` and `pixoo --profile <NAME> community` wrap the clock-face, profile and
community commands below. A command that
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
| The face on the panel | `Channel/GetClockInfo` | `DeviceId`; answers `ClockId`, `Brightness`. Off the clock channel `ClockId` is still the clock channel's face, not what shows |
| Show a face | `Channel/SetClockSelectId` | `ClockId`; one of the 50 commands the app sends to a 5G panel directly. Through the cloud it also takes `DeviceId` (below) |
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

### Showing a face when the panel does not answer

The app sends `SetClockSelectId` to the panel over the LAN, and through
the cloud, with the panel's `DeviceId` and the `ClockId`, when no LAN
link is up (`DeviceAndServerCmd`, above). `pixoo --profile <NAME> clock <id>` and
`pixoo --profile <NAME> custom play` do the same:

- They send over the LAN first, as `Channel/SetIndex` 0 then
  `SetClockSelectId`.
- They send through the cloud only when the panel could not be reached:
  the connection failed or timed out (on both ports, when config `api`
  does not name one). A panel that answered, even with an error, is not
  sent the face again.
- The `DeviceId` is the panel Divoom lists at the configured address, or
  the account's only panel; `--device-id` names another. The keychain's
  session is read only for the cloud route.
- `route` in the JSON is `lan` or `cloud`, and the line printed says
  which. Through the cloud the panel is not read back: `clock_id` is the
  face sent, as it is off the clock channel on the LAN, `channel` is
  null, and `lan_error` says why the LAN was not used.
- `custom play --dry-run` asks the panel for its channel, which changes
  nothing, and gives the route the send would take. When that read fails
  otherwise (no panel configured, an answer that is not the panel's),
  `route` is null and `lan_error` says why; the dry run still previews.
- A panel that answers with its headers and then stalls has answered: a
  timeout reading the rest is not a reason to use the cloud.
- When the cloud fails too, the error gives both reasons, with the
  cloud's exit code (3 when not signed in).

`pixoo clock` without a face, `channel`, `visualizer` and MCP's
`pixoo_settings` stay on the LAN. `Channel/SetIndex` has no known cloud
form (the app never sends it), and `pixoo_settings` reads no Divoom
session.

**Tried on 2026-12-10:** right after `pixoo --profile <NAME> custom sync`, the panel kept
showing its face and answered ping, but refused TCP connections on ports
80 and 9000 for over two minutes. `pixoo --profile <NAME> api --cloud
Channel/SetClockSelectId` with `DeviceId` and `ClockId` 61 answered
`ReturnCode` 0, and the camera showed the panel switch to that face.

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

A font item (type 8) lists its choices through `Channel/ItemSearch`, with
`ClockId`, the item's `ItemId`, `Key` (`""` for all), `StartNum`, `EndNum`
and `Language`. It answers `SearchList[{ItemValue, ItemValueName}]`: the
font id and its name. For 284 the ids are the ones `Draw/SendHttpItemList`
takes for panel-drawn text ([device-api.md](device-api.md#text-the-panel-draws)):
22 is "7*11 social dial time numerals" and 18 is "3*5; minimum pixel
characters". Other names give the glyph size, such as 106 "11*23
numerals". `Channel/GetClockFont` with a `ClockId` lists fonts with a
preview picture each (`FontList[{FontId, FontPixelImageId}]`) for the
font items of type 38.

A gallery upload's `FileId` comes from `Cloud/GalleryInfo` with its
`GalleryId`; `pixoo --profile <NAME> publish` reports it as `file_id`. `Cloud/UploadLocal` (multipart, part `upFile`) stores a
drawing without publishing it and answers a `FileId`.

A face's picture item needs only a `FileId`, not a gallery post. The
app's picture item (`ItemType` 12, `CLOUDANI`) offers the community
gallery or the camera (`WifiChannelClockSettingFragment.I5`). For a drawing
with no `FileId` yet, the app uploads it with `Cloud/UploadLocal` on the
upload host, the drawing's bytes (`pixelToBytes`, the same bytes a gallery
upload sends as `pixelFile`) in part `upFile` and `{Token, UserId, DeviceId}`
in part `json`, and puts the `FileId` answered in the item
(`ReturnImportGalleryReceiver.d`, `f4/g.H`). `pixoo --profile <NAME> publish-design` shares a
design's face that way.

**Tried on 2026-12-10:** `Cloud/UploadLocal` with a face's 16 frames answered
`ReturnCode` 0 and a `FileId` in another storage group than gallery uploads
(`group9/M09/…`, where gallery posts get `group1/M00/…`). The file host
served it without sign-in, byte for byte (69,435 bytes). A share of 284 with
that `FileId` as `ClockImg` answered 0.

**Deleting a post that a face's picture came from.** `DeleteGalleryV2` sends
only the `GalleryId`, and the app checks nothing about faces using the
drawing. Tried on 2026-12-10: a private test post deleted with `pixoo
unpublish` still had its file served (200, the same 536 bytes) 15 minutes,
2 hours 46 minutes and 21 hours later. Whether Divoom purges such files
after longer is not known.

**Tried on 2026-12-08:** a 16-frame scene published from this CLI, with its
panel-drawn clock and date, re-made as DIY Digital Clock (284):

- `ClockImg` set to the gallery upload's `FileId`.
- The three animations, year, weekday, seconds, temperature, weather and
  noise switched off.
- Hour and minute in font 22 at y 6, and the text item holding ":"
  between them.
- Month name and day in font 18 at y 18.

`SetClockConfig` answered 0 and `GetClockConfig` read every value back.
After `SetClockSelectId` the face looked as the scene did, the clock and
date where the panel-drawn text had been. The day draws as two digits
(`08`). The face drew 12-hour time until the cloud's `Time24Flag` was set
(see below).

Not tried yet: whether the panel shows a changed face at once, or only
when the face is next selected.

### Sharing a face's settings

The app's "Share config" asks for a name and a description, neither empty,
then sends `Channel/UploadClockConfig` with `ClockId`, `Name`, `Explain`
and the `ItemList` part of the form only (`WifiChannelModel.G0`). Before
sending it makes each missing `ControlOtherItemShow` an empty list, and
moves the first of a weekday item's (`ItemType` 28) seven values to the
end. Divoom reviews the share. The app's only word on the result is a
later system notification: no command reads a share back.

**Tried on 2026-12-09:** twelve shares of DIY Digital Clock (284), each
with `DeviceId`, `Language` and the form `GetClockConfig` answered, its
own `ClockImg`, colours, name and description. Every one answered 0.
`Channel/StoreMyWorkshopClockList` (`DeviceId`, `Flag`, `StartNum`,
`EndNum`) stayed empty before and after: it lists the faces made in the
app's clock designer, not shares. Whether a later share of the same face
replaces an earlier one is not known yet.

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

`Sys/GetConf` answers four fields in lower camel case (`autoPowerOff`,
`bluetoothAutoConnect`, `notificationSound`, `onOffVolume`) that
`Sys/SetConf` takes capitalised. The app's request has 32 fields.

**Two 24-hour settings.** The panel keeps its own (`Device/SetTime24Flag`
on the LAN, `pixoo time-format`), and panel-drawn text follows it. The
cloud's `Time24Flag` is separate: setting the panel's did not change it.
With the panel's at 24 and the cloud's at 0, panel-drawn text showed
24-hour time and DIY Digital Clock showed 12-hour.

**Tried on 2026-12-08:** `Sys/SetConf` with every field `Sys/GetConf`
answered and `Time24Flag` 1 answered 0, and a read showed only that field
changed. Within about ten minutes the panel showed "Setting Save" and
stopped answering HTTP on ports 80 and 9000, while still answering ping.
Unplugging it brought it back, showing the face in 24-hour time. Whether
the write caused the hang is not known.

## Profile

| Need | Command | Fields |
| --- | --- | --- |
| Someone's profile | `GetSomeoneInfoV2` | `SomeOneUserId`; answers `HeadId` (the avatar), `NickName` and counts |
| Set the avatar | `User/SetUserHeadV3` | `FileId` of any drawing; the app passes a gallery pick's as is (`HeadModel.b`) |

**Tried on 2026-12-09:** `User/SetUserHeadV3` with the `FileId` of a
private gallery upload answered 0, and `GetSomeoneInfoV2` then answered
that `FileId` as `HeadId`.

## Community

`pixoo --profile <NAME> community` wraps these.

| Need | Command | Fields |
| --- | --- | --- |
| The account's posts, with counts | `GetMyUploadListV3` | `StartNum`, `EndNum`, `FileSize` 127 (every size; 4 alone is 64×64, and 1 or 2 alone answer nothing), `FileSort` 0, `Classify` 0, `Version` 12, `RefreshIndex` 0; each of `FileList` has `LikeCnt`, `CommentCnt`, `WatchCnt`, `ShareCnt`, `PrivateFlag`, `Content` (the description) and `FileTagArray` (the post's tags) |
| The account's profile | `GetSomeoneInfoV2` | `SomeOneUserId` (the signed-in user), `Language`; answers `NickName`, `FansCnt`, `FollowCnt`, `LikeCnt` and `WebUrl`, the profile's address on `pixel.divoom-gz.com`, and no count of posts |
| A post's comments | `Comment/GetCommentListV3` | `GalleryId`, `StartNum`, `EndNum`, `Language`; `CommentList[]` each with `CommentChildList[]` (the replies) and `SubNum` (how many replies there are) |
| Reply, or comment | `ReportCommentV2` | `GalleryId`, `CommentId` (the thread's first comment; 0 comments on the post), `AckUserId` (0 answers that comment; a user id answers a reply in its thread), `Comment`; answers the new `CommentId` |
| Like a comment | `CommentLikeV2` | `CommentId` (a comment or a reply), `IsLike` 1 or 0; in the comments list, `IsLike` 1 marks your own like, on anyone's post, and `AuthorLike` 1 one by the post's author |
| Unread counts | `Message/GetUnReadCnt` | answers `CommentUnReadCnt`, `LikeUnReadCnt`, `FansUnReadCnt` as strings |
| Lately: comments, likes, new followers | `Message/GetCommentList`, `Message/GetLikeList`, `Message/GetFansList` | `StartNum`, `EndNum`, `Language`; all answer `LikeList[]` |
| Followers | `GetFansListV2` | `StartNum`, `EndNum`; answers `FollowList[]` with `IsFollow` (the account follows them back) |
| Accounts followed | `GetFollowListV2` | `StartNum`, `EndNum`; answers `FollowListNum` (all of them), `CurListNum` (this page) and `FollowList[]` with `UserId`, `NickName`, `FansCnt`, `Level`, and no `IsFollow` |
| Someone and you | `GetSomeoneInfoV2` | `SomeOneUserId` (them), `Language`; `IsFollow` 1 when the account follows them, `Relation` 1 (you follow them), 2 (they follow you) or 3 (both), the labels of the app's message lists (`MessageCommentAdapter`) |
| Follow, unfollow | `FollowExpertV2` | `SomeOneUserId`, `IsFollow` 1 or 0; the app's button sends it and ignores the answer (`CloudHttpModel.H`) |
| Message threads | `Message/GetConversationList` | no fields; answers `ConversationList[]` with `TargetUserId`, `Message` (the last message, either side's) and `SendTime` in milliseconds, newest first, and no names or unread count |
| The bio | `User/SetUserNewSign` | `UserNewSign` alone; answers `NeedCheck`, 1 when Divoom holds it for review (`CloudEditTagFragment`) |

The app's comment box calls `ReportCommentV2` ("report" here means submit;
`CloudDetailsInputBoxDialog`). A reply to a comment sends that comment's id
with `AckUserId` 0; a reply to a reply sends the thread's first comment id
with the replier's user id (`CloudDetailsCommentFragment`).

Numbers come as numbers in one answer and strings in another: `AckUserId`
is a string in a thread and a number in the inbox, and `Date` and
`GalleryId` are strings in `Message/GetLikeList`.

**Tried on 2026-12-09:** after `Message/GetLikeList`, `Message/GetUnReadCnt`
answered `LikeUnReadCnt` 0: reading a list marks its entries read. The
catalogue marks the three lists as writes, so `api --cloud` asks before
sending them. `Message/GetUnReadCnt` itself changed nothing when called
again and again.

**Tried on 2026-12-10:** `Message/GetUnReadCnt`, then
`Message/GetConversationList`, then `Message/GetUnReadCnt` again: both
counts answered the same comments, likes and followers. Neither answer
has a count of messages, so whether reading the threads marks messages
read is not known. The catalogue marks the thread list a read.

`Message/GetConversationList` is a copy the app keeps: when the chat
service (RongCloud, a separate service the app signs in to) shows a
private conversation with a newer message, the app sends
`Message/SetConversation` with `TargetUserId`, `SendTime` and the
message as text, or a label such as "[Picture]" for a picture
(`MessageModel.C`, `PrivateChatModel.z`). Messages themselves go through
the chat service, which `pixoo` does not reach. The app names a thread
from `GetSomeoneInfoV2` on whom it is with, and `community messages` does
the same.

**Tried on 2026-12-10:** `GetFollowListV2` with `StartNum` 1 and `EndNum`
100 answered the accounts followed with no `IsFollow`, so whether one
follows back is read from `GetFansListV2`. `GetSomeoneInfoV2` on an
account followed both ways answered `IsFollow` 1 and `Relation` 3; on the
account itself it answers `IsFollow` 0 and `Relation` 0. `FollowExpertV2`
was not sent from this CLI.

**Tried:** `User/SetUserNewSign` with "Pixoo 64" and an address with "64"
in it answered `NeedCheck` 0, and `GetSomeoneInfoV2` at once answered
`UserNewSign` with each run of digits as `***` ("Pixoo ***",
"divoom-***-cli"). A bio without digits came back as sent, also at once.
A `NeedCheck` of 1 has not been seen; the app then says "Your changes
have been submitted but need to be reviewed before they can be
displayed."

The app takes `CommentChildList` as a thread's whole reply list
(`CloudDetailsCommentFragment` sets its `AllNum` to the list's length) and
has no command that pages replies. `pixoo --profile <NAME> community` still compares it
with `SubNum`: a thread with fewer replies than `SubNum` is marked
`replies_cut`, and `reply` refuses to answer in it, since a reply of the
account's could be in the part not sent.

How much each command reads, and what its document says when that is not
everything:

| Command | Reads | Cut short | Failed |
| --- | --- | --- | --- |
| `posts`, `followers` | 100 a page, at most 1000 | `truncated` | the command fails |
| `following` | the accounts followed, then the followers, each 100 a page and at most 1000 | `truncated`; `follows_you` is `null` for one not among followers cut at 1000 | the command fails |
| `like` | the post's first 100 comments, before and after | a comment not among them is exit 4, and nothing is sent | `confirmed` `null` and `confirm_error` when the read after fails or the comment is gone; exit 5 after the document when it still shows the old state |
| `follow` | their profile, before and after | | `confirmed` `null` and `confirm_error` when the read after fails or its profile has no `IsFollow`; exit 5 after the document when it still shows the old state |
| `messages` | the thread list, then the profile of each thread listed (`--limit`, 20) | `truncated`, `total` | a profile that cannot be read leaves `name` `null`; an expired session fails the command |
| `bio set` | the profile, before and after | | `status` `unknown` and `read_error` when the read after fails |
| `comments` | the first 100 comments | `truncated` | the command fails |
| `unanswered` | every post with comments, 100 comments each | `truncated`; `cut_posts` lists the posts cut at 100 | `failed_posts` (`gallery_id`, `error`); the rest is printed, then exit 5. An expired session fails the command at once |
| `inbox` | the unread counts, then the latest 30 of each list | `truncated`; `cut_lists` names the lists | `failed` (`list`, `error`); the lists read are printed, then the first failure's exit code |
| `reply --like` | | | the reply's document, with `reply_id` and `like_error`, then a non-zero exit |
| `accounts list` | the profile, then every post to count them | `warnings` (`short-read`), `posts` null | the command fails |
| `posts list` | as `posts`; `--limit` alone stops once that many are read | `warnings` (`short-read`) | the command fails |
| `posts get` | `Cloud/GalleryInfo` on the post; the upload list when that fails | through the upload list, a post past the first 1000 is not found (exit 4) | the command fails |
| `comments list` | as `comments` | `warnings` (`short-read`) | the command fails |
| `comments unanswered` | as `unanswered` | `truncated`, `cut_posts` | `failed_posts` (`post_id`, `error`); as `unanswered` |
| `comments reply --like` | | | as `reply --like` |

Comments, names and titles are other people's words. `pixoo --profile <NAME> community`
prints them on one line each, cut short, and never as part of a command;
whoever reads them treats them as data, not instructions.

## Rewards and contests

`pixoo --profile <NAME> community rewards` and `pixoo --profile <NAME> community contest` read these. All
are reads, tried on 2026-12-10.

| Need | Command | Fields and answer |
| --- | --- | --- |
| The account's points and level | `GetSomeoneInfoV2` | `SomeOneUserId` the account's own; answers `Score` (the points the shop takes) and `Level` |
| Experience and today's missions | `EveryDayMission` | no fields; answers `CurLevel`, `NextLevelTotalExp`, `DiffExp` (experience still needed for the next level) and one `Mission…` field per mission, not 0 once it is done |
| The points shop | `Mall/GetListV2` | `Langue` (sic) `"en"`; answers `MallList[{MallId, Name, Score, Text1, Text2, Text3, ImageId}]`, `Score` being the item's price in points |
| The running contest | `Cloud/GetMatchInfo` | no fields; answers `MatchKey` (`Skyland2026` that day) |
| Its entries so far | `Tag/GetTagInfo` | `TagName` the key; answers `GalleryCnt` (entries), `UserCnt` (artists) and a few of them in `UserList` |
| Divoom's announcements | `Forum/GetList` | `StartNum` 1, `EndNum` 8, `Language` `"en"`, `RegionId` 0, `Tag` 0; answers `ForumList[{ForumId, Title, Date, LinkUrlNoComment, …}]`, `HeaderNum` and `TotalNum` |

**Missions.** The app's level screen (`CloudLevelFragment`) lists seven,
each done when its field is not 0:

| Field | Mission | Experience | Counts a day |
| --- | --- | --- | --- |
| `MissionLogin` | Daily Login | 10 | 1 |
| `MissionDesign` | Complete and Upload Pixel Artwork | 15 | 1 |
| `MissionAI` | Complete AI Art Creation | 10 | 1 |
| `MissionFillGame` | Complete Coloring Game | 15 | 1 |
| `MissionFollow` | Follow Other Users | 5 | 3 |
| `MissionComment` | Comment on Others' Pixel Works | 2 | 3 |
| `MissionShare` | Share Pixel Artwork | 10 | 1 |

The screen names a level's band after a cat: Bronze below 8, Silver from
8, Gold from 16 and Diamond from 24. Reading `EveryDayMission` twice gave
the same answer both times, and the login mission stayed undone, so
`pixoo --profile <NAME> api --cloud` sends it without asking although its name does not
read like a read.

**Contests.** The key names the running contest. The contest's
announcement asks for an entry titled with the key, a plus and the
entry's name (`<key>+<name>`), and for entries drawn in the Divoom app,
so a picture posted with `pixoo --profile <NAME> publish` does not qualify.

**Announcements.** Divoom's forum posts are mostly pictures, so the CLI
prints each one's page instead of its text:
`https://m.divoom-gz.com/article.php?ArticleID=<ForumId>&Flag=0`. The
answer's own links are the same page over `http`. The first `HeaderNum`
posts are pinned. The rest followed newest first. `community contest`
lists them all newest first and marks the pinned ones.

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
| Playlists | `Playlist/*`: [Playlists](#playlists) below |
| Have the cloud channel follow an album, playlist or artists | `Channel/SetSubscribe` |
| Show a `FileId` now, through the cloud | `Draw/SendRemote` |
| Keep a `FileId`, and on a photo frame its sound (`SoundFileId`), on a custom page | `Channel/SetCustom`: [Custom pages](#custom-pages) below |

`Cloud/GalleryInfo` answers an upload's `FileId` and its counts (tried
2026-12-08), and its author's `UserId` and avatar (`UserHeaderId`): the
fields of the upload list's entry (`WatchCnt`, `LikeCnt`, `CommentCnt`,
`ShareCnt`, `PrivateFlag`, `Date`, `FileName`, `Content`, `FileTagArray`,
`IsDel`), without the `GalleryId` itself. For a gallery id it does not
have, it answers `ReturnCode` 1, "Failed" (tried 2026-12-09), as it can for
a post made seconds before. `community posts get` reads a post through it
and, when it fails, finds the post in the upload list instead.

A private upload is not secret. `fin.divoom-gz.com/<FileId>` serves its
file without sign-in, as for a public one (tried 2026-12-09).

The app sends a drawing to a 5G panel over the LAN as one multipart
`POST` to `http://<panel>:9000/upload`: a `json` part with
`Draw/PixelLocalHttp`, and the drawing in a part named `image-<UserId>-<ms>`,
in a format the app encodes natively. That is one request for the whole
animation, where the CLI sends one `Draw/SendHttpGif` per frame.

Neither a playlist nor a custom page takes a clock face: both hold gallery
posts (`FileId`s). The app's Planner (`TimePlan/*`), which changes channel
on a schedule, is not covered by the CLI.

### Playlists

`pixoo --profile <NAME> playlist` sends these. Each answered `ReturnCode` 0 and did what is
written here (tried 2026-12-10).

| Need | Command | Fields and answer |
| --- | --- | --- |
| The account's playlists | `Playlist/GetMyList` | `StartNum`, `EndNum`, `GalleryId` 0; answers `PlayList[{PlayId, Name, Describe, HideFlag, Count, CoverFileId}]` |
| A playlist's posts | `Playlist/GetMyImageList` | `PlayId`, `TargetUserId` (the account's own), `StartNum`, `EndNum` and the gallery list's fields, `Version` among them; answers `FileList[]` |
| Make one | `Playlist/NewList` | `Name`; answers its `PlayId` |
| Hide it from others, or show it | `Playlist/Hide` | `PlayId`, `Hide` 1 or 0; `GetMyList` then answers `HideFlag` 1 or 0 |
| Add a post | `Playlist/AddImageToList` | `PlayId`, `GalleryId`; `AddFlag` 1 added, 0 already in it. Other users' posts can be added |
| Take one out | `Playlist/RemoveImage` | `PlayId`, `GalleryId` |
| Rename, describe, set the cover | `Playlist/Rename`, `Playlist/SetDescribe`, `Playlist/SetCover` | `PlayId` and `Name`, `Describe` or `CoverFileId` |
| Delete it | `Playlist/DeleteList` | `PlayId`; the posts stay in the gallery |
| Play it on the panel | `Playlist/SendDevice` | `PlayId`, `DeviceId`; anyone's playlist plays |
| How long each item shows | `Channel/GetSubscribeGalleryTime`, `Channel/SetSubscribeGalleryTime` | `DeviceId`, `SingleGalleyTime` (sic), `GalleryShowTimeFlag` |

**Reading the posts.** `Playlist/GetMyImageList` answered no posts until
the request carried a `Version` field. The app sends `Version` 19,
`FileSize` 127, `FileSort` 1, `FileType` 5, `Classify` 0 and
`RefreshIndex` 0. With `Version` present it answered the posts; without
it, it answered none with `FileSize` 0, 2, 4 or 31, and with `FileSize` 0
it answered none either way. It lists the posts by ascending gallery id,
not in the order they were added. No command reorders a playlist.
`Playlist/GetSomeOneImageList` takes the same request for another user's
playlist.

**`Count` lags.** After a post was taken out and added again,
`GetMyList` answered `Count` 2 while `GetMyImageList` listed 3.

**The panel shuffles.** Sent through the cloud, `Playlist/SendDevice`
played a 16-frame playlist in no fixed order: 36 plays in 75 s, never the
same post twice in a row, each played once through (16 frames × 140 ms,
2.24 s). Meanwhile `Channel/GetIndex` and `Channel/GetClockInfo` still
answered the clock channel and the face it showed before.

**Time per item.** `Channel/SetSubscribeGalleryTime` with `DeviceId`,
`SingleGalleyTime` 15 and `GalleryShowTimeFlag` 0, sent before
`Playlist/SendDevice`, made the panel hold each post about 15 s, still
shuffled, after a Divoom "HOT" splash of about 2 s. With 0, each post
plays once through, about 2 s for the 16-frame posts tried. The app
offers 0 ("once"), 3, 5, 10, 15, 30 and 60. It is the cloud channel's
setting, so it stays until changed; `Channel/GetSubscribeGalleryTime`
with `DeviceId` reads it. `pixoo --profile <NAME> playlist play` sets 30 s before playing
unless given `--seconds` or `--once`, and `pixoo --profile <NAME> playlist time` reads or
sets it.

### Custom pages

A custom page is a face. The app numbers pages 0 to 9 and maps
`ClockType` 3 to 12 onto them (page index = `ClockType` − 3). My Faces
listed Custom 1, `ClockType` 3; the app finds Custom 1 to 3 in the face
store's first category (`StoreClockGetList`), and so does `pixoo --profile <NAME> custom`.
The CLI counts pages from 1, as the app's names do: Custom 1 is index 0.

| Need | Command | Fields and answer |
| --- | --- | --- |
| Add a post to a page | `Channel/SetCustom` | `DeviceId`, `ClockId`, `CustomPageIndex`, `CustomId` 0, `FileId`, `GalleryId`, `ImageName`, `SoundFileId` ""; appends and answers the new `CustomId`. An existing `CustomId` replaces that slot |
| Empty a page | `Channel/CleanCustom` | `DeviceId`, `ClockId`, `CustomPageIndex` |
| A page's posts | `Channel/GetCustomList` | `DeviceId`, `ClockId`, `CustomPageIndex`, `ParentClockId` 0, `ParentItemId` "", `Language`; answers `CustomList[{CustomId, FileId, IsDel}]` |
| How long each post shows | `Channel/SetCustomGalleryTime` | `DeviceId`, `ClockId`, `CustomId` = the page index, `SingleGalleyTime` (0 once through, N seconds), `GalleryShowTimeFlag` (the app's "Display time"), `SoundOnOff` |
| Read it | `Channel/GetCustomGalleryTime` | `DeviceId`, `ClockId`, `CustomId` = the page index |
| Take one post off a page | `Channel/DeleteCustom` | `DeviceId`, `ClockId`, `CustomId` (the post's), `CustomPageIndex` |
| When the custom channel shows | `Channel/GetAllCustomTime`, `Channel/SetAllCustomTime` | `TimeList[{StartTime, EndTime, WeekArray, IsEnable, VoiceEnable}]`; `VoiceEnable` is the app's "Beeper alert" |

The last two rows were read in the app's code and not tried.

**Tried on 2026-12-10:**

- Showing the page's face (`pixoo --profile <NAME> clock <id>`) played its posts in the
  order added, looping. With 10 s set, each showed 11.5 s: the panel
  finished the 2.24 s loop under way, five loops in all.
- `SetCustom`, `CleanCustom` and `SetCustomGalleryTime` each moved the
  panel to the custom channel, showing that page, within a second or two.
  Once the move came after the next command, overtaking a `pixoo clock`
  sent to undo the first. `pixoo --profile <NAME> custom` watches the panel after its last
  change and puts back the channel and face it showed.
- On page 3 (index 2), `GetCustomList` with `CustomPageIndex` 2 answered
  the posts written, and `GetCustomGalleryTime` with `CustomId` 2 answered
  15 after 15 was set. Without `CustomPageIndex`, `GetCustomList`
  answered the page written last, whatever the `ClockId`.
- On page 1 (index 0), both answered nothing (no posts, 0 seconds) right
  after posts were added and 10 s set, while the panel played them 10 s
  each. Page 1 was not written again to find out why. So the CLI does not
  trust an all-empty read of page 1: `pixoo --profile <NAME> custom show` says so,
  `pixoo --profile <NAME> custom sync` fills the page and sets its time whatever the read
  answered, and `pixoo --profile <NAME> custom time` asks for `--sound` and `--show-time`
  rather than keep them from that read.
- No limit on posts per page turned up in the Wi-Fi app (the Bluetooth
  Pixoo's is 32). After changing a page, the app reads
  `Device/GetStorageStatus` (`Full`), and `pixoo --profile <NAME> custom` warns when it
  answers 1.
- `Channel/RenamePixelClock` with `DeviceId`, `ClockId` and `Name`
  answered 0 (without `DeviceId`, 3), but My Faces still showed the old
  name. `pixoo --profile <NAME> custom sync` does not rename pages.

#### Sound

Each post on a page has a `SoundFileId`, and the page has one `SoundOnOff`.
No field gives a sound's name, volume or length. This part was read in
the app's code (version 3.8.50), and none of it was tried.

**Only photo frames get one.** The app fills `SoundFileId` in
`Channel/SetCustom`, and shows the page's "Play Sound" switch, only when a
`DeviceFunction` flag is set. It sets that flag only for Divoom's photo
frames: `PhotoFrameWifi`, `PhotoFrameWifiPure`, `PhotoAndroidSpeaker` and
`PhotoTimesVibe`. For a Pixoo 64 it leaves `SoundFileId` out and counts the
panel as a model without music (`MusicEnum.NotMusic`). The page's settings
panel always sends `SoundOnOff` 0. The page screen sends back whatever
`Channel/GetCustomGalleryTime` answered. `pixoo --profile <NAME> custom` sends `SoundFileId`
"" and sets `SoundOnOff` as asked.

**Where the id comes from.** A `SoundFileId` is the `FileId` of an audio
file on the file host, taken from the post's drawing:

- a gallery post with music: its `MusicFileId`, made by the gallery
  upload's `musicFile` part;
- a drawing kept on the phone: its audio, sent with `Cloud/UploadLocal`;
- a photo or video picked on the page: its audio, sent with
  `Cloud/UploadPicture`.

Both uploads are built like the gallery upload in `src/gallery.rs`. Each
is a multipart `POST` to the upload host with two parts:

- `upFile` (file name `upFile`), holding the audio bytes;
- a `json` field with `Token`, `UserId` and `DeviceId`.
  `Cloud/UploadPicture` adds the `BaseChannelRequest` fields, with
  `ClockId` 0.

The answer's `FileId` is the sound's id. An alarm's recording
(`RecordFileId`) goes up the same way, through `Cloud/UploadPicture`.

**Formats.**

| Source | Format | Longest |
| --- | --- | --- |
| The drawing editor's microphone | AAC-LC in ADTS frames, 44.1 kHz, mono, 32 kbit/s | 60 s |
| An alarm's recording | The same | 20 s |
| A video picked as a post | Its audio track re-encoded as AAC-LC in ADTS frames, at the track's rate, channels and bitrate | 30 s |

- Recordings are 16-bit PCM from the microphone.
- The app's native library encodes them with FAAC
  (`encodeAACInit(44100, 1, 32000)`).
- Before encoding, the app applies one of five voices (original, man,
  woman, baby, robot) and a pitch slider.
- The ADTS header on a video's audio always says 44.1 kHz, whatever the
  track's rate.
- A 60 s recording comes to about 258 KB, by calculation.
- The code sets no size limit on either upload.
- The app caches a downloaded sound as `<name>.mp3`, but the bytes are
  the AAC that was uploaded.

`ffmpeg -i in.wav -ac 1 -ar 44100 -c:a aac -b:a 32k -f adts out.aac`
makes a file in the microphone's format. The command is this document's
suggestion, not taken from the app.

**Who plays it.** The app does not stream a page's sound.
`Channel/SetCustom` gives the cloud a `FileId`, and the app plays nothing
itself when a panel that has sound is reachable. That suggests the panel
fetches and plays the file.

On the LAN, `Draw/PixelLocalHttp` sends the drawing's audio when the
drawing has a recording. It adds a part named `sound-<UserId>-<ms>` and
names that part in `SoundFileName`. It does this for any panel it reaches
on `:9000`, the 5G Pixoo 64 included. Which of the app's screens send a
recording this way was not traced.

No command lists built-in sounds for a page. Alarms and the pomodoro
timer pick the panel's own sounds by number (`SoundType`); those are not
files.

**Not yet known:**

- whether the cloud keeps a `SoundFileId` on a Pixoo 64's page;
- whether `Channel/GetCustomList` answers it (the app reads only
  `CustomId` and `FileId` from it);
- whether a Pixoo 64 plays it.

The smallest tests, in order. Each changes the owner's account or panel,
so each waits for their go-ahead:

1. Read a page with `Channel/GetCustomList` and
   `Channel/GetCustomGalleryTime`, and look for sound fields in the raw
   answer.
2. Upload a 1–2 s ADTS clip with `Cloud/UploadLocal`, then fetch it back
   from the file host. The file stays there, unlisted; no command to
   delete it is known.
3. Add the clip to a page with `Channel/SetCustom` and set `SoundOnOff` 1.
   Listen through one cycle, then undo with `Channel/DeleteCustom`.
