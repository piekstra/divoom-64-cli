# Security

## What pixoo holds

- **An optional GIPHY API key**, only in the OS keychain under
  `piekstra.pixoo` (`pixoo auth set-credential`, read from stdin), or from
  `GIPHY_API_KEY`. It is sent only to `api.giphy.com`, to find a GIF for the
  song playing. It is one for the machine, not a profile's.
  `pixoo --profile <NAME> auth logout --forget` removes it.
- **A Divoom session per profile**, after `pixoo --profile <NAME> auth login`: the
  account you sign in with, the account's user id and its session token, in
  the vault (`~/.config/pixoo/vault/`, entry `<storage name>/session`, sealed with
  a key kept in the keychain item `vault-key`), or, for the profile that
  adopted the sign-in kept before profiles, in the keychain item
  `divoom-session`. The password is never stored; it is read without echo
  and only its hash is sent. `pixoo --profile <NAME> auth logout` removes the
  session here, and `pixoo profiles remove <NAME>` removes it with the profile.
  `pixoo --profile <NAME> auth logout --forget` also deletes `vault-key` once
  nothing is left in the vault. The vault is shared by every config on
  the computer: a profile under `--config <PATH>` (or another
  `XDG_CONFIG_HOME`) with the same storage name uses the same sign-in. Under
  `--config`, the commands that would remove one the default config uses
  refuse.
  Divoom offers no sign-out call, so the token itself lapses on Divoom's
  schedule.
- **Which accounts posted**, in plain files beside the config:
  `state/published-designs.json` holds the account you signed in with and
  its user id for each account that ran `publish-design`, and
  `state/publish-queue.json` the user ids of the accounts that posted or have
  posts queued, with each post's profile, title and description. Signing out
  leaves both. The rollback steps in the CHANGELOG move the queue to
  `saved-0.2.0` and `saved-0.1`, with a copy of the config. The config itself
  holds the profiles' names and no account.
- **The bearer token of `pixoo mcp --http`**, after `pixoo mcp --new-token`:
  in the keychain item `mcp-http-token`, or in `PIXOO_MCP_TOKEN`, with a copy
  in your connector Worker. `pixoo --profile <NAME> auth logout --forget` deletes the item.
- **Camera frames**, from `pixoo observe`: pictures of the room the
  camera looks at, with the strip, pictures and `observe.json` made from
  them, in `~/.cache/pixoo/observe/<time>/` (or the folder given with
  `--out`). The folders it makes, and the `frames/` folder in one given,
  are opened by your user alone (0700), as is the script it hands
  Terminal on macOS; the files it writes are your user's alone (0600),
  in a folder given with `--out` too. Runs in the default folder
  older than 7 days are removed when a new run starts; delete a folder to
  remove a run sooner. Frames never leave the machine.
- **The panel's address**, in `~/.config/pixoo/config.json`, with the other
  non-secret settings and any feeds. Feed commands run as you: treat the
  config file as code.

## What leaves your network

- `pixoo discover` asks `app.divoom-gz.com` which panels share your public
  IP address (Divoom's own lookup).
- GIPHY searches (artist and title), only with a key configured.
- `pixoo --profile <NAME> auth login` sends the account you sign in with and the MD5 of the password to
  `appin.divoom-gz.com` over HTTPS. That hash is what Divoom checks, so
  whoever holds it can sign in as you: it is never written down here.
- `pixoo --profile <NAME> publish` and `pixoo --profile <NAME> publish-design` send the drawing, its title,
  description and tags, and the session token to `appusa.divoom-gz.com`; a
  public drawing is then visible to every Divoom user. `publish-design`
  also stores the clock face's picture there (`Cloud/UploadLocal`: no
  gallery post, but its file is served to anyone with its address, as a
  private post's is) and shares the face to Divoom's face store with its
  name, description and colours. `pixoo --profile <NAME> unpublish` sends the drawing's id.
  Only these commands post anything; no MCP tool publishes.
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

## Web access: `pixoo mcp --http`

`pixoo mcp --http --port 8764` serves the same tools on `127.0.0.1` only,
and refuses any request without the bearer token. Without `--allow-writes`
it serves only `pixoo_status` and `pixoo_preview`. A web or phone client
reaches it through the family's
[connector](https://github.com/piekstra/cli-common/tree/main/connector), a
Cloudflare Worker and Tunnel in your own Cloudflare account, which asks for
your passphrase before a client connects. Tool calls and their results then
cross Cloudflare and reach the client's model; the connector's
[threat model](https://github.com/piekstra/cli-common/tree/main/connector#threat-model)
says what each party can see.

To revoke access:

- **A new token**: `pixoo mcp --new-token --overwrite`, then restart the
  server (`launchctl kickstart -k gui/$(id -u)/com.piekstra.pixoo-mcp-http`
  under the connector's launchd agent) and set the same value as the
  Worker's `HOME_PIXOO_TOKEN`. The old token stops working at the restart.
- **No web access**: stop the server and the tunnel
  (`launchctl bootout gui/$(id -u)/com.piekstra.pixoo-mcp-http`, and the
  same for the tunnel's agent).

`pixoo --profile <NAME> auth logout --forget` deletes the stored token but does neither: a
running server keeps the token it started with.

## Reporting

Open a private security advisory on the GitHub repository rather than a
public issue.
