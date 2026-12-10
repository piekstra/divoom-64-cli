# CLAUDE.md

The canonical agent guide is **[AGENTS.md](AGENTS.md)**: read it first.

Claude Code specifics:

- **Gate on `make verify`.** A change is done when it is green. Tests are
  offline and never read the real keychain.
- **Preview before sending.** `pixoo preview … -o x.png --grid` renders
  exactly what the panel gets (panel-drawn text approximated); read the PNG
  and the check's findings it prints. Send to the panel only when the owner
  asks. Do not pass `--override-check` to get past a finding unless the
  owner has seen it and asked.
- **Confirm after sending.** `pixoo observe --snapshot` shows what the
  panel shows now: read the PNG it prints. For what it does over time,
  `pixoo observe --seconds N` and its `strip.png` and timeline. Do not ask
  the owner what the panel shows.
- **Never poll `music`.** The first AppleScript call raises a macOS
  Automation prompt; a loop raises it again and again.
- **"Deployed" means installed.** `make install`, and restart the daemon
  (`pixoo daemon install` or `launchctl kickstart`) so it runs the new build.
- **Public repo.** No real IP addresses, device ids, MAC addresses or keys in
  any diff, fixtures included.
