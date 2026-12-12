# pixoo

A command line and MCP server for the [**Divoom Pixoo 64**](https://divoom.com/products/pixoo-64) LED panel. It
turns pictures, GIFs and videos into pixel art, designs scenes (a cozy
fireplace with a live clock, snowfall, a status board), previews them before
anything reaches the panel, and runs a small background service that shows
notifications, live data feeds and what your music player is playing.

Everything a person can do from the terminal, an AI assistant can do through
the MCP server, and the output of every command is available as JSON.

Its built-in clock faces and scenes are on the
[Pixoo Design Library](https://piekstra.github.io/divoom-64-cli/), each
with an 8-bit tune of its own.

Unofficial; not affiliated with or endorsed by Divoom.

## Install

```sh
git clone https://github.com/piekstra/divoom-64-cli && cd divoom-64-cli
make install            # cargo install --locked, into ~/.cargo/bin/pixoo
```

Or download a release binary (macOS arm64/x86_64, Linux x86_64) and later
keep it current with `pixoo self-update`.

Optional tools: `ffmpeg` for video and for watching the panel through the
camera (`brew install ffmpeg`), `yt-dlp` for video-site links.

## Quick start

```sh
pixoo discover --save              # find the panel on this network and remember it
pixoo status                       # reachable? settings, what is showing; changes nothing on screen

pixoo show photo.jpg               # a picture as pixel art
pixoo show party.gif               # a GIF, retimed to fit the panel
pixoo show clip.mp4 --start 12 --duration 3
pixoo show @fireplace              # a built-in scene
pixoo show @fireplace --set image=room.jpg --set fire=20,30,24,20
pixoo text "Dinner's ready" --color gold
pixoo notify "Build passed" --title CI --color green --duration 10
```

`pixoo preview <anything> -o out.png --grid` renders what the panel would
show into a PNG contact sheet (or `.gif`) with a coordinate grid, without
touching the panel. Use it to design. `--as-published` shows it as
`publish` uploads it, without the panel-drawn clock and date. `--at HH:MM`
(or `YYYY-MM-DDTHH:MM`) draws that clock and date as at that time instead
of now.

### The check

`pixoo check <scene>` looks for what a viewer would take for a mistake:

| Check | Severity | Finds |
| --- | --- | --- |
| `floating` | error | A sprite, picture or disc whose lowest pixels end 1-4 rows above a rect, pattern or level line under them, with nothing in between, in every frame |
| `text_off_panel` | error | Text, not scrolling, that runs past the panel's edge |
| `text_covered` | error, or warning when only some frames | A later layer painting over text |
| `low_contrast` | error | Text with no outline or shadow under 2:1 contrast (WCAG's ratio) with what is under it |
| `panel_text_off_panel`, `panel_text_overlap`, `panel_text_low_contrast` | error | The panel-drawn clock, date or weather off the panel, touching a drawing or each other, or under 2:1 contrast |
| `card_too_long` | error | `text` words too wide or too many for the panel |
| `nothing_drawn` | error | Every pixel the same colour |
| `text_overflows_box`, `sprite_off_panel`, `identical_frames` | warning | Text bigger than its `w`/`h`, a still sprite partly off the panel, a loop whose frames are all the same |
| `panel_text_left_out` | warning, with `--publish` | The gallery upload has no panel-drawn text |

`show`, `text`, `ambient set`, `publish` and `publish-design` render once
and check that render, so what is checked is what is sent. On an error they stop and list
what the check found: exit 6, like any send that needs the owner's word,
with `"reason": "check_failed"` in the `--json` error. `--override-check`
sends it anyway. `preview` prints the findings and puts the report in its
JSON as `check`. Pictures, GIFs and video are not checked.

`pixoo check` prints its report and exits 1 when the report has an error;
2 means the arguments or the scene could not be read. With `--json` the
report is the one document on stdout:

```json
{
  "schema": "pixoo-check/v1",
  "checked": "scene",
  "passed": false,
  "errors": 1,
  "warnings": 0,
  "findings": [
    {
      "check": "floating",
      "severity": "error",
      "message": "layer 1 (sprite at 52,46) floats 4 row(s) above layer 0 (rect at 0,54): move it down 4 to stand on it",
      "layer": 1
    }
  ]
}
```

`checked` is `scene`, `text` or `media` (not checked). `layer` counts
`layers` first, then `music_layers`; it is absent for a finding about the
whole scene or its panel-drawn text. Findings about `music_layers` end in
"(while music plays)".

## Pixel art from pictures

`show` and `preview` take a file, URL, `data:` URI or `-` (stdin), and these
options:

| Option | Effect |
| --- | --- |
| `--style photo\|pixel\|retro\|cartoon` | Preset: full colour; 24 punchy colours (default); 12 colours, ordered dither; 16 colours with outlines |
| `--fit cover\|contain\|stretch`, `--focus X,Y` | How the picture fills the square, and where to crop |
| `--colors N`, `--palette retro16\|handheld\|cozy\|frost\|mono\|neon` | Colour count, or a fixed palette |
| `--dither none\|ordered\|diffuse` | Dithering |
| `--saturation`, `--contrast`, `--lighten`, `--outline` | Adjustments |
| `--frames N`, `--speed X`, `--start S`, `--duration S`, `--fps F` | Animation and video timing |

Each 64×64 frame takes about 1.4 s to reach the panel, so animations default
to 20 frames or fewer. Frames built from 2×2 or 4×4 blocks are sent at
32 or 16 pixels and the panel scales them up, which is 2 to 30 times faster.
`--json` output reports `upload_secs`.

## Scenes

A scene is JSON: a background, layers drawn bottom first (image, text,
effect, rect, line, circle, pattern, sprite), and text the panel draws
itself. `pixoo scene guide` prints the full grammar; `pixoo scene schema`
prints the JSON Schema.

```json
{
  "schema": "pixoo-scene/v1",
  "background": {"gradient": ["#05070F", "#1A2A55"]},
  "frames": 16,
  "layers": [
    {"type": "effect", "effect": "snow", "count": 40},
    {"type": "image", "src": "tree.png", "x": 16, "y": 28, "w": 32, "h": 36, "style": "pixel"}
  ],
  "device_text": [
    {"kind": "clock", "x": 0, "y": 4, "w": 64, "font": 22, "align": "center", "color": "#FFE9C4"},
    {"kind": "weekday_long", "x": 0, "y": 18, "w": 64, "align": "center", "color": "#F7B44A"}
  ]
}
```

`device_text` items (clock, date, weekday, temperature, weather, fixed text)
are drawn by the panel and stay current with no computer running. The clock
follows the panel's hour format: `pixoo time-format 24` (or `12`). On
current firmware the panel drops the text it draws when that setting
changes, so `time-format` sends it again. Previews draw the clock in 24-hour time.

Templates: `fireplace`, `clock`, `snowfall`, `now-playing`,
`now-playing-gif`, `notification`, `status`. `pixoo scene templates` lists
their parameters; `pixoo scene template fireplace` prints one as JSON to
start your own from.

**Built-in designs:** animated scenes in thirty-one collections: by the fire,
the seasons, holidays, coasts, mountains, countryside, forests, water,
deserts and famous places, night, Winter Nights, the coffee bar,
film genres at night, arcade games, Brioche, the February
holidays by lantern light, cities after dark, music late at night,
Japanese woodblock prints, days worth marking, frontier and adventure
films, wild places, spring arriving, games of quests, music on
stages and streets, modern paintings, science-fiction films,
summer postcards, summer games, the first week of summer, and Alaska. See them in [designs/](designs/README.md) or on the [design library](https://piekstra.github.io/divoom-64-cli/). Each
puts the panel's clock and date where the fireplace does, so the same
clock-face settings fit every one of them. Each also has an art version,
`<name>-art`, with no clock and the space filled in:

```sh
pixoo show @tropical-beach          # the clock face
pixoo show @tropical-beach-art      # the picture alone
```

`designs/tools/` has the Python that draws them; its README says how to
change one or make your own.

**Playlists:** `designs/playlists.json` puts designs in an order that moves
gently from one to the next in brightness and colour: The Year Around,
America the Beautiful, Around the World, Cozy Nights, Under the Water,
Golden Hour and After Dark. Each has a soundtrack: its designs' tunes in
turn, in one key and tempo, joined by short composed bridges
(`pixoo tune list --kind soundtrack`; `site/TUNES.md` says how they are
arranged). On the [site](https://piekstra.github.io/divoom-64-cli/#playlists)
a playlist plays in order on a big panel with its soundtrack: each design
holds for about half a minute and dissolves into the next while the bridge
plays.

## Sharing to the Divoom app

**Profiles.** Each Divoom account is a named profile, and every command
that acts on one needs `--profile <NAME>`: there is no default, and a
command run without it stops (exit 2) and lists the profiles. That is
`auth login`, `status`, `logout` and `key`, `publish`, `publish-design`, `publish-queue run`, `unpublish`,
`face`, `playlist`, `custom`, `avatar`, `community`, `clock <id>` (which
may go through the cloud) and `api --cloud`. Everything that only draws,
renders or talks to the panel on this network (`show`, `preview`,
`brightness`, `clock` with no face, `ambient`, `feed`, `daemon`, `api`
without `--cloud`, `publish-queue list`, the MCP server's tools) needs none,
and nor does `auth set-credential`: the GIPHY key is one for the machine.

```sh
pixoo profiles add work                   # then: pixoo --profile work auth login --account …
pixoo profiles list
pixoo profiles rename work studio         # keeps its sign-in and its queued posts
pixoo profiles remove studio              # and signs it out here; asks first
pixoo profiles adopt work                 # names the sign-in kept before profiles, where it is
```

A post added with `publish --queue` belongs to the profile it was queued
under: only that profile's `publish-queue run` posts it, and `profiles
remove` refuses while one waits. Posts queued before profiles go up as the
profile that adopts the earlier sign-in; until one does, `publish-queue run`
refuses (exit 2) and posts nothing. `publish-queue list` shows them with the
profile `(none)`. A run says what it leaves for other profiles
(`waiting_other_profiles` in `--json`). A post whose profile is no longer in
the config is shown by its storage name, marked `(removed)`; in `--json` the
name stays plain, with `profile_removed` true, and a run counts it in
`waiting_removed_profiles`.

A queued post is also for the Divoom account its profile was signed in to.
`auth login` refuses to change a profile to another account while its posts
wait, and a run signed in to another account refuses them: give each account
its own profile.

`profiles remove` refuses (exit 2) while a command is running as that
profile, such as a `publish-queue run`. `profiles rename` moves nothing and
can run at any time.

A profile's session is kept in the vault (`~/.config/pixoo/vault/`, its key
in the keychain). The sign-in from before profiles stays in its keychain
item, so `profiles adopt` asks the keychain for nothing new.

A profile's sign-in and queued posts are kept under its storage name, which
it gets when it is added and keeps through renames. A profile removed and
added again under the same name is a new one: it has no sign-in, and posts
nothing queued by the earlier one. A profile made before storage names is
kept under the name it had then, and goes on working as it is.

`pixoo profiles leftovers` lists what is kept under a storage name no profile
has. `--remove <STORAGE_NAME>` deletes it for good: the sign-in, and posts
still waiting in the queue, which `files` counts and a note names by id. It
asks first unless `--force`. Profiles of another `--config` are listed too, so
look before removing one. Under another `--config`, `--remove` refuses (exit
2) a storage name that a profile of the default config has.

#### A lost config

The config says which storage name is whose. With one that was lost, made
anew or put back from before the profile was added, the profile's sign-in and
queued posts are kept, but no profile has them, and no run posts them.
`publish --queue` refuses (exit 2, reason `already_queued`) a drawing that
waits there for the same Divoom account, unless `--again`. When the waiting
post is for another account, or it can't tell, it warns on stderr and queues
the drawing; `waiting_for_no_profile` in `--json` has those jobs' ids. To put
them back:

1. `pixoo profiles add work`, if `work` is not there. For the profile that
   had adopted the sign-in from before profiles, run `pixoo profiles adopt
   work` instead: that sign-in is kept apart from the others. If step 2 then
   lists nothing for it, nothing of it waits and it is done.
2. `pixoo profiles leftovers` lists the earlier storage name, say
   `work.0123456789abcdef`.
3. In the config file (`~/.config/pixoo/config.json`), change the profile's
   `storage_name` under `profiles` to it. Change only that and keep the
   profile's other keys:
   `"work": {"storage_name": "work.0123456789abcdef", …}`.
4. `pixoo --profile work auth status` shows the account again, and `pixoo
   publish-queue list` the posts as `work`'s.

Posts queued since the loss stay under the name step 3 replaced. Run them
first (`pixoo --profile work publish-queue run`), or queue nothing before.

What went out already is recorded by Divoom account, not by profile, so it is
not lost with the config.

The vault is one for every config on the computer. A profile in another
config (`--config other.json`) has the same sign-in as one in the default
config when both have the same storage name, as in a copy of the config, or
when both adopted the sign-in from before profiles. Then, with `--config`
naming that other config, `profiles remove` and `auth logout` refuse (exit 2)
to remove the sign-in, and `auth login` refuses to replace it with another
account's. Run them without `--config`.

**Publish to the gallery** the way the Divoom app does, as your account:

```sh
pixoo --profile work auth login --account you@example.com        # what you sign in to the app with; asks for the password; keeps only the session
pixoo --profile work publish @fireplace --title Hearth --description "Cozy #christmas fire" --category holiday --dry-run
pixoo --profile work publish @fireplace --title Hearth --description "Cozy #christmas fire" --category holiday
```

`publish` renders the source like `show`, encodes it in the app's own
64×64 format (at most 92 frames, and 255 colours across the animation)
and asks before posting (`--force` skips the question). `#words` in the description become
tags. `--private` shows it only to you; `--locked` stops others editing,
saving or sharing it. The gallery refuses a drawing whose pixels it already
has, so a post cannot be repeated; `--dry-run` shows what would be sent
without signing in. The panel-drawn clock and date are left out, as below.
If an upload is cut off, its outcome is unknown and `publish` says so:
look in your gallery in the app before trying again.

The gallery refuses an account that posts too often, without saying the
limit or when it lifts (`docs/divoom-cloud.md`, "Publishing limits", has
what has been seen). After a refusal `publish` holds further posts for
20 minutes, doubling up to 2 hours; `--wait` waits that out and tries
again. For many posts, queue them and let the queue pace them:

```sh
pixoo --profile work publish lake.json --title "Alpine Lake" --queue --force
pixoo --profile work publish lake-face.json --title "Alpine Lake Clock Face" --private --queue --force \
  --share-face 284 --share-name "Alpine Lake Clock" --share-description "A lake" \
  --share-set 'ClockImg={file_id}' --share-set HourColor=#ffe9c4
pixoo publish-queue list
pixoo --profile work publish-queue run --gap 5m --force   # one at a time, waiting out each refusal
```

**A built-in design** goes up as the library's designs do with one command,
everything taken from the catalogue (`designs/catalogue.json`): the art
version publicly under its title, description, tags and gallery category,
then the clock face's picture stored on Divoom's file host (no gallery post)
and shared on DIY Digital Clock (284) with the design's clock and date
colours, as the app's face editor does it:

```sh
pixoo --profile work publish-design rice-terraces --dry-run        # renders, checks and encodes both; needs no sign-in
pixoo --profile work publish-design rice-terraces                  # asks first; --force does not
pixoo --profile work publish-design rice-terraces --part face      # the face alone, after an art post whose face failed
```

Both are checked before either is sent: the art as the gallery gets it, the
face as the panel shows it with its clock; there is no `--override-check`.
A design merged after this binary was built is not in its catalogue
(exit 4) until `make install`.

Running it again finishes only what is left. `state/published-designs.json`
records each step as it goes, per Divoom account: the art posted, the
face's picture stored, the share made. A dry run needs no sign-in. It goes
by the profile's own account when its stored session can be read without a
keychain dialog, and otherwise, with only one profile configured, by the
record's account when it holds only one. When neither says which account it
is, the dry run says the record was not checked. An art post already made, or a face already shared, is not
sent again, and a stored picture is shared without uploading it again.
When an art upload's answer is lost, the next run looks for the post among
the account's newest uploads, by title, description and time, and sends it
again only once it has stayed missing 8 minutes. When the gallery says it
already has those pixels, the same run looks for the post, among up to 1000
uploads of any age, so also one made in the app; of two alike it takes the
newest, and it skips private ones. Found, it counts as the art's post and the
face is shared. Not found, the run exits 5 with the reason `already_posted`;
`--part face` shares the face all the same. A look that could not be made (no
network, a rate limit, a lapsed sign-in) fails as that, and the next run looks
again. A share whose answer was lost is not sent
again: no command reads a share back, so look for Divoom's notification in
the app. `--again` sends a part whatever the record says.

`--json` prints `pixoo-publish-design/v1`. `account` is the account the
record was read for (null in a dry run that cannot tell), and
`record_checked` is false when the record holds posts but a dry run could
not tell which account's to look at. `art` is the art post's
`pixoo-publish/v1` record (`gallery_id`, `file_id`), with `already` true
when it went out before (and `found` when it was found among the
uploads). `face` holds the stored picture's `file_id`, `already`, and the
share: `face`, `name`, `description`, `changes` and `shared`. In a dry run
before the picture is stored, `changes` holds `ClockImg={file_id}` for the
FileId to come. `record` is the design's entry in the record.

`pixoo --profile <NAME> unpublish ID`
removes a drawing (`publish` reports its id), and `auth logout` forgets
the session here. Divoom has no published API for this:
`docs/divoom-cloud.md` records what the app sends.

**Clock faces.** A face is drawn by the panel, so its clock stays current
with no computer running. `pixoo --profile <NAME> face` works with the faces on your
account, as the Divoom app's face screens do:

```sh
pixoo --profile work face categories                     # the face store's categories
pixoo --profile work face list <id>                      # the faces in one
pixoo --profile work face mine                           # My Faces
pixoo --profile work face settings 284                   # a face's settings on your panel, item by item
pixoo --profile work face set 284 ClockImg=<FileId> HourColor=#ffe9c4 HourYpos=6
pixoo --profile work face add 284                        # into My Faces, so the app can switch to it
pixoo --profile work face share 284 --name "Holiday Hearth Clock" --description "A cozy fireplace with the time and date"
pixoo --profile work face share 284 --name "Lakeside Clock" --description "A calm lake at dusk with the time and date" ClockImg=<FileId> HourColor=#e8f2ff
pixoo --profile work clock 284                           # show it
```

DIY Digital Clock (284) takes a background picture (`ClockImg`, a gallery
upload's FileId) and places, colours and fonts each part of the time and
date. With the background a scene's gallery upload, and the clock and date
at the scene's `device_text` boxes, the face looks as the scene does.
Every seasonal template and the fireplace put them in the same place.
`docs/divoom-app.md` records the recipe. `share` sends your settings to
Divoom's face store; Divoom reviews them and tells you the result in the
app. Changes given to `share` (`ITEM=VALUE`, as `set` takes them) go into
the shared copy only, so one face shares many designs while the panel
keeps its own; `publish` reports each upload's FileId for `ClockImg`.

`set`, `add`, `remove` and `share` ask first (`--force` skips the
question). `set` and `share` take `--dry-run`, which lists each change
with its value before and after.

The panel is the one Divoom lists at the configured address, or the
account's only panel; `--device-id` names another.

`pixoo --profile <NAME> clock <id>` and `pixoo --profile <NAME> custom play` send over the local network.
When the panel cannot be reached there (the connection fails or times
out), they send the face through Divoom's cloud as the signed-in account,
as the Divoom app does, and say which way it went (`route` in `--json`:
`lan` or `cloud`).

**Playlists.** `pixoo --profile <NAME> playlist` makes and changes the playlists on your
account, and plays one on the panel:

```sh
pixoo --profile work playlist list                       # id, count, hidden or shown, name
pixoo --profile work playlist show <play-id>             # its posts, by gallery id
pixoo --profile work playlist create "Winter Nights" --hidden --description "Snow and firelight"
pixoo --profile work playlist add <play-id> <gallery-id>...    # yours or anyone's, in the order given
pixoo --profile work playlist remove|cover|rename|describe|hide|unhide|delete <play-id> ...
pixoo --profile work playlist play <play-id>             # shuffled, 30 s each; --seconds N or --once
pixoo --profile work playlist time                       # the panel's time per item; --seconds N or --once sets it
pixoo --profile work playlist sync plan.json             # the plan to make your playlists match the file
pixoo --profile work playlist sync plan.json --force     # make it so; --prune also deletes the ones it does not name
```

The panel plays a playlist shuffled, and keeps playing until a face or
channel is chosen. Each post shows for the panel's time per item, which
`play` sets first (30 s unless `--seconds` or `--once`) and which stays
until changed. Divoom lists a playlist's posts by gallery id, whatever
order they were added in.

**Custom pages.** A custom page is a face that plays a list of posts in
order. `pixoo --profile <NAME> custom` counts pages from 1, as the app names them (Custom 1
is page 1):

```sh
pixoo --profile work custom pages                        # page, face id, name
pixoo --profile work custom show 1                       # its posts in play order, and its time per post
pixoo --profile work custom set 1 <gallery-id>...        # empty it, then fill it in this order
pixoo --profile work custom set 1 <gallery-id>... --pingpong   # forward then back: a b c d c b
pixoo --profile work custom add|clear 1 ...
pixoo --profile work custom time 1 --seconds 30 --sound off    # or --once
pixoo --profile work custom play 1                       # show it on the panel
pixoo --profile work custom sync plan.json [--force]     # the file's "custom_pages"
```

Changing a page through Divoom's cloud makes the panel show that page;
`custom` holds a running daemon off the panel meanwhile, watches the panel
afterwards and puts back what it showed, and hands the daemon back what it
had.

Both `sync` commands read one `pixoo-playlists/v1` file and print their
plan without `--force`. An item is a gallery id or the title of one of
your posts. A page's `name` is a label: pages are not renamed. Its
optional `show_time` sets the time overlay, which otherwise stays as it
is. `about` holds a note for people, at the top or in an entry:

```json
{
  "schema": "pixoo-playlists/v1",
  "playlists": [
    {"name": "Winter Nights", "description": "Snow and firelight", "hidden": false,
     "items": [900001, "Lake at Dusk"]}
  ],
  "custom_pages": [
    {"page": 1, "name": "Evening", "seconds": 30, "sound": false, "pingpong": true,
     "about": "a note for people; ignored", "items": [900001, 900002, 900003]}
  ]
}
```

Every write asks first (`--force` skips the question) and takes
`--dry-run`. `--seconds 0` is `--once`.

**Profile picture.** `pixoo --profile <NAME> avatar set SRC` posts a picture, GIF or scene
to the gallery privately, then makes it your profile picture; `--dry-run`
renders and encodes it without signing in. It reports the old picture's
FileId: `pixoo --profile <NAME> avatar use <FileId>` puts it back, and `--gallery-id N`
uses a gallery post's drawing instead, which also finishes a `set` that
stopped after posting. `pixoo --profile <NAME> avatar show` prints the current one.

**Community.** `pixoo --profile <NAME> community` reads what people do with your posts and
answers them:

```sh
pixoo --profile work community posts                     # your posts' likes, comments and views; your followers; totals
pixoo --profile work community posts --sort views --public   # most viewed first, private posts left out
pixoo --profile work community inbox                     # lately: comments, likes, new followers, and unread counts
pixoo --profile work community followers                 # who follows you
pixoo --profile work community following                 # who you follow, and whether each follows you back
pixoo --profile work community follow <user-id>          # follow someone; --undo unfollows
pixoo --profile work community messages                  # direct-message threads, newest first
pixoo --profile work community bio                       # your profile's bio
pixoo --profile work community bio set "Pixel art clocks with tunes"
pixoo --profile work community rewards                   # your level, points, experience to the next level, today's missions
pixoo --profile work community rewards --shop            # and the points shop, cheapest first
pixoo --profile work community contest                   # the running contest's key, entries so far, Divoom's announcements
pixoo --profile work community comments <gallery-id>     # a post's comments and the replies under each
pixoo --profile work community unanswered                # comments by others with no reply of yours after them
pixoo --profile work community reply <gallery-id> <comment-id> "Thanks!" --like
pixoo --profile work community like <gallery-id> <comment-id>   # like a comment without replying; --undo takes it back
```

`posts` lists every post newest first; `--sort views|likes|comments`
puts the most first, and `--public` leaves out private posts (clock-face
shares and profile pictures, which show no views). Its last line, and
`totals` in the JSON, add up the posts listed.

`unanswered` checks every post with comments and lists each comment
waiting, with the post and comment ids `reply` takes. `truncated` says a
list was cut at its limit (1000 posts, followers or accounts followed, 100
comments a post, the latest 30 of each inbox list). A post whose comments
cannot be read is named in `failed_posts`, and the command prints the rest
and exits 5; `inbox` likewise keeps the lists it read and names the others
in `failed`.

`follow` reads the person's profile, sends the follow (or the unfollow,
with `--undo`) only when it would change something, then reads the
profile again: `confirmed` says whether Divoom now shows it, and is
`null`, with `confirm_error` saying why, when that read fails or the
profile does not say whether you follow them. When Divoom accepts it but
the profile still shows the old state, the command exits 5 after its
document. `messages`
lists each thread with whom it is with (the name from their profile),
when, and the last message, which may be either side's: Divoom does not
say, and has no unread count for messages. The CLI cannot send messages.
`bio set` refuses text with digits, because Divoom shows each run of
digits as `***` ("Pixoo 64" became "Pixoo ***"): spell numbers out, or
pass `--allow-digits`. After sending, it reads the bio back and says what
Divoom shows: `status` is `shown`, `in_review` (Divoom holds it for
review and shows the old one meanwhile), `unchanged`, `different` or
`unknown`. `follow` and `bio set` ask first (`--force` skips the
question) and take `--dry-run`.

A reply to a reply in a thread goes under the thread's first comment,
addressed to its author, as the app does it. `reply` asks first (`--force`
skips the question) and takes `--dry-run`; `--like` likes the comment too.
A reply already there with the same text is not sent again, and a thread
Divoom sent only part of is refused, since the check cannot see a reply in
the missing part. When the answer to a reply is lost on the way back, the
error says it may be posted rather than inviting a retry. If `--like`
fails, the reply is still posted, and its id is printed before the
non-zero exit. `like` likes a comment, or a reply in a thread, without
replying; `--undo` takes the like back. It asks first and takes `--force`
and `--dry-run` as `reply` does, sends nothing when the comment is already
so, and reads the thread again after: `confirmed` says whether Divoom shows
the change, and is `null`, with `confirm_error` saying why, when that read
fails or the comment is gone. If Divoom still shows the old state, it exits
5 after its document. Reading `inbox` marks its entries read, as opening the
app's messages does.

The same reads and replies also come in the family's `social/v1` shapes
(cli-common's DESIGN.md §1.8), the ones the Instagram, Facebook, Threads,
TikTok and YouTube CLIs emit, so one reader takes every platform:

```sh
pixoo --profile work community accounts list             # account-list/v1: you, with followers, following and posts
pixoo --profile work community posts list --limit 20     # post-list/v1, newest first; --since/--until by day
pixoo --profile work community posts get <gallery-id>    # post/v1
pixoo --profile work community comments list <gallery-id>   # comment-list/v1: each comment says whether you answered it
pixoo --profile work community comments unanswered       # comment-unanswered/v1
pixoo --profile work community comments reply <gallery-id> <comment-id> "Thanks!" --like   # comment-reply/v1
```

Ids are strings there, and a count Divoom does not send is `null` (`-` in
the text output), never 0: Divoom reports views, likes, comments and
shares, and no saves. A
comment by someone else is `answered` when a reply of yours comes after it
in its thread, with `our_reply` naming the first; in a thread Divoom sent
only part of, `answered` is left out. `comments reply` takes the same
checks as `reply`, also as `reply <comment-id> "Thanks!" --post
<gallery-id>`, and `--dry-run` reads the thread so it says what would
happen. `info` lists `social/v1` under `profiles`. The older commands and
their documents stay as they are.

**Or export a GIF:** `pixoo export SRC -o hearth.gif` writes a 64×64 GIF89a
with one palette, the shape the Divoom app imports. AirDrop it (or
otherwise copy it) to your phone's photos, import it in the app, and share
it from there. The panel-drawn clock and date are left out, since in a
shared GIF they would stand still; `--with-panel-text` burns them in as
they read now. The file is written whole or not at all, and never over its
own source. `--json` reports `path`, `frames`, `delay_ms` and `colors` under
the same names as `preview`, plus `bytes`.

**Or make a video:** `pixoo video @hearth-art -o hearth.mp4` writes an MP4
for Instagram Reels, TikTok and YouTube Shorts: 1080×1920 at 30 frames a
second, H.264 and AAC, with the panel enlarged ten times, its pixels kept
square, in the area every platform's buttons and captions leave clear.
The file is made as Instagram and Threads ask: BT.709 colour, AAC at
128 kbps, no edit lists, and its index at the front.
The backdrop is a dark shade of the design's own sky and ground, lit by
its glow, or `--backdrop COLOR[,COLOR]`. A built-in design plays its own
tune (an art version its face's), rendered by a port of the site's sound
chip that sounds as the site does in Chrome; `--tune ID` picks another
(`pixoo tune list`) and `--tune none` leaves the sound track silent.

The video is whole loops of the design, about 15 seconds (`--length`;
never under 0.8 or over 4/3 of it), ending where a phrase of the tune
ends. When a phrase ends within 8% of a loop's end, the design plays that
much faster or slower so the two end together, and the tune's last notes
ring on over the start, so played on a loop, as the platforms play it,
the only break is a 21 ms pause at the seam: an MP4 without edit lists
plays the AAC encoder's priming silence first. The tune fades out and in
around it over 5 ms, so it does not click. The tune is mixed as the site's volume slider mixes it
(`--volume`, the site's 0.35 by default), then raised to -16 dBFS RMS with
peaks under -1 dBFS (`--gain auto`; `--gain 0` keeps the site's level).
`--title` puts the design's title over the panel (or `--title=TEXT`),
`--site` the library's address under it (or `--site=TEXT`); both are off
by default.
`--aspect 1:1` makes a 1080×1080 square. It needs `ffmpeg` with libx264
(or VideoToolbox on a Mac); `PIXOO_FFMPEG` names one elsewhere, for
reading video sources too. `--json`
reports the length, loops, speed, the phrase it ends on and the
loudness. `pixoo tune render ID -o tune.wav` writes a tune alone, a
playlist's soundtrack (`soundtrack-cozy-nights`) included.

**A playlist's video:** `pixoo video --playlist cozy-nights -o cozy.mp4`
films one of the design library's playlists as the site's player shows
it: its designs in order to its soundtrack, each on its own backdrop for
its part of the music, then dissolving into the next over the bridge the
music plays into the next design's tune. The soundtrack plays once
through, then one bar more, where the last bridge lands in the first
design's tune, and fades: 2:43 for Under the Water, 10:13 for The Year
Around. The playlist ids are the site's (`#playlists/cozy-nights`), and
`pixoo tune list --kind soundtrack` lists their soundtracks. `--title`
puts the playlist's title over the panel; `--aspect`, `--site`,
`--backdrop` (then one for every design), `--volume` and `--gain` work as
for one design. A playlist's length and music are its soundtrack's, so
SRC, `--length`, `--tune`, `--tune-file`, `--with-panel-text` and the
picture options (`--style`, `--fit` and the rest) are refused with it.
`--json` adds `playlist`, with each design's `start`, `bridge` and `end`
in seconds.

## Live: the daemon

`pixoo daemon install` runs a background service (launchd on macOS, a
systemd user unit on Linux) that:

- keeps an **ambient** scene on the panel: `pixoo ambient set @fireplace`;
- shows **notifications** over it and puts it back when they end;
- runs **feeds**: a command or URL polled on an interval, or the music player;
- listens on `127.0.0.1:7464` for other programs.

```sh
pixoo feed add builds --command 'gh run list -L1 --json conclusion -q ".[0].conclusion"' --interval 60
pixoo feed add queue --url https://status.example.com/api.json --select data.pending --template status
pixoo feed add music --music --mode auto      # album art, or a matching GIF with a GIPHY key
pixoo feed add tunes --music --mode ambient   # keep the ambient scene; notes dance while music plays
pixoo feed test builds                        # run it once and show the result (--preview FILE renders it instead)
```

A feed's output decides what is shown: plain text becomes a status card;
JSON can carry `notify`, a whole `scene`, `layers`, or values for the
feed's template. Any program can also post to the daemon:

```sh
curl -s localhost:7464/notify -H 'Content-Type: application/json' \
  -d '{"text": "Deploy finished", "title": "prod", "color": "green"}'
```

Endpoints: `POST /notify`, `/show` (`{"what": …, "drawn": true}` records
something already on the panel without sending it again), `/ambient`,
`/clear`, `/redraw` (send the panel-drawn text again), `/hold` and `/resume`
(below); `GET /status`.

`GET /status` says what is on the panel in `showing`:

| `showing` | On the panel |
| --- | --- |
| `ambient` | The ambient scene |
| `feed:<name>` | A feed's latest picture |
| `webhook` | Something posted to `/show` |
| `shown` | What `pixoo show`, `text` or `pixoo_show` sent |
| `notification` | A notification card |
| `panel:<screen>` | Held off under `/hold`: one of the panel's own screens (`panel:clock`, `panel:timer`), or `panel:picture`, a picture from stdin or a `data:` URI that the daemon cannot draw again |
| `nothing` | Nothing yet |

The panel's own screens (a clock face, the visualizer, the timer,
stopwatch, scoreboard and noise meter) are drawn by the panel, and a picture
sent over them replaces them. `pixoo clock`, `channel`, `visualizer`,
`noise on`, and any `timer`, `stopwatch` or `scoreboard` command, a read
included (reading the timer or scoreboard brings it up, and the stopwatch
may), therefore post `/hold` (`{"screen": "timer"}`) first and wait until the
daemon has stopped drawing; their JSON says `daemon_held`. If the panel then
refuses the command, they post `/resume` with the same screen, which ends
that hold and draws what the daemon was showing. A notification still
interrupts, and puts back the ambient scene when it ends. `pixoo ambient resume` (`/clear`), or anything
shown, hands the panel back to the daemon. A hold is saved with the
daemon's state, so a restarted daemon (a new build, a login) leaves the
panel on that screen instead of drawing over it. With no daemon running
(nothing listening on its port), `pixoo clock`, `channel` and the tools save
their screen the same way, for the daemon that starts next; a picture, scene or notification sent then ends
the saved hold. `pixoo daemon status` shows `hold_error` when a hold could
not be saved. A daemon older than the command
line refuses `/hold`, and the warning says to restart it on the new build
(`pixoo daemon install`).

`pixoo show`, `text` and MCP's `pixoo_show` work the same way for anything
without a live clock: they hold the daemon while sending, then hand it what
is on the panel, with local paths made absolute. It stays up through the
minute redraw, comes back after a notification, and gives way to a feed
update or the next thing shown. A picture read from stdin or a `data:` URI,
which the daemon cannot read again, keeps the hold instead: it stays up
until the next show, `ambient resume` or a notification.

Set `PIXOO_WEBHOOK_TOKEN` in the daemon's and the callers' environment to
require a bearer token.

**Music** (macOS) reads Spotify or Apple Music through AppleScript; macOS
asks once for permission to control the player. GIFs for songs come from
GIPHY with a key: `pixoo auth set-credential` (stored in the keychain) or
`GIPHY_API_KEY`.

## Watching the panel

`pixoo observe` watches the panel through the computer's camera and says
what it showed over time, so you, or an agent, can check what the panel
does without anyone looking at it:

```sh
pixoo observe                          # 30 s at 2 frames a second
pixoo observe --seconds 60 --match @hearth playlist/*.gif
pixoo observe --snapshot               # one frame: what is on the panel now
pixoo observe --from ~/.cache/pixoo/observe/20261210-153000 --threshold 20
pixoo observe --list-cameras
```

It writes a new folder under `~/.cache/pixoo/observe/` (or `--out DIR`,
also `-o`), holding:

- `frames/`: the camera's frames, as JPEG;
- `strip.png`: a contact strip, with the timeline as a coloured bar and
  then every frame (up to 120, evenly spread) labelled with its time and
  picture;
- `picture-A.png`, `picture-B.png`…: the panel as it looked in each distinct
  picture, from its most typical frame;
- `crop.png`: a frame with the panel's crop outlined;
- `observe.json`: the same document as `--json`.

It prints the timeline, such as `A 2.0s · B 2.0s · C 2.5s · A 2.0s`, then
the strip's path and each picture's. `--json` is `pixoo-observe/v1`, in one
of two shapes told apart by `snapshot`:

- `"snapshot": false`, a watch: `timeline`, the `segments` (start, seconds,
  picture, and `partial` for the first and last, which the capture's start
  and end cut short), the `pictures` (frames, seconds, showings, path),
  `strip`, `crop`, `analysis` (median change, threshold), and `match` on
  each picture and segment with `--match`;
- `"snapshot": true`, one frame: `picture` (the panel's crop), `frame`,
  `crop`, and `match` with `--match`.

`--list-cameras --json` is `pixoo-observe-cameras/v1`: `cameras`, each an
`index` and a `name`.

The panel is found as the biggest region coloured unlike the room around
it (`crop.png` shows where): a lit LED is coloured even where a design is
dark, and a sunlit wall, brighter than the panel, is not. Edges without the
fine texture of LEDs and the gaps between them, such as the panel's light
on the shelf below it, are left out. Or it is given as `--crop x,y,w,h` in
the camera's 1280×720 pixels.
`pixoo config set observe.crop 285,150,600,550` keeps it, and `pixoo config
set observe.camera 1` picks another camera (`--camera`, by index or name).
Each frame's panel is shrunk to a 16×16 grid, and the timeline is cut where
consecutive frames differ by 4 times the median difference (kept within 12
and 30, out of 255 per colour channel; `--threshold` sets it). Pieces that
look alike are one picture: a design's own animation, a flash, or a frame
caught mid-change does not start a new one.

`--match` takes known designs (scene JSON, `@template`, GIF or PNG),
renders them as `pixoo preview` does, and names each picture after the
nearest, with a confidence from 0 to 1, or `unknown` (and the nearest) below
0.6. A GIF or scene gives every frame of its animation to compare with; a
PNG of an animated design matches only the moments it shows.

`--snapshot` takes one frame after the camera has settled and prints the
path of the panel's crop, `snapshot.png`; with `--match` it names the
design. `--from DIR` analyses frames already taken, an earlier run's folder
(with its rate and crop) or any folder of JPEG or PNG frames, without the
camera. On an earlier run's folder the new analysis replaces the old one
there (the frames stay, so it can be made again); `--out` puts it elsewhere.

It needs `ffmpeg`. On macOS the camera is read through AVFoundation, and
macOS asks once whether the app running `pixoo` may use the camera. An app
that cannot ask, such as a terminal host without a camera usage
description, is stopped by macOS (SIGABRT): `pixoo` then runs the capture
in a Terminal window instead, and says so. Terminal needs the camera
permission (System Settings > Privacy & Security > Camera); the first time,
macOS asks on the Mac, and `pixoo` says so once if no frame has come after
20 seconds. It waits up to the capture's length plus a minute, then stops
ffmpeg: with no frame by then it is an error, otherwise it analyses the
frames that came. On Linux it reads `/dev/videoN` through v4l2.

The frames show the room the camera looks at. The folders `observe` makes,
and the `frames/` folder in one you give, are opened by your user alone
(mode 0700), the files it writes are yours alone (0600), and runs under
`~/.cache/pixoo/observe/` older than 7 days are removed when a new one
starts there. Nothing is sent anywhere. A run elsewhere (`--out`) stays
until you delete it.

## Use with Claude

The MCP server has six tools: `pixoo_status`, `pixoo_preview` (renders to an
image file and returns the check's `findings`, one line each, touches
nothing), `pixoo_show` (refuses a check error with a
`confirmation_required` error unless `override_check: true`; warnings come
back in `hint`), `pixoo_notify`, `pixoo_settings`
(also runs the timer, stopwatch, scoreboard, noise meter and visualizer, through
its `tool` argument: `timer 5m`, `scoreboard 3-2`, `visualizer 4`) and
`pixoo_automate` (ambient scene, feeds, starting the daemon, `resume_ambient`).
`set_ambient` takes only a scene that passes the check; `pixoo ambient set
--override-check` forces one. The scene
guide is sent as server instructions, so the model designs with the same
rules as `pixoo scene guide`.

Every tool works the panel on this network or renders offline; none acts
on a Divoom account, so `pixoo mcp` and `pixoo mcp --http` need no
`--profile`. A tool that acts on an account would take its profile from
`pixoo --profile <NAME> mcp`, and refuse without it.

Claude Code:

```sh
claude mcp add pixoo -- pixoo mcp
```

Claude Desktop: install the `.mcpb` from a release, or add to
`claude_desktop_config.json`:

```json
{ "mcpServers": { "pixoo": { "command": "/Users/you/.cargo/bin/pixoo", "args": ["mcp"] } } }
```

Then ask for things like "make a cozy Christmas fireplace with a clock and
the date, using this photo of my living room", or "show a GIF matching
each song that plays on Spotify".

### From claude.ai, the Claude mobile apps, ChatGPT or Gemini

Web and phone clients reach MCP servers on the internet, not on your
computer, and the panel is only on your home network. `pixoo mcp --http
--port 8764 --allow-writes` serves the same tools on 127.0.0.1 behind a
bearer token (`pixoo mcp --new-token` makes it), for the family's
[connector](https://github.com/piekstra/cli-common/tree/main/connector): a
Cloudflare Worker in your own account that reaches this port through a
Cloudflare Tunnel and asks for your passphrase before a client connects.
Follow its "home modules" steps with port `8764` and the secret
`HOME_PIXOO_TOKEN`. Without `--allow-writes` only `pixoo_status` and
`pixoo_preview` are served. `pixoo_preview` writes its picture on this
computer, so a web client gets its path and description, not the picture.

Add the Worker's URL, ending in `/mcp`, in claude.ai under Settings →
Connectors; the Claude mobile apps then have it too. ChatGPT's developer
mode takes the same URL; OpenAI may limit custom tools that change things
to its business plans. Gemini (Settings → Connectors → Custom) registers
redirect addresses the connector's automatic registration does not yet
accept; a client registered by hand in the Worker, with its id and secret
entered under Gemini's Advanced settings, connects.

A running server keeps the code it started with: after `pixoo self-update`
or a reinstall, restart it (`launchctl kickstart -k
gui/$(id -u)/com.piekstra.pixoo-mcp-http` under the connector's launchd
agent). [SECURITY.md](SECURITY.md) says how to revoke access.

## Commands

| Command | What it does |
| --- | --- |
| `discover [--save]` | Find panels on this network |
| `observe [--seconds N] [--match FILE…]`, `observe --snapshot` | Watch the panel through the camera: frames, a contact strip, each distinct picture and a timeline, named after known designs (needs ffmpeg) |
| `status` | Reachability, settings, the noise meter and visualizer style, what is showing, the daemon. It does not read the timer, stopwatch or scoreboard, since reading one can put it on the screen; their own commands read them |
| `show SRC`, `text WORDS`, `preview SRC -o FILE` | Put something on the panel, or render it to a file |
| `check SRC [--publish]` | Look for mistakes a viewer would see; `show`, `text`, `ambient set` and `publish` run it first |
| `export SRC -o FILE.gif` | A 64×64 GIF to import in the Divoom app |
| `video SRC -o FILE.mp4` | A video for Reels, TikTok and Shorts: the design playing whole loops with its tune (needs ffmpeg) |
| `video --playlist ID -o FILE.mp4` | A playlist's video: its designs in order to its soundtrack, each dissolving into the next (needs ffmpeg) |
| `tune list [--kind K]`, `tune render ID -o FILE.wav` | The design library's 8-bit tunes and its playlists' soundtracks; render one as the site plays it |
| `tune arrange [--check]` | In a checkout of this repository: arrange the playlists' soundtracks into `site/soundtracks.json` (`make soundtracks` also sets their gains) |
| `publish SRC --title T`, `unpublish ID` | Post to the Divoom app's gallery (`--profile <NAME>`, signed in with `auth login`), or remove a post; `--wait` waits out the gallery's limit, `--queue` queues the post |
| `publish-design NAME` | Post a built-in design as the library's go up: its art version publicly, its clock face shared on face 284, all from the catalogue |
| `publish-queue list\|run\|retry\|remove\|prune` | The queued posts; `run` posts them paced for the gallery's limit |
| `face categories\|list\|mine\|settings\|set\|add\|remove\|share` | Clock faces on your Divoom account: the store, My Faces, a face's settings, sharing yours |
| `playlist list\|show\|create\|add\|remove\|rename\|describe\|cover\|hide\|unhide\|delete\|play\|time\|sync` | Playlists on your Divoom account; `play` starts one on the panel, shuffled |
| `custom pages\|show\|set\|add\|clear\|time\|play\|sync` | Custom pages: posts a face plays in order |
| `avatar show\|set SRC\|use FILE_ID` | Your Divoom profile picture: read it, set a new one from a picture, GIF or scene, or use an existing drawing |
| `community posts\|inbox\|followers\|comments ID\|unanswered\|reply ID COMMENT TEXT\|like ID COMMENT` | Your posts' counts, comments and replies, likes, followers; reply to a comment, or like one |
| `community following\|follow USER_ID\|messages\|bio [set TEXT]` | Who you follow; follow or unfollow someone; your message threads; your profile's bio |
| `community rewards [--shop]`, `community contest` | Your level, points and today's missions, and the points shop; the running contest, its entries and Divoom's announcements |
| `community accounts list`, `posts list\|get ID`, `comments list ID\|unanswered\|reply ID COMMENT TEXT` | The same in the `social/v1` shapes every social platform's CLI emits |
| `scene templates\|template\|validate\|schema\|guide` | Scene design tools |
| `notify TEXT` | A notification that puts back what was showing |
| `overlay text\|clear` | Panel-drawn text over the current picture |
| `brightness`, `screen [on\|off]`, `channel`, `clock`, `time-format 12\|24`, `rotate`, `mirror`, `sync-time`, `buzz`, `reboot` | Panel settings |
| `timer start 5m\|stop`, `stopwatch start\|stop\|reset`, `scoreboard --red N --blue N\|--reset`, `noise on\|off` | The panel's tools; with no action, each reads its state. Reading the timer or scoreboard brings it up on the panel, and the stopwatch may |
| `visualizer [STYLE]` | The music visualizer: 0-11 built in, 12 and up made in the Divoom app |
| `ambient set\|clear\|show\|resume` | The daemon's resting scene; `resume` puts it back after the panel's own screens |
| `feed list\|add\|remove\|test` | Live data feeds |
| `music now\|show` | What is playing, and showing it |
| `daemon run\|install\|uninstall\|status` | The background service |
| `api COMMAND --data JSON` | A raw device command; with `--cloud`, a command to Divoom's cloud as the signed-in account, asking first unless it reads (`docs/divoom-app.md`) |
| `auth login\|status\|logout --profile NAME` | A profile's Divoom account for `publish`, `face`, `playlist`, `custom`, `avatar` and `community` |
| `auth set-credential` | The GIPHY key (one for the machine; no `--profile`) |
| `auth key [--no-dialog] --profile NAME` | Read the profile's stored Divoom session (the adopted keychain item, or the vault's key) and say whether macOS had to ask (auth-key/v1). Run it first after an install; `--no-dialog` tells a scheduled job whether it can read the session with nobody at the screen |
| `profiles list\|add\|rename\|remove\|adopt\|leftovers` | The profiles, one Divoom account each (profile-list/v1, profile-change/v1), and what is kept for none of them (profile-leftovers/v1, profile-leftover-removed/v1) |
| `config`, `mcp`, `self-update`, `completions`, `info` | The family's standard commands |

Every command takes `--json` (one document on stdout) and exits 0 on
success, 2 on bad usage, 3 when a sign-in is missing or expired, 4 when
something named does not exist, 5 when the panel or a service fails or
another pixoo held the config file for 10 s (run it again), and 6
when confirmation is needed (`--force`).

## Notes

- The panel is reached over plain HTTP on the local network
  (`http://<ip>:9000/divoom_api`). On macOS, a binary without Local Network
  permission cannot reach it; `pixoo` falls back to `/usr/bin/curl`, which
  has it. `docs/device-api.md` has this and the other device quirks.
- `discover` asks Divoom's cloud lookup service which panels share your
  public IP address. Nothing else leaves your network, except GIPHY searches
  when you configure a key, and `auth login` and `publish`, which talk to
  Divoom's servers.

## License

Copyright (C) 2026 Caleb Piekstra. Licensed under the GNU Affero General
Public License, version 3 only (AGPL-3.0-only); see LICENSE.
