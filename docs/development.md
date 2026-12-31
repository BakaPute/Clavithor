# Development

## Layout
| Path | What |
|---|---|
| `bin/thor_app.py` | the driver: touch reader, UI drawing, IPC server |
| `bin/engine.py` | `UInputBridge` and `TouchGestureProcessor` |
| `bin/keyboard_layout.py` | on-glass keyboard geometry |
| `bin/key_render.py` | key label drawing (pure cairo) |
| `bin/keyboard_settings.py` | keyboard timing settings and limits |
| `bin/modifiers.py` | Shift / Ctrl / Alt / Win state machine |
| `bin/gleipnir_view.py` | read-only Gleipnir status for the ribbon and Quick Controls |
| `tests/test_keyboard_handlers.py` | drives the real touch handlers with a fake keyboard; needs GTK, so run it on the Thor (prints `skip` elsewhere) |
| `tests/render_screens.py` | renders every mode of the real drawing code to PNG (run it on the Thor) |
| `tests/render_keyboard.py` | renders the keyboard labels to PNG for a visual check (needs pycairo; run it on the Thor) |
| `bin/system_stats.py` | battery/CPU/GPU/RAM/backlight/volume sampling and setters |
| `bin/dim_mirror.py` | idle tracker and the bottom-screen dim follower |
| `bin/omnithor_manager.py` | standalone GTK window and CLI |
| `debug_codes.py` | diagnostic codes and logger |
| `main.py`, `plugin.json`, `package.json`, `dist/index.js` | the Decky plugin (backend and panel) |
| `systemd/` | the user unit and the optional sudoers fragment |
| `bin/legacy.py`, `scripts/build-release.py` | take over the files of 1.1.0 and earlier; to be removed in a few versions, with `tests/test_legacy.py` |
| `scripts/deploy.sh`, `scripts/thor-install.sh` | install the last commit onto a Thor over SSH, the way the update button does it |
| `scripts/artemis-wrapper.sh`, `scripts/update-artemis-config.py` | helpers for running the Artemis streaming client in Game Mode; not part of OmniThor's function |
| `tests/` | unit tests that need no device |

## Running the tests
```bash
scripts/test.sh                          # every test, in parallel
python3 -m pytest -q tests/test_pads.py  # one file
```
The Python tests use fake hardware, pipes and socket pairs and run on any OS (except `tests/test_driver_sync.py`, which needs `os.chown` and skips itself on Windows); they are also run on the Thor by the deploy routine, so none of them may touch the real volume, backlight or sudo (`tests/test_system_stats.py` blocks real commands and fails if anything slips through). `tests/test_panel_logic.cjs` runs the Decky panel's pure helpers (`mergeStatus`, `makeThrottle`) under Node. The driver itself needs GTK, cairo, `/dev/uinput` and the Thor's bottom-screen session, so it can only be exercised on the device. Syntax checks that work anywhere:
```bash
python -m py_compile main.py debug_codes.py bin/*.py
node --check dist/index.js
bash -n scripts/deploy.sh scripts/thor-install.sh
```

## The panel has no build step
`dist/index.js` is plain JavaScript written against the globals Decky injects (`DFL`, `SP_JSX`, `SP_REACT`), kept in the repo as shipped. Its manifest name must equal the `name` in `plugin.json` (`OmniThor`).

## Changing things
- **A new setting:** add the key to the gesture processor (`engine.py`) or the app (`_apply_mirror_settings` is the pattern), to `get_status`, to the defaults in `main.py` and `omnithor_manager.py`, to the panel, and to [configuration.md](configuration.md).
- **A new IPC action:** add it to the `_ipc_loop` chain in `thor_app.py` and to the table in [architecture.md](architecture.md). The manager builds its requests with `ipc_util.settings_request` / `brightness_request`, and `tests/test_ipc_util.py` checks that they only use actions the driver handles.
- **A new diagnostic code:** add it to `DebugCode` and `CODE_DESCRIPTIONS` in `debug_codes.py` and to the README table.

## Conventions
- Linux-bound files are pinned to LF by `.gitattributes` (Windows checkouts use `autocrlf`). Never let CRLF reach the Thor.
- Keep device addresses, MAC addresses and credentials out of tracked files. `local/` is git-ignored.
- Never rewrite published history without a backup bundle (`git bundle create ../backup.bundle --all`).

## Releasing
1. Turn the changes into a `## X.Y.Z (date)` section of `CHANGELOG.md`, set `version` in `package.json`, and push `main`. Installed consoles are offered it by the plugin's update button.
2. Run `scripts/publish-zip.sh`. It builds `OmniThor.zip` from `HEAD`'s committed files, with one top-level `omnithor/` folder, and pushes it to the `decky` branch. New installs from Decky download `https://github.com/BakaPute/OmniThor/raw/decky/OmniThor.zip`.
3. The Armada Store only installs from GitHub releases: to be listed there, create a release `vX.Y.Z` and attach the same zip.
