# Changelog

## 0.1.0 (unreleased)

First release.

- `show`, `text`, `preview`: pictures, GIFs, APNG/WebP and video (ffmpeg)
  as pixel art, with styles, palettes, dithering and timing options.
- Scenes (`pixoo-scene/v1`): layers, procedural effects, sprites, patterns,
  and panel-drawn live text; seven templates; `scene guide` and
  `scene schema`.
- Frames made of 2×2 or 4×4 blocks are sent at 32 or 16 px.
- `notify`, `overlay`, and the panel settings commands.
- The daemon: ambient scene, notifications that interrupt uploads, command,
  URL and music feeds, a localhost webhook; launchd and systemd install.
- `mcp`: six tools for Claude and other MCP clients.
- `auth status` reports `giphy_key` as `env`, `keychain`, `none`, or
  `unavailable` (with `giphy_key_error`) when the keychain cannot be read.
- Discovery through Divoom's LAN lookup; a curl fallback for macOS Local
  Network privacy.
