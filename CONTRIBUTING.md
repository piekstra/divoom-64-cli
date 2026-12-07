# Contributing

1. Read [AGENTS.md](AGENTS.md): the house style and the safety rules.
2. `make verify` must be green before a PR. Tests are offline.
3. Device findings (a command, a wire shape, a quirk) go in
   `docs/device-api.md` with how they were confirmed.
4. Fixtures are scrubbed: exact structure, dummy values as described in
   `tests/fixtures/README.md`.
5. A new command validates its arguments before any network or keychain
   access, emits one `schema`-tagged DTO under `--json`, and maps every
   failure onto the family exit codes.
6. Shared mechanisms belong in `cli-common`; only Pixoo-specific logic lives
   here.
