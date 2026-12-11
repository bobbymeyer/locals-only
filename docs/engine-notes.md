# Engine notes (phase 1 spike)

## Build and where it comes from
- Repo: https://github.com/minidogenft/OpenBOR-WASM, commit 413be78bbad59940270ed06e2015ff66ea1c85f6 (BSD-3, see `web/vendor/OPENBOR-LICENSE`).
- Vendored runtime in `web/vendor/`: `OpenBOR.zip` (OpenBOR.wasm + OpenBOR.js, built 2024-10-30), `main.js`, `fflate.min.js`, `game.css`, `mobile.js`, `nipplejs.min.js`, `buttons.zip`.
- "7533" is the OpenBOR 4.0 SVN revision (Build 4.0, Revision 7533) the WASM port is based on; the port adds WebM VP9 video, .ogg sound effects, legacy holes, a stereo fix and an "up" direction fix (CHANGE.md). Forum posts that say 7612 refer to a later revision; this build is 7533.
- Not used: the repo's sample game `content/game.zip` (Super Doginals, CC BY 4.0, Mini Doge branding). Nothing from it ships. Only its file layout was read to learn the module format. The module here (`module/`) is written from scratch with generated placeholder art.

## How it loads
- `game.html` (template in `web/game.html`, title filled by `scripts/build_web.py`) loads `main.js`, which fetches `OpenBOR.zip`, unzips it with fflate into blob URLs, and fetches `game.zip`. Zip entries are written into the Emscripten virtual FS (`FS.writeFile`), then an empty `/Paks/<document.title>.pak` is created so the engine boots from loose `data/`. A single `.pak` also works (`assetType: 'pak'`).
- No SharedArrayBuffer, no pthreads (`OpenBOR.js` has neither), so no COOP/COEP headers are needed. GitHub Pages works. No QUEUE entry needed.
- The title decides the pak and cfg name: `document.title` must match the Saves cfg name if one is shipped.
- Saves and key bindings are not persisted: the FS is in-memory (no IDBFS mount; `syncfs` appears in the JS but main.js never calls it), so config and key bindings reset on every load. Default keys are the engine defaults; the game must ship its bindings in an `Saves/<title>.cfg` inside the zip, or live with defaults. Default keys seen working: Enter = start, arrows = move.
- Canvas: `baseWidth/baseHeight` 320x240, main.js scales to the largest multiple (quarter steps) that fits the window, CSS `image-rendering: pixelated`.
- game.html uses `./content/` (relative) so it works under a subpath such as GitHub Pages.

## What the build supports (tested)
- Images: indexed GIF and indexed PNG load. A truecolor (RGB) PNG as a `bglayer` fails with "Error loading file". The 8-bit screen takes one palette, so every sprite and plate must share the level's palette indices (a sprite with its own palette renders with the wrong colors). Pillow's GIF writer renumbers palette entries unless `optimize=False`; `scripts/build_web.py` does that. Phase 5 and 6 quantize to the one shared palette anyway.
- Audio: `.ogg` music loads (a 2 s stereo Vorbis file played without error). `.wav` is the stock format for effects, and the port adds `.ogg` effects. Engine strings also list `.bor` paks and `.bmp`. Local ffmpeg has no libvorbis; the native `vorbis` encoder works only with `-ac 2 -strict -2`. Phase 7c should use that or `brew install vorbis-tools` (oggenc).
- Missing menu music (`data/music/remix`) logs "Can't play music file" to the console as a normal log line, not an error; ship a menu track in 7c or ignore.
- Required engine assets in `data/`: `bgs/{logo,titleb,title,select,loading,complete,hiscore,unlockbg}.gif`, `sprites/font..font8.gif` (144x144, 16x16 grid of 9x9 cells, indexed), `sprites/shadow1..6.gif`.
- Mono Vorbis is rejected by ffmpeg's encoder; use stereo.

## Level format findings
- The lane commands `z`, `zmin`, `zmax`, `minz`, `maxz` are all "not understood" in level files in this build, and `changelevelproperty` has no lane property (supported: basemap, bgspeed, cameraxoffset, camerazoffset, gravity, hole, maxfallspeed, maxtossspeed, quake, rocking, scrollspeed, type, vbgspeed, wall). `changeopenborvariant("player_min_z", n)` throws. Measured default lane at 320x240: feet y 160 (up limit) to 232 (down limit).
- spec.json asks for zmin 168 / zmax 224. Phase 7 must either find the setting or author plates so the floor band matches 160..232 and then record the measured values (the roadmap already says zmin/zmax are measured). Not blocking.
- `bglayer` takes the 16-number form shown in `module/data/levels/test.txt` (copied from the engine's documented syntax, not from a game).

## Scripted driving and checks
- `scripts/build_web.py` builds `build/web` (release) and `build/web --debug` -> `build/web-debug`. The debug build replaces `levels.txt` with one `Debug` set whose level spawns the boss at x 220 on frame zero, and gives the hero 100000 health (invincible for check purposes). The debug build is never shipped; phase 8 deploys `build/web` only.
- `scripts/drive.mjs <dir> <prefix>` serves the build, loads it in headless Chromium, presses keys (`KEYS=Enter,Enter,Enter` gets from title to the level), holds arrows, takes canvas screenshots and fails on console errors. `scripts/measure_hero.py` finds the magenta placeholder hero in the shots.
- `scripts/check_engine.sh` runs all of the above for both builds and asserts the hero moved right and up/down. Title screen needs 3 Enters (logo, title menu, set/player skip).

## Game flow findings (phase 7b)
- Flow in the web build, in order: `data/scenes/logo.txt` (our splash card, waits for a key) -> "Press Start" title (`bgs/titleb.gif`) -> menu (Start Game, Options, How To Play, Hall Of Fame, Quit; `bgs/title.gif`) -> "Choose Mode" (New Game / Load Game, appears even with no save; `cansave 0` in the set did not remove it) -> fighter select (`bgs/select.gif`) -> level -> ending scene -> back to title. Game over plays `data/scenes/gameover.txt` (our card holds until a key, then the engine returns to the title).
- Trimming: the menu items, Options and Hall Of Fame are engine-built and could not be removed or hidden from `levels.txt` or the scene files. How To Play plays `data/scenes/howto.txt`, so the controls card lives there. The "no mode select" and "no high scores" lines in the roadmap are met only as far as the engine allows: New Game is first and selected.
- Engine text (menu, select, HUD) is drawn dark. On a dark background it is invisible, so the engine bgs (`logo/titleb/title/select/...`) use a light ground with dark text. Cards shown through `scene` or `playgif` can be any colour because their text is baked into the GIF.
- Select screen: Left and Right cycle fighters, but a tap shorter than about 300 ms is missed (headless key events); the check holds 400 ms. Enter picks.
- `scene` lines in `levels.txt` only fire between levels, never before the first `file`. The pre-level street card is therefore a level update script (`updatescript data/scripts/card.c`, placed after `order`) calling `playgif("data/scenes/street.gif", 0, 0, 0)` once. A single-frame GIF flashes for one frame unless saved with a duration; the build saves cards with `duration` 3000 ms (key press skips). The script mechanism works in this build; `changeopenborvariant` fails to compile in a level script, so the flow-check build ends its level by killing the enemies instead.
- `z <min> <max>` is accepted in `levels.txt` between `file` lines (the lane commands the spike tried in level files are "not understood" there). The release set carries `z 168 224`; the measured lane still has to be confirmed in phase 7 once real plates exist.
- Keyboard bindings, read from Options > Control Options > Setup Player 1 in the web build: arrows move, A attack, S attack 2, Z attack 3, X attack 4, D jump, F special, Enter start and pause, F12 screenshot. The controls card says: arrows move, A punch, S kick, D jump, F special, Enter start/pause. Phase 6b must map A, S, D, F to the fighters' moves accordingly.
- Not fixed: the "Press Start" prompt for player 2 shows in the HUD even with `maxplayers 1` in `models.txt` and `levels.txt`.
- Open from phase 7c: the console logs `sound_load_sample can't load sample from file 'data/sounds/hit.ogg'` (and `special.ogg`) when the fighter models are cached, although the files are in the zip. Sound effects may not be playing. check_audio.mjs does not assert sfx separately, so it did not catch it. Needs its own look (format, or the engine's .ogg sample path) before 6b relies on the effects.
- Check builds, never shipped: `build_web.py --flow win` (shows the street card, ends the level after ~10 s) and `--flow lose` (1-health fighter, a biter that kills it). `scripts/check_flow.sh` builds and walks release, win and lose.
- Check limits (verifier): the release walk stops at the level; ending and game over are exercised only through the flow-check builds. The title state is any cream frame without a sprite (title, menu and Choose Mode all count). Only Juniper's path runs through the level. The how-to card is not visited. The console filter ignores `data/sounds/` lines.
