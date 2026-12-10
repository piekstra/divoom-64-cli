# pixoo — task runner: build/test/lint/fmt/clean/install, a cheap `smoke`
# check, and an aggregate `verify` gate. Thin wrappers over cargo so a green
# local run predicts a green CI run.

BIN := pixoo
CARGO := cargo

.PHONY: all build release test lint fmt fmt-check clean install deps smoke verify dev soundtracks designs-venv

all: verify

build: SIGN_TARGET = target/debug/$(BIN)
build:
	$(CARGO) build
	@$(SIGN)

release: SIGN_TARGET = target/release/$(BIN)
release:
	$(CARGO) build --release
	@$(SIGN)

test:
	$(CARGO) test --all --locked

lint:
	$(CARGO) clippy --all-targets --locked -- -D warnings

fmt:
	$(CARGO) fmt --all

fmt-check:
	$(CARGO) fmt --all -- --check

clean:
	$(CARGO) clean

# `--locked` installs from the reviewed Cargo.lock; the re-sign keeps one code
# identity across installs (macOS ties keychain grants and Local Network
# permission to it).
install: SIGN_TARGET = $${CARGO_INSTALL_ROOT:-$$HOME/.cargo}/bin/$(BIN)
install:
	$(CARGO) install --path . --locked --force
	@$(SIGN)

deps:
	$(CARGO) fetch

# Offline checks on the release binary: no panel, network or keychain. The
# keychain service points at an empty test name so nothing can prompt.
smoke: export PIXOO_KEYCHAIN_SERVICE = piekstra.pixoo.hermetic-tests
smoke: release
	./target/release/$(BIN) --version
	./target/release/$(BIN) --help > /dev/null
	./target/release/$(BIN) info > /dev/null
	./target/release/$(BIN) mcp --list-tools > /dev/null
	./target/release/$(BIN) scene templates > /dev/null
	./target/release/$(BIN) preview @fireplace -o target/smoke-fireplace.png -q

verify: fmt-check lint test smoke

# The playlists' soundtracks: arrange them from designs/arrangements.json,
# set their gains in Chromium (Playwright, as site/TUNES.md says), then
# check the file is what the arrangements make.
PLAYWRIGHT_MODULES ?= /tmp/pw/node_modules
soundtracks:
	$(CARGO) run --quiet -- tune arrange
	NODE_PATH=$(PLAYWRIGHT_MODULES) node site/dev/check-tunes.cjs --file site/soundtracks.json --write
	$(CARGO) run --quiet -- tune arrange --check

dev: SIGN_TARGET = target/debug/$(BIN)
dev:
	$(CARGO) build
	@$(SIGN)

# Re-sign with the stable pk-cli-codesign identity. No-ops with a note where
# the helper is absent (CI, Linux, a machine without setup-dev-signing.sh).
define SIGN
if [ -x "$$HOME/Dev/cli-common/scripts/dev-sign.sh" ]; then \
	"$$HOME/Dev/cli-common/scripts/dev-sign.sh" "$(SIGN_TARGET)"; \
else echo "cli-common/scripts/dev-sign.sh not found — $(SIGN_TARGET) left ad-hoc signed"; fi
endef

# The Python the design generators run on (designs/tools/README.md).
designs-venv:
	python3 -m venv .venv
	.venv/bin/pip install -r designs/tools/requirements.txt
