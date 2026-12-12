# Divoom's cloud: sign-in and the gallery

How the Divoom Android app (version 3.8.50) signs in and publishes a
drawing to the shared gallery. Divoom publishes no API for this. Everything
here was read from the app's code, decompiled with jadx; the frame encoder,
which is native, was read from `libtimebox.so`. Class names are the
decompiled ones. `src/gallery.rs` implements it.

**Tried against the live service on 2026-12-07,** with one account:

- Sign-in with an e-mail address and its password worked. An account name
  Divoom does not know is refused with the message "Email is not
  registered", and a wrong password with "Password is not match".
- A private publish answered 0 with a `GalleryId`, and the drawing showed
  and animated in the app's list of the account's uploads. A public publish
  answered 0 as well, not 22: it was not held for review.
- Removing the private drawing answered 0.
- A token was refused with 11 about ten minutes after sign-in, just after
  the owner opened the app on their phone; a new sign-in worked. Opening or
  signing in to the app probably replaces the account's token, so a session
  here may not outlast the next use of the app.

Still not known:

- whether the server checks `FileMD5` against the file, or checks the file
  at all (every upload so far sent the right one);
- how long a token lasts when the app is not used;
- whether the server looks at the `User-Agent`.

## Hosts

Outside China the app uses these hosts. A device whose country code
contains `CN` uses others (`HttpCommand`).

| Purpose | Host |
| --- | --- |
| Commands, sign-in | `https://appin.divoom-gz.com` |
| Uploads | `https://appusa.divoom-gz.com` |
| File downloads | `https://fin.divoom-gz.com` |

`PIXOO_DIVOOM_API` and `PIXOO_DIVOOM_UPLOAD` replace the first two (https,
or http to this machine), for an account served elsewhere or a test stub.

The app sends no request signature, timestamp, nonce or version header:

- the only headers are `Connection: close` and OkHttp's `User-Agent`;
- its trust manager accepts any certificate (`OkHttpUtils.initNormalSSL`);
  this CLI checks certificates as usual.

[divoom-app.md](divoom-app.md) covers the app's other commands: clock
faces, settings, playlists and how it reaches the panel.

## Sign-in

`POST /UserLogin`, JSON (`LoginServer`, `UserLoginRequest`).

| Field | Value |
| --- | --- |
| `Command` | `UserLogin` |
| `Email` | what the owner types in the app's account field: an e-mail address, a phone number or an account name, sent unchanged (`LoginFragment`, `LoginServer`) |
| `Password` | lowercase hex MD5 of the password, each UTF-16 unit cut to its low byte first (the MD5 of the UTF-8 bytes for an ASCII password) |
| `TimeZone` | the UTC offset in hours, such as `+1` |
| `CountryISOCode`, `Language` | the phone's region and language |
| `DeviceId` | 0 |

The answer's `ReturnCode` 0 means signed in. `Token` and `UserId` (both
integers) then go in every request's JSON. `pixoo --profile <NAME> auth login` keeps those
two and the account in the profile's vault entry (`<storage name>/session`), or in
the keychain item `divoom-session` (`piekstra.pixoo`) for the profile that
adopted the sign-in kept before profiles, never the password. The app defines a `UserLogout`
command but never calls it, so `pixoo --profile <NAME> auth logout` only forgets the
session here; the token lapses on Divoom's schedule.

## Publishing

One request: `POST /Cloud/GalleryUploadV3` on the upload host, as
`multipart/form-data` (`p057f4/g`, `OkHttpUtils.uploadFile`). The app
switches to `Cloud/GalleryAsyncUploadV3` when the parts total 500,000
bytes or more. A 64×64 animation is never that large.

| Part | Content |
| --- | --- |
| `pixelFile` | the drawing in the format below; the part's file name is `pixelFile` and its content type `multipart/form-data` |
| `musicFile`, `layerFile` | only for drawings with music or editor layers |
| `json` | the request, as text |

The request's fields (`GalleryUploadRequestV2`). A null field is left out.

| Field | For a 64×64 animation |
| --- | --- |
| `Token`, `UserId` | from sign-in |
| `FileName` | the title |
| `Content` | the description |
| `FileTagArray` | the description's `#words`, without `#`, each once; left out if none |
| `Classify` | the category: 1 default, 3 cartoon, 4 emoji, 5 everyday, 6 nature, 7 symbol, 8 pattern, 9 creative, 12 photo, 15 gadget, 16 business, 17 holiday (`CloudClassifyModel`) |
| `FileType` | 3, a multi-tile animation (0 picture, 1 animation, 2 multi-tile picture) |
| `FileSize` | 4, meaning 64×64 (1 is 16×16, 2 is 32×32) |
| `Version` | 5; 9 above 60 frames; 12 when `CopyrightFlag` is 1 |
| `PrivateFlag` | 1 to show it only to the owner |
| `CopyrightFlag` | 1 to stop others editing, saving or sharing it |
| `HideFlag`, `PhotoFlag`, `AIFlag`, `ReviewFlag`, `OriginalGalleryId` | 0 |
| `IsAndroid` | 1 |
| `DeviceId` | the bound panel's id in the app; 0 here |
| `FileMD5` | lowercase hex MD5 of the frames' RGB bytes, row by row, frame after frame: not the MD5 of the uploaded file |

The answer's `ReturnCode` decides the outcome (`HTTP_CODE`):

| Code | Meaning |
| --- | --- |
| 0 | published; `GalleryId` names it |
| 22 | uploaded, held for review |
| 11 | the token is not valid: sign in again |
| 16 | the gallery already has a drawing with this `FileMD5` |
| 19 | publishing too often |
| 24 | the account may not publish |

An upload cut off after it was sent (a timeout, a dropped connection, an
HTTP error) has an unknown outcome: the server may have stored it. `publish`
says so rather than reporting a failure, since a second attempt with the
same pixels is refused with 16. Its `error.reason` is `outcome_unknown`;
an upload that never left (no connection) is `not_sent`; one refused with
16 is `already_posted`. `publish --queue` refuses a drawing that waits in the
queue for the same account and no profile with `already_queued`.

A gateway timeout (HTTP 504) is the usual case. Three seen in one queue
run, within 30 minutes:

| Request | In the gallery |
| --- | --- |
| first | never (posting it again made exactly one) |
| second | 55 seconds after the request |
| third | not 30 seconds after the request, after the 504 had come back; there at 38 seconds |

So a post can be listed after the 504 arrives, and one missing at a
first look may still appear.

### Publishing limits

The gallery refuses an account that posts too often with `ReturnCode` 19.
It does not say what the limit is or when the refusal lifts, and the app
has no retry of its own (it shows the message). What has been seen,
posting 64×64 animations:

| Posts | Spacing | Answer |
| --- | --- | --- |
| 12 | a few seconds apart | all taken |
| 28, about two hours later | about 15 seconds apart | all taken |
| the next, a minute later | | 19 |
| again, 20 minutes on | | 19 |

So 40 posts in a little over two hours, 28 of them in seven minutes, met
the limit, and it still held 20 minutes later. Face shares
(`Channel/UploadClockConfig`) went between those posts and were not
refused. The refused upload is not stored: the same pixels can go again
once the refusal lifts.

How the CLI deals with it:

- A refused upload's `error.reason` is `rate_limited` (exit 5).
- The CLI keeps a record in `state/publish-queue.json` beside the config:
  for each Divoom account, when the last post went up, and when the
  gallery last refused one. After a refusal it holds posts for 20
  minutes, then 40, 80 and at most 120 after each further refusal in a
  row. A post that goes up starts that over. Posting as one account
  leaves another's record alone.
- While a hold lasts, `publish` refuses before sending (`rate_limited`
  again), so it does not add another refused attempt. `publish --wait`
  waits the hold out and tries again, and keeps doing so until the post
  goes up.
- `publish --queue` adds the post to a queue instead, encoded and checked
  then. `publish-queue run` posts the queue one at a time, 5 minutes apart
  by default (`--gap`), and waits out each refusal on the same schedule.
  It stops at a post that fails for any other reason. When the answer to
  an upload is lost, or the gallery refuses it with 16 (it already has
  those pixels), the run looks for the post in the account's 50 newest
  posts (`GetMyUploadListV3`) after 1, 3 and 8 minutes: a post with the
  job's title, description and visibility, made no earlier than the
  upload, that no other job holds. The list has no pixel hash, so this
  relies on those three telling the account's posts apart: two alike
  posted in the same minutes, from the app or another machine, could be
  taken for each other. A listed post with the job's title and
  visibility is ruled out if its date is older than the upload. One that
  is not ruled out, and has no description or no date, stops the look,
  since it can be neither ruled in nor out. Other posts are not read that
  closely. After
  a 16 the post is an earlier try's, already listed: the run looks once,
  at once, for one made since the job was added. A post found by looking
  moves the record of the last post only forward, and lifts a refusal
  only when it was made after it. Found, the job is recorded as posted, with the
  FileId from the list, and the log names the gallery id and the time it
  went up. A lost answer still missing after 8 minutes goes again in its
  turn; a second one for the same job that run, a 16 with no post found,
  and a last look that fails all stop the run with the job unknown.
  Signed out during a look stops it at once (exit 3), the job unknown. So
  does a run stopped while sending. An unknown job waits for
  `publish-queue retry` or `remove`, after a look in the app; `retry
  --gallery-id ID` records one found there, so only its face share is
  left. Each queued post records the profile it was queued under, and only
  `pixoo --profile <NAME> publish-queue run` for that profile posts it. It
  also records that profile's Divoom account, when it is queued or once it is
  known, and a run signed in to another account refuses it (exit 2). Posts
  queued before profiles go up as the profile that adopted the earlier
  sign-in; until one has, a run refuses (exit 2). `--share-face` shares a clock face once its post is up, with
  `{file_id}` in a `--share-set` value standing for the post's FileId.
  The FileId comes from `Cloud/GalleryInfo` (a post the run found by
  looking already has it), which can answer "Failed" for a post made
  seconds before; the lookup is asked again after 30
  seconds, 2 minutes and 5 minutes before the run stops. The share
  itself (`Channel/UploadClockConfig`) publishes, so it is sent once. A
  job stopped at either keeps its gallery id, so `publish-queue retry`
  shares it without posting it again.

## Removing a drawing

`POST /DeleteGalleryV2` on the commands host, JSON: `Command`
`DeleteGalleryV2`, `GalleryId`, `Token`, `UserId` (`CloudModelV2`,
`DeleteGalleryV2Request`). `ReturnCode` 0 means removed. Whether a removed
drawing's `FileMD5` can be published again is not known.

## The 64×64 animation format (file type 26)

The file is assembled in Java (`W3/c`). The frame encoder is native code
(`NDKMain.PixelEncode64` in `libtimebox.so`). Neither uses AES or LZO; the
AES key in the app is for older 16×16 types. APIxoo's `AnimMulti64Decoder`
reads this format, and `src/gallery.rs` tests the encoder against a port of
it.

The file is a 6-byte header followed by one record per frame:

| Bytes | Content |
| --- | --- |
| 1 | `1A` |
| 1 | frame count, at most 92 |
| 2 | ms per frame, big-endian, at least 40; one value for every frame |
| 2 | `04 04`: 4×4 tiles of 16×16 |
| per frame | its chunk's length (u32 big-endian), then the chunk |

The app reduces each frame to at most 255 colours first. `publish` maps
the whole animation to one palette of at most 255 colours, which is
stricter. A frame's pixels
are stored in 16×16 tiles, left to right then top to bottom, each tile row
by row. Each chunk is laid out as follows:

| Offset | Content |
| --- | --- |
| 0 | `AA` |
| 1 | chunk length, u16 little-endian: 8 + 3n + 512·b |
| 3 | 500, u16 little-endian; readers ignore it |
| 5 | `0C` |
| 6 | n, the colour count, u16 little-endian |
| 8 | n RGB colours, in order of first use |
| 8 + 3n | 4096 colour indices, b bits each, packed least significant bit first |

The bit width b is ceil(log2 n), and 0 for a single colour.
