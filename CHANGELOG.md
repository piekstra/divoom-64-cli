# Changelog

## 0.2.0 (unreleased)

- **Profiles, and `--profile <NAME>` is required on every command that acts
  on a Divoom account.** There is no default profile and no environment
  variable for one; a lone profile is never picked. Without the flag such a
  command exits 2 before the panel, the network or the keychain, listing the
  profiles and how to pass one. Callers must now pass it to `auth login`,
  `auth status`, `auth logout` and `auth key`, `publish`, `publish-design`,
  `publish-queue run`, `unpublish`, `face`, `playlist`, `custom`, `avatar`,
  `community`, `clock <id>` and `api --cloud`. Commands that only talk to
  the panel on this network, render offline or run the local daemon need
  none: `show`, `text`, `preview`, `check`, `export`, `video`, `tune`,
  `scene`, `notify`, `overlay`, the panel settings and tools, `clock` with
  no face, `api` without `--cloud`, `ambient`, `feed`, `music`, `daemon`,
  `discover`, `status`, `observe`, `publish-queue list|retry|remove|prune`,
  `auth set-credential` (the machine's GIPHY key), `config`, `profiles`,
  `mcp` (every MCP tool is device-only),
  `self-update`, `completions` and `info`.
- **Adopt the existing sign-in once after upgrading:** `pixoo profiles adopt
  <NAME>`. It names the Divoom session kept before profiles (the keychain
  item `divoom-session`) as that profile without moving it, so macOS asks
  nothing new. Then pass `--profile <NAME>` everywhere the account is used.
- `profiles list|add|rename|remove|adopt|leftovers` (profile-list/v1,
  profile-change/v1). A profile added since keeps its session in the vault
  (`~/.config/pixoo/vault/`, entry `<storage name>/session`, its key the
  keychain item `vault-key`), and `remove` deletes it. Removing the adopted
  profile deletes `divoom-session`.
- A profile's sign-in and queued posts are kept under its storage name,
  which it gets when it is added or adopted and keeps through `profiles
  rename`, so a rename moves nothing, can run while a command runs as the
  profile, and cannot be cut off halfway. A profile removed and added again
  has none of the earlier one's sign-in or posts, and a sign-in that ends
  after its profile was removed is not stored (exit 1).
- `profiles leftovers` (profile-leftovers/v1) lists what is kept under a
  storage name no profile has, a sign-in or posts still waiting, and
  `--remove <STORAGE_NAME>` removes it (profile-leftover-removed/v1). That
  cannot be undone: it asks first unless `--force`, and another `--config` may
  have a profile stored there. A note on stderr names the posts it would drop.
- `publish --queue` refuses (exit 2) a drawing that waits in the queue for the
  same Divoom account and a profile the config no longer has, as after a
  config was lost, with the reason `already_queued`; `--again` queues it. When the waiting
  post is for another account, or it can't tell, it warns on stderr, also with
  `--quiet`, and queues the drawing; `waiting_for_no_profile` in `--json` has
  those jobs' ids. The refusal or warning comes before the question. "A lost config" in the README puts such posts back under their
  profile. What went out is recorded by Divoom account, so `publish-design`
  never depends on the config for that.
- These refusals now carry a reason: `queued_for_another_account`
  (`publish-queue run`, `auth login`), `queued_before_profiles`
  (`publish-queue run`), `nothing_to_post` (`publish-design`) and
  `playlist_item_invalid` (`playlist cover`, `custom set` and `custom add`).
  Exit 2 as before.
- `auth login` stops, with nothing changed, when posts that name no account
  wait and the keychain does not give the stored sign-in (a dialog denied or
  not answered, or no access). It took the posts for the new account. Only a
  sign-in that is lost or damaged is taken as none.
- `publish-design` finds the post when the gallery says it already has the
  art's pixels, in the same run, and goes on to the face: also one made by an
  earlier try whose answer was lost, or in the app. It looked only for a post
  as new as the refused upload, and so never found it. Without a match it
  exits 5 with `already_posted` as before, says what it searched, and names
  `--part face`, which shares the face without it. A look that could not be
  made keeps its own reason, so the next run tries again. An `--again` that is not sent no longer clears the record of the post
  before it. `state/published-designs.json` gains `refused`, which earlier
  builds ignore.
- `profiles remove` needs no vault key, so a lost one does not stop it.
- `profiles add`, `adopt` and `rename` refuse the name `drive` (exit 2).
- Builds between 0.1.x and 0.2.0 that already had profiles kept them under
  their names. Their config, vault and queue work as they are, with no new
  sign-in. Once a profile is added, adopted or renamed by this version, those
  builds refuse the config.
- `auth status` and `auth login` report `profile`. `auth key` checks the
  adopted profile's keychain item, or the vault's key for a profile signed
  in since. The GIPHY key and the `mcp --http` token stay one keychain item
  each for the machine. `auth logout --forget` signs out only the profile
  named, and deletes those two as before; it never touches another
  profile's sign-in. The sign-in kept before profiles is removed only when
  the profile named is the one that adopted it. It deletes the vault's key
  too once nothing is left in the vault (`vault_empty` in `--json`).
- The MCP server's instructions and auth errors ask for `pixoo --profile
  <NAME> auth login --account <account>`, and every help text, error and
  remedy that names an account command includes `--profile <NAME>`.
- Every config write (`config set|unset`, `discover --save`, `feed
  add|remove`, the MCP server's feed actions, `profiles`) changes the file
  as it is now, under a lock (`~/.config/pixoo/config.json.lock`), so two
  commands at once both keep their change. A command that waits 10 s for
  the lock fails with exit 5 and writes nothing. 0.1.x takes no lock:
  restart a running `pixoo mcp` server after upgrading.
- A post added with `publish --queue` belongs to the profile it was queued
  under, and only that profile's `publish-queue run` posts it. One queued
  by 0.1.x goes up as the profile that adopts the earlier sign-in; while
  such posts wait and no profile has adopted it, `publish-queue run` exits 2
  and posts nothing, with any flags.
  `publish-queue list` shows the profile by the name it has now, or for one the
  config no longer has its storage name with `profile_removed` true (in text
  `(removed)`; a hold lists those in `removed_profiles`). `profiles
  rename` keeps the posts with it, and `profiles remove` refuses (exit 2) while any wait, saying
  what to do about each by its state.
- `publish-queue run`'s `queued` and `needs_a_look` now count only the posts
  of the profile it runs as. What it leaves is in the new
  `waiting_other_profiles` (a count per profile), in
  `waiting_removed_profiles` (the same by storage name, for profiles the
  config no longer has) and in its result line. That
  counts every post that is not done, so unlike `queued` it includes ones
  that failed or may already be posted and need a look. A note on stderr says
  which command posts those that can go, and to use `publish-queue list` and
  `retry <id>` for the others. Its exit code stays 0.
- A queued post also keeps the Divoom account its profile is signed in to
  (`user_id` in `publish-queue list --json`), read without a keychain dialog
  when it is queued, or filled in once that account is known. `publish-queue
  run` refuses (exit 2) before posting when one is for another account, and
  `auth login` refuses (exit 2, the sign-in unchanged) to change the account
  of a profile with posts waiting. When nothing says which account waiting
  posts are for, `auth login` warns that they go up as the one signed in
  (`queued_posts_claimed` in `--json`).
- The time of the last post and the gallery's last refusal are kept per
  Divoom account, so posting as one no longer clears another's. `publish-queue
  list` reports each hold in `holds`; its `last_post` is the latest of all
  accounts, `refused_at` and `held_until` are those of the longest hold, and
  `next_post` is when the first queued post can go.
- `state/publish-queue.json` is layout 2. Layout 1 loads and is rewritten at
  the first change; 0.1.x refuses layout 2 without posting, a run of it still
  going included.
- The vault is one for every config on the computer. With `--config` naming
  a config other than the default, `profiles remove` and `auth logout` refuse
  (exit 2, nothing changed) to remove a sign-in that a profile of the default
  config uses too, `profiles leftovers --remove` refuses a storage name that a
  profile of the default config has, and `auth login` refuses to replace it with another
  account's. That is so for the sign-in from before profiles, and for two
  profiles with one storage name, as in a copy of the config.
- `publish-design --dry-run` reports what went out as the profile's own
  account, not whichever account this computer last posted as. When it cannot
  tell which account that is, it says the record was not checked
  (`record_checked` false in `--json`).
- `profiles add` says so when this computer posted to Divoom before its
  first profile, since the new profile does not have that sign-in.
- `profiles remove` refuses (exit 2, nothing changed) while a command is
  running as that profile, a post or a queue run included, and a command
  that starts during one waits up to 10 s for it.
- Commands printed in hints and errors name the profile in use.
- cli-common v0.55.0.

### Rolling back to 0.1.x

0.1.x reads the same config, but the next time it saves one (`config set`,
`config unset`, `discover --save`, `feed add`, `feed remove`, or the MCP
server's feed actions) it drops the `profiles` section. It refuses the publish
queue once 0.2.0 has written it ("written by a newer pixoo"), an empty one
included, and then neither posts, queues nor lists anything. That is
deliberate: it would post every profile's jobs as the one sign-in it reads.

1. Post what is queued with `pixoo --profile <NAME> publish-queue run` for
   each profile, or leave it for when 0.2.0 is back. Then stop any
   `publish-queue run`, `pixoo mcp` and daemon. Start the services again only
   after step 3, here and going forward:

   - The daemon of `pixoo daemon install` on macOS:
     - stop: `launchctl bootout gui/$(id -u)/io.github.piekstra.pixoo`
     - start: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/io.github.piekstra.pixoo.plist`
   - The same daemon on Linux:
     - stop: `systemctl --user stop pixoo.service`
     - start: `systemctl --user start pixoo.service`
   - The connector's `pixoo mcp --http` agent on macOS:
     - stop: `launchctl bootout gui/$(id -u)/com.piekstra.pixoo-mcp-http`
     - start: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.piekstra.pixoo-mcp-http.plist`

   None of them passes `--profile`, so they need no edit. A job of your own
   that does (a scheduled `publish-queue run`, say) has to drop it, since
   0.1.x refuses the flag, and take it up again with 0.2.0.
2. Before installing 0.1.x, set 0.2.0's config and queue aside. The queue's
   drawings go with it, since 0.1.x numbers its jobs from 1 again and would
   write over them. Run again, this stops at `mkdir` and changes nothing:

   ```sh
   (cd ~/.config/pixoo && mkdir saved-0.2.0 && cp -p config.json saved-0.2.0/ &&
     for f in publish-queue.json publish-queue; do
       if [ -e "state/$f" ]; then mv "state/$f" saved-0.2.0/ || exit 1; fi
     done)
   ```

3. With 0.1.x installed, run `pixoo auth status` first, before anything
   posts. 0.1.x has one sign-in, the adopted profile's, and that may have been
   changed to another Divoom account since the upgrade. If it is not the
   account you mean to post as, run `pixoo auth login --account <account>`.
   A profile signed in since the upgrade is not seen. The publish pace was set
   aside too, so wait two hours before posting if the gallery refused a post
   recently.

Going forward to 0.2.0 again:

1. Post or remove what 0.1.x has queued, and stop what is running, as above.
2. With 0.2.0 installed, before any other command, put its files back. 0.1.x's
   own are kept in `saved-0.1`; a setting changed under 0.1.x has to be made
   again. A config that still has its `profiles` was never saved by 0.1.x and
   stays as it is. Run again, this changes nothing either:

   ```sh
   (cd ~/.config/pixoo && test -e saved-0.2.0/config.json && mkdir saved-0.1 &&
     for f in publish-queue.json publish-queue; do
       if [ -e "state/$f" ]; then mv "state/$f" saved-0.1/ || exit 1; fi
       if [ -e "saved-0.2.0/$f" ]; then mv "saved-0.2.0/$f" state/ || exit 1; fi
     done &&
     if grep -q '"profiles": {' config.json; then rm saved-0.2.0/config.json
     else mv config.json saved-0.1/ && mv saved-0.2.0/config.json config.json; fi &&
     rmdir saved-0.2.0)
   ```

3. Run `pixoo --profile <NAME> auth status` for the adopted profile first,
   before anything posts. An `auth login` under 0.1.x changed that profile's
   sign-in, perhaps to another account. If it did, sign in again. Posts queued
   under 0.2.0 name their account, so a run as another one refuses them (exit
   2); a post queued by 0.1.x names none and goes up as the account signed in.
4. Delete `saved-0.1` once nothing in it is needed. While it is there, step 2
   refuses to run.

To leave 0.2.0 for good, post or remove every queued post first, then, still
under 0.2.0, sign out each profile added since the upgrade with `pixoo
profiles remove <NAME>`. Keep the adopted one: removing it deletes the sign-in
0.1.x uses. Then follow steps 2 and 3, and delete `saved-0.2.0` (and
`saved-0.1`, if there is one) once 0.1.x works.

Without the saved files, run `pixoo profiles adopt <NAME>` and `pixoo profiles
add <NAME>` again, and sign in to each one added: the earlier sign-ins and
queued posts belong to profiles the config no longer has. `pixoo profiles
leftovers` lists those still kept. Do not queue or post again first: "A lost
config" in the README puts each back under its profile. With `XDG_CONFIG_HOME` set, the directory is
`$XDG_CONFIG_HOME/pixoo`.

## 0.1.0 (unreleased)

First release.

- `show`, `text`, `preview`: pictures, GIFs, APNG/WebP and video (ffmpeg)
  as pixel art, with styles, palettes, dithering and timing options.
- `check`: finds what a viewer would see as a mistake in a scene or card:
  a thing floating 1-4 px above the ground, text cut off, painted over or
  hard to read, the panel's clock touching a drawing. `show`, `text`,
  `ambient set`, `publish` and MCP's `pixoo_show` and `set_ambient` stop on
  an error (exit 6, reason `check_failed`) unless overridden
  (`--override-check`, `override_check`), checking the same render they
  send; `pixoo check` exits 1 on an error. `preview` and `pixoo_preview`
  report the findings, and `preview --as-published` shows a scene as the
  gallery gets it.
- Scenes (`pixoo-scene/v1`): layers, procedural effects, sprites, patterns,
  and panel-drawn live text; seven templates; `scene guide` and
  `scene schema`.
- 64 built-in designs (`pixoo show @<name>`) in ten collections: by the
  fire (the Hearth, a room with a sleeping cat, all year as `@hearth` and
  at Christmas as `@hearth-christmas`, and the Holiday Hearth,
  `@fireplace`), the seasons, holidays, coasts, mountains, countryside,
  forests, water, places and night. Each is a clock face; all but the
  Holiday Hearth also come as an art version without the clock
  (`@<name>-art`).
  `designs/` has their gallery and the Python that draws them; the design
  library site is built from it.
- The design library site has a radio: its synthwave piece, three
  chiptune tracks, and an 8-bit tune for every design, played from the
  design's page or one after another while the header shows each design.
  The tunes are notes in `site/tunes.json` (`site/TUNES.md`), played by a
  small Web Audio chip in the browser; a test checks that every design has
  one. A few secrets are hidden on the site.
- The design library has playlists (`designs/playlists.json`), and the
  site a Playlists section: each plays its designs in order with its
  soundtrack, each design held for its part of the music and the next
  dissolving in over the bridge into its tune. Closed with sound on, the
  radio plays the soundtrack on and the header follows its designs.
- `preview --at HH:MM` draws the panel's clock and date at a given time;
  a GIF preview is stored as only what changes from frame to frame.
- Frames made of 2×2 or 4×4 blocks are sent at 32 or 16 px.
- `export`: a 64×64 global-palette GIF89a to import in the Divoom app.
- `video`: an MP4 for Instagram Reels, TikTok and YouTube Shorts,
  1080×1920 (or 1080×1080) at 30 fps: the panel enlarged with square
  pixels on a backdrop drawn from the design, playing whole loops with its
  tune for about 15 seconds, ending where a phrase of the tune ends, and
  looping with only a 21 ms pause at the seam, faded so it does not
  click. Optional title and site address. Made to Instagram's and
  Threads' upload rules: AAC at 128 kbps, no edit lists, BT.709 colour
  tags, the index at the front. Needs ffmpeg. `video --playlist ID`
  films a playlist of the design library: its designs in order to its
  soundtrack, each on its own backdrop and dissolving into the next over
  the music's bridge, as the site's player shows them.
- `observe`: watches the panel through the camera and reports what it
  showed: the frames, a contact strip labelled with times, a picture of
  each distinct look, and a timeline of segments (`pixoo-observe/v1`).
  The timeline is cut where the picture changes and not where a design
  animates. `--match` names each picture after the nearest known design
  (scene JSON, `@template`, GIF or PNG), with a confidence, or `unknown`.
  `--snapshot` takes one frame, `--from` analyses frames already taken,
  `--list-cameras` lists the cameras. The panel's crop is found in the
  frames or set with `--crop` or config `observe.crop`; config
  `observe.camera` picks the camera. Needs ffmpeg. On macOS, when the app
  running it may not use the camera, the capture runs in Terminal, which
  may. Its folders are the user's alone (0700), and runs in the default
  folder are removed after 7 days.
- `tune list` and `tune render`: the site's tunes as WAV, rendered by a
  port of the site's sound chip that matches Chromium's playback
  (`site/dev/compare-chip.cjs` checks it), and the playlists'
  soundtracks: each playlist's design tunes in one key and tempo, joined
  by two-bar bridges. `tune arrange` makes them from
  `designs/arrangements.json`; `make soundtracks` also sets their gains.
- `api --cloud COMMAND`: send any Divoom cloud command as the signed-in
  account, such as the panel's settings (`Sys/GetConf`) or clock faces
  (`Channel/MyClockGetList`). One that may change something asks first
  unless `--force`; `--dry-run` shows the request. `docs/divoom-app.md` and
  `docs/divoom-app-commands.md` record what the Divoom app sends.
- `publish`: post to the Divoom app's gallery as your account, in the
  app's own 64×64 format, after `auth login`. Asks first; `--dry-run`
  shows what would be sent. `unpublish` removes a post. `auth login
  --account` takes what the app's account field does (an e-mail address,
  phone number or account name). `auth status`
  reports `divoom_account`, and `auth logout` signs out of Divoom.
- `publish-design NAME`: a built-in design to the gallery in one command,
  from the catalogue: its art version publicly with its title, description,
  tags and gallery category (the catalogue's new `category`, which
  `designs/tools/export.py` carries from each design's meta.json), then its
  clock face's picture stored with `Cloud/UploadLocal`, as the app's face
  editor does, and shared on face 284 with its colours. No private
  "Clock Face" post. `--part art|face` sends one; `--dry-run` needs no
  sign-in. JSON: `pixoo-publish-design/v1`. `state/published-designs.json`
  records each step, so a rerun finishes only what is left; an art upload
  whose answer was lost is looked for among the account's uploads before
  it is sent again, and `--again` sends a part regardless.
- Publishing paced for the gallery's limit on how often an account posts:
  a refusal is `error.reason` `rate_limited`, and later posts are held
  20 minutes, doubling up to 2 hours. `publish --wait` waits it out;
  `publish --queue` and `publish-queue run` post many one at a time, a gap
  apart. `--share-face` shares a clock face once its picture is posted;
  when the gallery fails to answer for the new post's FileId, the run
  asks three more times, over about 7 minutes, before it stops. When the
  answer to an upload is lost (a gateway timeout), the run looks for the
  post in the gallery instead of stopping: found, it goes on to the
  share; missing after 8 minutes, it posts it again. A refusal with code
  16 (the gallery already has these pixels) now has `error.reason`
  `already_posted`; in the queue the post is looked for the same way and
  never sent again. `publish-queue retry --gallery-id` records a post
  found in the app.
- `community accounts list`, `community posts list|get` and `community
  comments list|unanswered|reply`: the community reads and replies in
  cli-common's `social/v1` profile shapes (`account-list/v1`,
  `post-list/v1`, `post/v1`, `comment-list/v1`, `comment-unanswered/v1`,
  `comment-reply/v1`), which the other social platforms' CLIs emit too.
  Ids are strings, a count Divoom does not send is `null`, and each comment
  says whether a reply of the account's answers it. `info` declares
  `social/v1`. The older `community` commands and documents are unchanged.
  cli-common v0.46.0.
- `community like GALLERY_ID COMMENT_ID [--undo]` likes a comment, or a reply
  in a thread, without replying to it, and confirms it from the thread
  afterwards. `community comments` marks the comments and replies you liked
  (`you_liked` in `--json`).
- `community following` (who the account follows, and whether each follows
  back), `community follow USER_ID [--undo]` (confirmed from the person's
  profile afterwards), `community messages` (the direct-message threads,
  newest first, named from each person's profile), and `community bio` and
  `bio set TEXT` (refuses digits, which Divoom shows as `***`, and reads the
  bio back to report what Divoom shows). `follow` and `bio set` ask first
  and take `--dry-run`. `community posts` takes `--sort
  views|likes|comments|newest` and `--public`, and adds `totals`; its
  existing fields are unchanged.
- `playlist list|show|create|add|remove|rename|describe|cover|hide|unhide|
  delete|play|time|sync`: the account's playlists. `play` sets the panel's
  time per item first (30 s unless `--seconds N` or `--once`) and says the
  panel shuffles; `time` reads or sets it. `sync FILE` makes the account's
  playlists match a `pixoo-playlists/v1` file (items are gallery ids or
  titles of the account's posts), printing the plan unless `--force`, and
  deletes unnamed playlists only with `--prune`.
- `custom pages|show|set|add|clear|time|play|sync`: custom pages, counted
  from 1 as the app names them. `set --pingpong` plays the items forward
  and back; `sync FILE` applies the same file's `custom_pages`. A change to
  a page moves the panel to it; the command puts back what it showed. Every
  write of `playlist` and `custom` asks first unless `--force` and takes
  `--dry-run`.
- `status`, `clock` and MCP's `pixoo_settings` no longer report the clock
  channel's face as the face showing on another channel: off the clock
  channel `clock_id` is the face just chosen, or `null`, and `status` adds
  `clock_channel_face`. `clock` adds `channel`.
- `clock <id>` and `custom play` send the face through Divoom's cloud
  (`Channel/SetClockSelectId` with the panel's `DeviceId`) when the panel
  cannot be reached on the LAN, as the Divoom app does; a panel that
  answered with an error is not retried. Their output and JSON say the
  route (`route`: `lan` or `cloud`, and `lan_error`); `custom play
  --dry-run` gives the route it would take; `clock` takes `--device-id`.
  A connection that fails or times out is `error.reason`
  `panel_unreachable`.
- `community rewards [--shop]`: the account's level and its cat, points,
  experience to the next level and today's missions, as the app's level
  screen shows them; `--shop` adds the points shop, cheapest first.
  `community contest`: the running contest's key, the title an entry takes
  (`<key>+<name>`), its entries and artists so far, and Divoom's latest
  announcements with their pages. `api --cloud` sends `EveryDayMission`
  without asking, since reading it changes nothing.
- Sprites can move across the loop (`to`) and cycle drawings (`poses`);
  the fireplace has an evergreen runner with berries and pinecones along
  the mantel, string lights and
  baubles across the top, and a quiet panel-drawn date.
- Scenes take `music_layers`, drawn only while music plays: a music feed
  in mode `ambient` adds them to the ambient scene, and `--music` previews
  them. The fireplace has notes bobbing beside the date.
- A state file that cannot be read (written by another release, or
  damaged) is kept as `state.json.bad`, with a note, instead of being
  silently replaced. Going back to an earlier build after setting an
  ambient scene with `music_layers` resets that build's ambient scene.
- `notify`, `overlay`, and the panel settings commands, including
  `time-format 12|24` (and `hours` in the `pixoo_settings` tool), which
  sends the panel-drawn clock and date again, since current firmware
  drops them when the hour format changes. The daemon takes `POST /redraw` for that.
- The panel's own tools: `timer`, `stopwatch`, `scoreboard`, `noise`,
  and `visualizer [STYLE]`; each reads its state with no action (reading
  the timer or scoreboard brings it up on the panel, and the stopwatch
  may, so those reads hold the daemon too). `status` reports the noise meter and the
  visualizer style, with `screen_on`, and changes nothing on screen. `screen` with no argument
  reads the display's state. In MCP, `pixoo_settings` runs them through
  its `tool` argument.
- Showing a clock face, a channel, the visualizer or a tool tells a running
  daemon to stop drawing (`POST /hold`), so a minute's redraw or a feed no
  longer covers it; `ambient resume` (MCP `resume_ambient`) or anything
  shown hands the panel back. A command the panel refuses after the hold
  ends it (`POST /resume`).
- `screen --json` reports `screen` as the panel reads it back: `on`, `off`,
  or `unknown` when the panel does not say; it no longer echoes the
  argument.
- A picture, card or scene shown while the daemon keeps a live ambient
  scene no longer disappears at the next minute: `show` holds the daemon
  while sending, then hands it what is on the panel (`POST /show` with
  `"drawn": true`), and a notification puts it back when it ends. A
  picture from stdin or a `data:` URI, which the daemon cannot read again,
  keeps the hold instead.
- A command the panel does not take on the local network (code 1, "Only
  accept JSON parameters") is reported as unknown or cloud-only.
- The command line and the daemon update `state.json` under a lock;
  writing it at the same moment lost one side's change.
- The daemon: ambient scene, notifications that interrupt uploads, command,
  URL and music feeds, a localhost webhook; launchd and systemd install.
- `mcp`: six tools for Claude and other MCP clients; `mcp --http` serves
  them to claude.ai and the phone apps through the family's connector.
  `auth logout --forget` deletes its token and says what a running
  server still accepts.
- `auth status` reports `giphy_key` as `env`, `keychain`, `none`, or
  `unavailable` (with `giphy_key_error`) when the keychain cannot be read.
- Discovery through Divoom's LAN lookup; a curl fallback for macOS Local
  Network privacy.
