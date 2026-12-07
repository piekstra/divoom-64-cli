# Security

## What pixoo holds

- **An optional GIPHY API key**, only in the OS keychain under
  `piekstra.pixoo` (`pixoo auth set-credential`, read from stdin), or from
  `GIPHY_API_KEY`. It is sent only to `api.giphy.com`, to find a GIF for the
  song playing. `pixoo auth logout` removes it.
- **The panel's address**, in `~/.config/pixoo/config.json`, with the other
  non-secret settings and any feeds. Feed commands run as you: treat the
  config file as code.

## What leaves your network

- `pixoo discover` asks `app.divoom-gz.com` which panels share your public
  IP address (Divoom's own lookup).
- GIPHY searches (artist and title), only with a key configured.
- URLs you pass to `show`, and feed URLs, are fetched as given. A feed with
  `--header-env` sends that variable's value as an `Authorization` header,
  and only over HTTPS.

The panel itself is reached over plain HTTP on the local network; it offers
nothing else.

## The daemon's webhook

`pixoo daemon` listens on `127.0.0.1` only (default port 7464). It refuses
requests with an `Origin` header (so a web page cannot post to it), a
`Host` other than `127.0.0.1` or `localhost`, or a non-JSON body, and
caps bodies at 2 MB. With `PIXOO_WEBHOOK_TOKEN` set in its environment, every
request must carry `Authorization: Bearer <token>`. Any local program can
otherwise post notifications and scenes.

## The MCP server

`pixoo mcp` serves six tools over stdio. Two read (`pixoo_status`,
`pixoo_preview`); four change the panel or its setup and are marked so a
client asks before each call. `pixoo_automate` can add feeds, and a command
feed runs a shell command: approve those calls as you would a command typed
in a terminal. What the tools return (panel settings, feed names and values,
file paths) goes to the model as part of the conversation.

## Reporting

Open a private security advisory on the GitHub repository rather than a
public issue.
