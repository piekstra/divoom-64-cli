# Changelog

## 0.1.0 (unreleased)

First release.

- `show`, `text`, `preview`: pictures, GIFs, APNG/WebP and video (ffmpeg)
  as pixel art, with styles, palettes, dithering and timing options.
- Scenes (`pixoo-scene/v1`): layers, procedural effects, sprites, patterns,
  and panel-drawn live text; seven templates; `scene guide` and
  `scene schema`.
- Frames made of 2×2 or 4×4 blocks are sent at 32 or 16 px.
- `export`: a 64×64 global-palette GIF89a to import in the Divoom app.
- `publish`: post to the Divoom app's gallery as your account, in the
  app's own 64×64 format, after `auth login`. Asks first; `--dry-run`
  shows what would be sent. `unpublish` removes a post. `auth login
  --account` takes what the app's account field does (an e-mail address,
  phone number or account name). `auth status`
  reports `divoom_account`, and `auth logout` signs out of Divoom.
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
