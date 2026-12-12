---
created: 2026-12-10
tags:
  - roadmap
  - open-streets-of-rage
type: roadmap
---
Roadmap for [[Projects/Open Streets of Rage/Concept|Locals Only]], a working title Bobby can change. Written to be handed to agents that run without Bobby in the loop. The vault folder keeps its first-draft name, "Open Streets of Rage", so links don't break; nothing in the game, repo, URL or social files uses that name.

## Decisions so far

| Area | Decision |
| --- | --- |
| Goal | Playable web game, plus a couple of thumbnail previews and a short preview video for social |
| Title | "Locals Only", a working title Bobby can change. The repo is `locals-only` and the game serves at bobbymeyer.com/locals-only/. |
| Originality | Everything in the game is original: title, characters, enemies, bosses, sprites, backgrounds, music, sound effects and screens. Nothing is downloaded, traced, re-diffused or copied from any existing game, renamed or not. Genre mechanics (walk, punch combo, jump, grab, throw, a screen-clearing special, scroll locks, a boss at the end) are fine. |
| Joke | Two playable tourists from LA on an Ojai weekend: Sterling, a man in a loud plaid suit, and Juniper, a woman in flowy linen. Locals attack them. |
| Enemies and bosses | Regular enemies are original locals, drawn through the same LoRA pipeline as the fighters. One boss per level, each an original design (see Bosses). |
| Levels | Version one is a single level: Ojai Avenue (downtown Ojai) with the Broker, head of the board of realtors, as the boss. Stretch goals, in order: El Roblar (Meiners Oaks), Ventura Avenue at Miramonte, Ventura Avenue at Oakview. |
| Machine | Everything runs on the Mac Studio |
| Imagery | Browser-driven screenshots of Street View, side-facing, stitched per street. Bobby has accepted the terms risk for a goofy social post. |
| Plates | ComfyUI with Krea 2, plus a 16-bit LoRA chosen from the shortlist below by a bake-off. Plates must read as 16-bit beat 'em up backgrounds, not as photos. |
| Sprites | Sterling and Juniper, every enemy, the Broker and the volunteer officer are generated in ComfyUI over pose guides the agents make themselves (phase 0b): simple mannequin frames drawn by script or generated fresh in ComfyUI, never traced from another game's sprites. Fixed seed, shared palette snap. Frame size comes from `spec.json` (phase 2). |
| Engine | OpenBOR 4.0 build 7533, tested only in the community browser build |
| Oversight | A few checkpoints where Bobby looks at plates. Anything needing his eyes goes to a queue file. |
| Budget | Inside the Claude Max subscription. No time cap. The run stops and asks Bobby once weekly usage has gone up by half of what was left at the start. Efficient throughout. |
| Level length | Three screens of street per level, then a boss |
| Speech bubbles | Comic-style bubbles are new to the game, not copied. Now and then, usually as a fight starts, a local enemy shouts "Locals only!" in a small bubble over its head. Phase 6b builds it. |
| Volunteer special | A once-per-life special that clears the screen: a very old volunteer officer rolls up in an Ojai Volunteers in Policing patrol car (see Volunteer special) |
| Audio | Original chiptune music and sound effects, written by the agents (phase 7c). Bobby may replace tracks later, so they live in one folder behind a mapping file. |
| Risk accepted | Street View imagery for a one-off non-commercial post. Bobby accepted it. |
| Hosting | GitHub Pages, served through bobbymeyer.com on Netlify like his other interactive posts |
| Social | Instagram |
| Queue | `Projects/Open Streets of Rage/QUEUE.md` in the vault. Bobby asks for updates. Digest notifications at most once per hour, 7 am to 5 pm Pacific. |
| Permissions | Very permissive: bypass-permissions mode on the Studio |
| Defaults pending veto | Regular enemy types, as original locals: a hoodie-and-flip-flops surfer local (the one who shouts "Locals only!"), a trail runner in a hydration vest, and a rancher in a work jacket and hat. Affectionate archetypes, not caricatures or likenesses of real people. Bobby can veto or swap them at checkpoint 2. |

## Composition rules (plates)

| Rule | Detail |
| --- | --- |
| Canvas | 240 high, 320 wide per screen |
| Layers | Sky and mountains (slow bglayer), storefront facades (panel, sets level width), poles, trees and parked cars (fglayer) |
| Floor | One flat walking band. zmin is measured from the image top to the floor edge. |
| Perspective | Rectify facades to frontal before stylizing |
| Palette | One shared palette per level. Quantize every layer to it. |
| Scale | Sprites use the frame size set in `spec.json` (phase 2), and plates are scaled to match, using the stage-to-sprite height ratio phase 2 sets |
| Unknown | Lane-band proportion, layer count per stage, scroll ratios and stage-to-sprite height ratio. Phase 2 sets them from general 16-bit and OpenBOR references, without downloading any game's assets. |

Sources: [Sega Retro](https://segaretro.org/Sega_Mega_Drive/Technical_specifications), [OpenBOR level z](https://chronocrash.com/forum/threads/z-vs-panel-interaction.8250/post-112079), [fglayer help](https://www.chronocrash.com/forum/goto/post?id=100310), [Streets of Fight pack](https://ansimuz.itch.io/streets-of-fight) (a scale reference only; none of its art is used).

## Agent operating rules

These follow Anthropic's published long-running-agent guidance: [harnesses](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), [harness design](https://anthropic.com/engineering/harness-design-long-running-apps), [Claude Code best practices](https://code.claude.com/docs/en/best-practices).

1. First session is an initializer. It copies the vault's project `CLAUDE.md` into the repo and creates `feature_list.json`, `progress.txt`, `init.sh` and a git repo with an initial commit, with `assets-src/` and `checkpoints/` in `.gitignore`. It only verifies the vault `QUEUE.md`, which already exists, so there is one queue.
2. `feature_list.json` is JSON. Agents may change only the `passes` field of an item, never remove or reword items. Each item carries a `depends_on` list copied from the Dependencies table under Phases, set at creation and never edited. An item can start once every item in its `depends_on` passes, whatever its place in the list.
3. Every later session starts by reading `progress.txt`, the feature list and `git log`, running `init.sh`, and checking the last item still works before starting a new one.
4. One feature at a time. Commit after each with a descriptive message and append to `progress.txt`.
5. An item passes only when its check passes. No check, no pass. Checks are listed per phase below.
6. Prefer a fresh context over compaction when a session gets long. State lives in the files.
7. Quality checks are run by a separate verifier agent in a fresh context, not by the agent that made the work.
8. Anything that needs Bobby goes into `QUEUE.md` as an entry: item, what's needed, why, what was done so far. `QUEUE.md` lives in the vault at `Projects/Open Streets of Rage/QUEUE.md`. Blocked items pause only themselves. Notify Bobby at most once per hour between 7 am and 5 pm Pacific, in one digest covering new entries. The runner sends the digest: it checks `QUEUE.md` for new entries and, at most once an hour in that window, posts a short message with `curl` to an unguessable [ntfy](https://github.com/binwiederhier/ntfy) topic (open source, MIT, with free phone apps). Topics on the public server are open to anyone who knows the name, so the message says only that entries are waiting. The runner also writes the topic name into the Notifications entry in `QUEUE.md`, since a 200 response proves only that the post was accepted, not that a phone received it. Phase 0 tests one real push, only on `init.sh`'s first run, and falls back to a macOS notification on the Studio if it fails. Bobby answers an entry by editing its Status cell to `answered: <answer>`, and the agents act on it and mark it `done`. Checkpoint images are downscaled, saved in a `checkpoints/` folder next to `QUEUE.md` and embedded in the entry, so Bobby can look at them in Obsidian on his phone.
9. When something is blocked, the agent asks "what else can I do while this waits?" and does that.
10. Attempt cap: after 3 failed attempts at an item, stop, log what was tried to `QUEUE.md`, and move on.
11. Usage cap: at the start of the run, read the weekly percentage used (`/usage` in an interactive session, the status line file in the runner, see Runner) and record it as S. `/usage` reports percentages, not tokens ([explainer](https://allthings.how/claude-code-usage-limits-explained-pro-max-and-weekly-caps/)). The cap is S plus half of what's left, which is S + (100 - S) / 2. When weekly usage reaches the cap, stop, save state to `progress.txt`, and add a row to the [[Ask Queue]] (Project "Open Streets of Rage") asking Bobby whether to continue. Continue only if he says yes, then set a new cap the same way. Check the usage percentage at each session start and after each phase. Bobby's own chats draw on the same pool, so they count toward the cap. If the weekly limit resets mid-run, re-baseline and ask Bobby before continuing. There is no wall-clock cap. Don't burn usage for its own sake.
12. Mechanical work goes in scripts, not model calls: stitching, slicing, palette quantizing, measuring and generating level text. Image generation runs locally in ComfyUI on the Studio, as its own server outside the sessions. Agents submit jobs through its API and poll for results, so a long generation isn't tied to a session and no shell command runs past its timeout ([headless docs](https://code.claude.com/docs/en/headless) note that long commands and background work get cut off in `-p` runs).
13. Model choice: the mid-tier model by default, the cheapest tier for subagent work like searches and file moves, and the top tier only when stuck. Keep teams small, because usage scales with the number of teammates ([costs doc](https://code.claude.com/docs/en/costs.md)). The verifier reviews downscaled images.
14. Plan limits: Max has a rolling 5-hour session limit and a weekly cap, pooled across Claude chats and Claude Code ([support](https://support.claude.com/en/articles/11014257-about-claude-s-max-plan-usage), [explainer](https://allthings.how/claude-code-usage-limits-explained-pro-max-and-weekly-caps/)). At a session limit, wait for the reset and continue. At a weekly limit, write state to `progress.txt` and the Ask Queue and stop, since Claude Code won't wait out a weekly reset on its own ([explainer](https://www.ssdnodes.com/learn/claude-max-limit-reset-windows)). Read the usage percentage at the start of each session (status line file, see Runner) and log it. Don't buy extra usage without asking Bobby.

## Phases

| # | Phase | Output | Check that gates "passes" |
| --- | --- | --- | --- |
| 0 | Initializer | Repo, `CLAUDE.md`, feature list with one item per phase and its check, progress file, `QUEUE.md`, `init.sh`. `init.sh` also verifies the toolchain: ComfyUI with Krea 2 support (0.26.0 per the [ComfyUI announcement](https://blog.comfy.org/p/krea-2-open-source-models-are-now)), the Krea 2 Turbo files (already in `~/models/krea-2`, with ComfyUI v0.44.0 installed) and the shortlisted LoRAs (not yet downloaded; they go next to the installed `krea2_darkbrush`, and a CivitAI login may be needed), a scriptable browser, ffmpeg, a VGM renderer (vgmplay or libvgm), one small real Krea 2 test generation on the Studio, and `gh` signed in with access to the `bobbymeyer` repos including the blog, with the `workflow` scope and permission to enable Pages. Anything missing goes to `QUEUE.md`. It also confirms the agents can write the vault queue file and that the notification path works. `init.sh` has two modes. `init.sh --full` runs all of the above, including the test generation and the test push, on the first run and whenever an agent needs it. Plain `init.sh`, run at every session start, only health-checks ComfyUI, the vault queue write and the repo, so sessions don't each spend minutes loading Krea 2. Neither mode adds a `QUEUE.md` entry for an item that already has an open one. The queue write is a hard gate before launch: macOS file-access prompts for the iCloud vault aren't suppressed by bypass mode when running under tmux, so Bobby grants access once in an interactive run. The remedy is running `run.sh` once from Terminal and approving the prompt, or granting the terminal app Full Disk Access. The Studio runbook records that processes started by launchd can't read iCloud Drive without Full Disk Access on the exact binary, so `run.sh` is started from the terminal app, never from launchd. ComfyUI already runs on the Studio as the launchd job `com.bobbymeyer.comfyui`, bound to the Tailscale address only on port 8188, not loopback, so scripts call `http://studio:8188` or the Tailscale IP and `127.0.0.1` fails. `init.sh` and `run.sh` only health-check it and never start a second copy; if it's down, `launchctl kickstart -k gui/$(id -u)/com.bobbymeyer.comfyui`. The details are in step 8 of [[Runbook - Studio Workstation]]. If the vault write fails, `init.sh` writes `QUEUE-LOCAL.md` at the repo root and sends the macOS notification, and `run.sh` refuses to start the loop until the write test passes. | Every required tool is present, or each missing one has a `QUEUE.md` entry. A CivitAI LoRA download that needs a login is the likely one. Phases 0b, 1, 2 and 3 don't need ComfyUI, so they proceed regardless. |
| 0b | Pose guides and open assets | Pose-guide strips for every animation version one needs (idle, walk, punch combo, jump, grab, throw, hurt, knockdown, and the boss's and enemies' attacks), made by the agents at the sprite height in `spec.json`: simple mannequin silhouettes drawn by script, or generated fresh in ComfyUI. Plus any open-license extras the build needs, such as a pixel font, each with its license recorded. Everything goes in an `assets-src/` folder that is neither committed nor published. Nothing is downloaded from another game: no sprite sheets, stage art, music or sound rips. | Every animation version one needs has a pose-guide strip with frame counts noted, every outside asset has its source and license recorded, and none comes from another game |
| 1 | Engine spike | OpenBOR 4.0 build 7533 web build, from [OpenBOR-WASM](https://github.com/minidogenft/OpenBOR-WASM) (its README says Build 4.0, Revision 7533, BSD-3, and that it runs from any web server), started from a community template or sample module rather than from nothing (license noted), running a blank test level in a browser, a way to drive it with scripted keystrokes, a debug level that starts at the boss and a debug option that makes the player invincible, so a scripted run can reach the boss and the end without real play (a debug build of the same code, used only for checks and not shipped in the public build), and a note of which color depths and audio formats the build supports. The agents also record the exact repo and URL of the browser build and what "7533" means in it (forum posts differ between 7533 and 7612), and note that keyboard bindings and config can't be saved in the build. They also record how the pak is loaded and whether the build needs cross-origin isolation headers or SharedArrayBuffer, which GitHub Pages can't set. If it does, `QUEUE.md` gets the problem with options (a service worker shim, or a different host). | Screenshot of the level, no errors in the browser console, scripted keystrokes move a test character |
| 2 | Target spec | `spec.json` with lane band, layer count, scroll ratios, sprite frame size and stage-to-sprite height ratio for a 320x240 screen. The agents set these from general references on 16-bit hardware and OpenBOR (the sources under Composition rules), not by downloading any game's stage or sprite sheets. | Every value written with a source or a one-line reason. "Unknown, use OpenBOR defaults and tune in phase 7" is an acceptable value for scroll ratios. |
| 3 | Frame capture | Browser-driven side-facing screenshots along each street. Starts with a one-block test: the agents work out how to set position, heading and pitch in the browser, hide the interface, and space frames along the route. The likely method is Street View URLs carrying position, heading and pitch parameters. On a CAPTCHA or block, the agents stop and queue after 3 attempts. | Frame count and overlap meet the capture spec the agents write in the one-block test (frame spacing, overlap, heading), camera heading consistent. If phase 3 yields no frames after 3 attempts, `QUEUE.md` asks Bobby for another image source (Mapillary is the fallback in the concept note). |
| 4 | Stitch | One continuous strip per street. The camera moves, so an ordinary panorama stitch won't fit. The likely method is slit-scan, taking a narrow vertical slice from each frame, tested on the one-block sample first. | Automated seam check, no visible ghosting in verifier review. If the test fails 3 times, `QUEUE.md` gets the sample and the fallback: use the frames as reference and let ComfyUI generate the street. The question goes to `QUEUE.md` right away, since it comes before any plates exist. |
| 4b | LoRA bake-off | One Ojai test frame and one Sterling pose guide from phase 0b run through each shortlisted LoRA at the same seed | Palette count, grid consistency and 16-bit beat 'em up feel compared. Top two go to Bobby in `QUEUE.md`. Phase 5 doesn't wait: the agents proceed with their top pick and Bobby can override it at checkpoint 1. |
| 5 | Plate pipeline | Rectified, stylized, palette-quantized, layer-split panels (Ojai Avenue first). Stylization runs over the whole strip in overlapping tiles at a fixed seed so panels match at the joins. The method and strength come from the bake-off. Krea 2 Turbo works at 1024 to 2048 px per side ([ComfyUI docs](https://docs.comfy.org/tutorials/image/krea/krea-2)), so tiles are generated there and brought down to the target resolution by nearest neighbor at the LoRA's grid factor, which keeps pixels crisp. The minimum is two layers, a slow background and the facade panel. Foreground poles and trees are added only if segmentation and inpainting in ComfyUI work on the test strip. The Studio already has segmentation models for this (Grounding DINO and SAM 2.1, with SAM 3 gated, in `~/models/printjack`, and Python workers in `~/dev/printjack/workers/.venv`, see step 13 of [[Runbook - Studio Workstation]]). The agents may use them, and never print or move the saved Hugging Face token. | Dimensions and palette count match the spec, the difference between adjacent edge columns at every seam and tile join is under a threshold the agents calibrate on the stitched sample, then verifier review |
| 5b | Outfit board | Reference board of Ojai-weekend looks for both fighters, using the first pass in [[Projects/Open Streets of Rage/Outfit Board|Outfit Board]] and adding more via a signed-in browser if Bobby wants | The board is ready and a keepers entry is open in `QUEUE.md`. That passes 5b, so it never blocks the run. Phase 6 uses Bobby's keepers once he answers. If he hasn't and nothing else is left to do, the agents proceed with best-guess outfits, flagged in `QUEUE.md`, and checkpoint 2 can redo them. |
| 6 | Player, enemy, boss and volunteer sprites | Sterling and Juniper, the regular enemy types (see Defaults pending veto), the Broker, and the volunteer officer and patrol car, all original and generated over the phase 0b pose guides, every animation frame aligned. The other three bosses wait for the stretch phase. | Frame dimensions match `spec.json`, palette matches, fixed seed noted, and each frame's silhouette overlaps its pose guide above a threshold the agents set. Consistency across frames otherwise rests on the verifier and checkpoint 2. |
| 6b | Players, enemies and bosses | OpenBOR entity files for Sterling and Juniper (walk, punch combo, jump, grab, throw, one volunteer special per life, no pickups), the regular enemy types and the Broker (all from phase 6): animations, hitboxes, basic AI. The stretch bosses come later; the Oakview pair will spawn as two entities. The "Locals only!" bubble is built here too: a small bubble sprite in the level palette that appears above a regular enemy for a moment at the start of a fight, and only now and then. Phase 1 notes how OpenBOR can spawn it, and the check is that it shows at least once in the level, is readable at 320x240, and doesn't get in the way of hits. The volunteer special is built here too, as in the Volunteer special section; phase 1 notes how OpenBOR can bring in an entity on a special | Each loads in the web build, attacks, takes damage and dies with no console errors |
| 7 | Level | OpenBOR level text for Ojai Avenue: panels, layers, measured zmin/zmax, spawns, the Broker | Level loads in the web build and plays to the boss |
| 7b | Game flow | Title, select, level cards, game over, ending (see Game flow below) | Fresh browser load walks title, select, the level and ending, and game over returns to title |
| 7c | Audio | Original music and sound effects written by the agents: a title track, the Ojai Avenue track, a boss track, short jingles for round start, round clear and game over, and effects for hits, whiffs, grabs, knockdowns and the volunteer special. Music is composed as data in an open chiptune format the VGM renderer that `init.sh` checks for can play (VGM for 16-bit sound chips), or a tracker module if that's easier, and rendered to the audio format phase 1 found works. Any tool used is recorded with its license. No melodies, covers or rips from any existing game. Everything lives in one `audio/` folder with an `audio-map.txt` mapping each cue to its file, so a track is swapped by replacing a file. | Music and effects play in the web build for each level, in an audio format the build supports (phase 1 note), and `audio-map.txt` names the source data and tool for each cue |
| 8 | Web deploy, staged | A repo named `locals-only` under `bobbymeyer` on GitHub, kept private, with a workflow that builds the game and deploys it to GitHub Pages on every push to main. Pages stays turned off until phase 8b, because GitHub Pages sites are public even when the repo is private ([GitHub docs](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)). In the blog repo, on a branch that is not merged, a proxy rule so it serves at bobbymeyer.com/locals-only/ and a post page in the format of the privateer post, with the game linked and a thumbnail. The agents read those repos for the pattern. Nothing is made public or merged until final QA passes and Bobby says yes in `QUEUE.md`. Phase 8 is checked locally either way. The blog change stays on a local branch, unpushed, until phase 8b, so Netlify can't build a public preview early. | The workflow builds the same output locally, the build serves from a local web server with filename case matching, and the blog builds locally with that branch checked out |
| 8b | Go public | Runs after phase 10, once Bobby has said yes in `QUEUE.md`: make the repo public, turn on Pages, confirm the Pages build is green, push and merge the blog branch | The proxied URL loads from a clean browser and the game starts |
| 9 | Social | Instagram: a Reel at 1080x1920 (9:16, H.264 MP4, 30 fps) with game footage at an integer 3x scale (960x720) centered on a branded background, a muted-audio cut of the same Reel, a 1080x1350 (4:5) image and a 1080x1080 image with the key content in the middle square, a caption draft, and a note on the AI label (see Instagram notes). Footage comes from a scripted run recorded from the browser. If it looks poor, `QUEUE.md` asks Bobby to screen-record a minute himself and the agents cut it. | `ffprobe` confirms the size, frame rate and codec of each file, and that the audio track is present in the Reel and absent in the muted cut. Browser recording has no audio, so music is added in an ffmpeg step. |
| 10 | Final QA | A scripted run in the browser from a fresh load through title, select, the level, the Broker and the ending card, using the invincibility debug option, plus a separate scripted run on the shipped build, without invincibility, to confirm the player can be hit and lose a life. The scripted run is a simple bot that walks right and mashes attack through the scroll locks. The verifier reviews screenshots taken at fixed points. | The invincible run reaches the ending card with no console errors, the normal run shows damage and game over returning to title, the verifier signs off on the screenshots, and any issue the verifier marks severe reopens the relevant item and QA reruns. |
| 11 | Stretch streets | El Roblar, Ventura Avenue at Miramonte and Ventura Avenue at Oakview, in that order, each with its boss, through phases 3 to 7, then the level set, flow and deploy updated | Each street passes the same checks as Ojai Avenue and plays to its boss. Starts only after version one passes phase 10 and Bobby has seen it. |

Version one is Ojai Avenue only, phases 0 to 10 plus 8b, which waits for Bobby's yes. Phase 11 is the stretch: the other three streets reuse the pipeline once version one is done.

Dependencies: agents pick work by this table, not by list order. An item can start once everything in its row passes. Checkpoint gating (below) still applies on top.

| Phase | Depends on |
| --- | --- |
| 0 | None |
| 0b | 0, 2 |
| 1 | 0 |
| 2 | 0 |
| 3 | 0 |
| 4 | 3 |
| 4b | 0b, 3 |
| 5 | 2, 4, 4b |
| 5b | 0 |
| 6 | 0b, 2, 4b, 5b |
| 6b | 1, 6 |
| 7 | 1, 5, 6b |
| 7b | 1 |
| 7c | 1 |
| 8 | 1 |
| 9 | 6b, 7, 7b, 7c |
| 10 | 6b, 7, 7b, 7c, 8 |
| 8b | 9, 10, and Bobby's yes in `QUEUE.md` |
| 11 | 10, and Bobby has seen version one |

Checkpoint gating: once checkpoint 1 is posted, plate-dependent work (the level text in phase 7) waits for Bobby's answer, and the agents do engine, flow, audio and deploy work in the meantime (rule 9). Sprite-dependent work, including the enemy and boss entities in phase 6b, waits the same way at checkpoint 2.

Unattended permissions: Bobby chose very permissive. The run starts in `bypassPermissions` mode, with `claude --dangerously-skip-permissions` or `permissions.defaultMode: "bypassPermissions"` in `~/.claude/settings.json`. A project settings file can't set it. Bobby accepts the one-time warning dialog in an interactive session first, so background sessions honor it. Per the [permission modes doc](https://code.claude.com/docs/en/permission-modes), deny rules still apply in this mode and allow rules don't, recognized `rm` of critical paths and `AskUserQuestion` still prompt, and the doc recommends isolated environments. So keep deny rules on personal paths outside the project (for example `~/.ssh` and the Keychains), and use `QUEUE.md` instead of questions. Auto mode isn't used: its classifier blocks downloading and executing code and judges pushes to deploy branches like `gh-pages` on their own terms, and this pipeline does both.

Locations and bootstrap: the project repo is `~/dev/locals-only` on the Studio, outside the iCloud vault, because ComfyUI outputs and binaries don't belong in iCloud. `run.sh`, `run.log`, `AGENT_STOP` and `WAITING` live at the repo root. `QUEUE.md` and the `checkpoints/` folder stay in the vault, and the initializer finds the vault's iCloud path itself and writes it, with the roadmap's path, into the repo's `CLAUDE.md` and `run.sh`. It also freezes a copy of this roadmap in the repo as `ROADMAP.md`, which the standing prompt points to. Bobby first runs `mkdir -p ~/dev/locals-only` and `cd`s into it. The bootstrap prompt, in the vault at `Projects/Open Streets of Rage/Bootstrap Prompt.md` along with the standing prompt, finds the roadmap's iCloud path itself. Then he bootstraps with one command run in that directory: `claude -p "<prompt telling it to read this roadmap and do phase 0>" --dangerously-skip-permissions`. Phase 0 ends by printing the ntfy topic and the steps to start `run.sh` in tmux, which is Bobby's step, and writes both into `QUEUE.md`. After that the runner takes over.

Runner: the rules assume something starts fresh sessions, so the initializer also writes `run.sh`. It starts each session with `claude -p` and a standing prompt, in bypass mode, without `--bare`, because bare mode doesn't use the subscription login ([headless docs](https://code.claude.com/docs/en/headless)). Each session ends by writing a `WAITING` file when nothing is actionable, meaning every remaining item is blocked on an open queue entry. The runner then sleeps and checks the Ask Queue every 10 minutes without calling the model, finding answers by searching each table row (a line starting with `|`) under `## Open` for `answered:`, skipping any line that contains `<your answer>`, so the how-to line at the top of the queue never counts and a stray pipe doesn't hide one. It removes `WAITING` and starts a session again once it finds one. It stops when every version-one item passes (each `feature_list.json` item carries a `scope` field, `v1` or `stretch`, set at creation and never edited, and only `v1` counts), when an `AGENT_STOP` file exists at the repo root, or after 3 sessions in a row with no new commit and no `WAITING` file written. Commits count as progress because one item, like the plate pipeline, can take several sessions. A rate-limit or usage error from `claude -p` is not a no-progress failure: the runner sleeps until the reset time if it can read one, otherwise 30 minutes, then retries. That covers the five-hour session limit. If the weekly limit's reset is more than about 6 hours away, the runner writes a Ask Queue row and stops, since rule 11 requires re-baselining and asking Bobby. It runs under `caffeinate -i` so the Studio doesn't sleep mid-run, and appends each session's id and cost estimate to `run.log`. Bobby starts it in tmux. References: the [Ralph loop](https://github.com/flight505/ralph) and Anthropic's [long-running agents repo](https://github.com/anthropics/cwc-long-running-agents/wiki), which has a kill-switch hook that halts every tool call while an `AGENT_STOP` file exists. On cost: a planned June 15 move of `claude -p` onto a separate credit was paused, and an October 7 update says that signed in with the plan, `claude -p` still draws from the subscription limits ([support](https://support.claude.com/en/articles/15036540)). Some terminal commands aren't available in `-p` mode, so `/usage` isn't the way to read usage in the runner. Claude Code's [status line](https://code.claude.com/docs/en/statusline) JSON exposes `rate_limits.seven_day.used_percentage` and `resets_at` on Pro and Max, but only after the first API response, and it may be absent. Phase 0 tests whether a status line script runs under `claude -p` and writes those values to a file. If it does, the runner records S at the start and checks the cap before each session. If it doesn't, the fallback cap is 60 sessions in the first run, a conservative guess Bobby can raise in the Ask Queue, alongside the cost estimate in `--output-format json` (a client-side estimate) logged in `run.log`. Since 2026-12-11 the runner is the shared one in `~/dev/.agent-runner` (see [[Agent Runner Kit]]): `run.sh` sources it, the usage cap is the shared cap file, and asks are Ask Queue rows with Project "Open Streets of Rage".

Segment choice: for each street the agents pick a stretch of about three screens of frontage, record the start and end points in `spec.json`, and show the choice at checkpoint 1.

## Bosses

Every boss is an original design, generated through the LoRA pipeline over the agents' own pose guides.

| Level | Boss | Design |
| --- | --- | --- |
| Ojai Avenue (downtown Ojai) | The Broker, head of the board of realtors | A realtor kingpin in a navy blazer with a big "SOLD" name badge, a phone in one hand and a yard sign he swings like a club. Attacks: sign swing, a shoulder charge, and calling in two enemies once his health is half gone. |
| El Roblar (Meiners Oaks) | A big local guy | A big work-shirt-and-hat local who charges and grabs. Affectionate, not a caricature. |
| Ventura Avenue at Miramonte | The manager of a fast-food place | Visor, short-sleeved shirt, name tag, fights with a spatula and a drink tray. A made-up restaurant, no real brand. |
| Ventura Avenue at Oakview | Two Oakview girls | A doubles fight. The joke is a local mixtape's Buffalo Girls bit, with two Oakview girls going around the outside. The song is a joke reference only and is not used in the game's audio. |

- Only the Broker is needed for version one. The other three bosses come with their streets in phase 11.
- The bosses are archetypes, not likenesses of real people.
- The Broker stays on Ojai Avenue, as Bobby decided. Until he says otherwise, the levels play in the order listed, Ojai Avenue first, and the build starts there too.

## Volunteer special

Each player gets one special per life. Pressing the special button pauses the fight, a patrol car rolls in from the left, and a very old volunteer officer leans out and sets off a burst of road flares that knocks down every enemy on screen. Bosses take a fixed share of damage instead of being knocked out. There are no pickups that add more.

- The officer is a very old volunteer, an archetype and not a real person. The car is an Ojai Volunteers in Policing patrol car. The Ojai Police use that program ([Ventura County Sheriff](https://venturasheriff.org/divisions/patrol-services/ojai)).
- The Ojai VIP car's livery is not confirmed. Nearby programs use white vehicles with lettering on the doors ([Fillmore](https://local.nixle.com/alert/6234711/), [Ventura](https://venturabreeze.com/?p=14883)). The agents check photos of Ojai's own car before drawing it, and a Street View frame may show one. If they can't find one, they queue the best guess for Bobby.
- The officer, car, flare effect and sound are all original and made in phases 6 and 7c.
- If the special can't be made to work in the web build, the default is to cut it from version one and say so in `QUEUE.md`.

## 16-bit LoRA shortlist (Krea 2)

LoRAs trained on Krea 2 RAW apply on Turbo ([ComfyUI](https://blog.comfy.org/p/krea-2-open-source-models-are-now)). LoRAs for SDXL or FLUX won't load on Krea 2, so those are out. Licenses on the pages below are not stated, so the agents record each one before use.

| ID | LoRA | What it does | Source |
| --- | --- | --- | --- |
| L1 | Pixel Art 16-Bit Style (5x5 Grid) | Crisp 16-bit look on a consistent 5x5 pixel grid, about 204 px effective at 1024. Trigger `pixelart`. Works on characters and environments. | [CivArchive](https://civarchive.com/models/2890305), [CivitAI](https://civitai.com/models/2890305) |
| L2 | QPixel V2 | A more vivid pixel sub-style. No trigger. Strength 0.5 to 1.4. The author notes Krea 2 is already strong at pixel art. | [CivitAI](https://civitai.com/models/2588769/qpixel) |
| L3 | Sint Pixel | Locked 8 px grid, sprites, props, tiles. Leans chibi and does one frame at a time. Candidate for the fighters, not the plates. | [CivitAI](https://civitai.com/models/3050706) |
| L4 | PIXELATE 1991 | Style LoRA mixing illustration and pixel art. Not read in detail. | [CivitAI](https://civitai.com/models/3044358) |

Starting guess for the bake-off: L1 for plates, L3 for sprites, L2 as the alternative. Krea 2 Turbo with no LoRA also runs in the bake-off, as the baseline and as the fallback if no LoRA can be downloaded. L1 also downloads from CivArchive, which may avoid the CivitAI login.

## Game flow (minimum)

The flow is the short, ordinary one for a browser brawler, built mostly from OpenBOR's native screens. All art and text on these screens is original, in the game's own look, and no screen copies another game's layout.

| Screen | Minimal version | OpenBOR mechanism |
| --- | --- | --- |
| Splash | One card with the title and a one-line joke | `data/scenes/` scene files ([module layout](https://chronocrash.com/openbor/wiki/index.php/OpenBOR_Overview)) |
| Title | Title art, Start only | Native title and menu, configured by `menu.txt`. Phase 7b checks how far the menu can be trimmed. |
| Mode select | None. Single mode, no options screen | One level set in `levels.txt` |
| Fighter select | Sterling and Juniper, picked with left and right | Native select screen, left and right cycle characters ([wiki](https://chronocrash.com/obor/wiki/?p=121)) |
| Street card | A short card before each level with the street name | Scene entries between levels in `levels.txt` |
| Stage clear | Native stage complete screen | Native |
| Boss | Already in the level phase | Level files |
| Game over | Native game over, returns to title | Native, plus `gotomainmenu` if needed ([thread](https://mail.chronocrash.com/forum/goto/post?id=104404)) |
| High scores | None | None |
| Ending | One short card after the last boss, such as the tourists driving back to LA | Scene file at the end of the level set |
| Controls hint | One card on the title or select screen, since this plays in a browser and players won't know the keys | Scene or title art |

The agents confirm the keyboard bindings in the web build and put them on the controls card.

## Instagram notes

- Sizes come from third-party guides ([Hootsuite](https://blog.hootsuite.com/instagram-video-size/), [Influencer Marketing Hub](https://influencermarketinghub.com/instagram-video-size/)). No official spec page was read.
- AI label: Meta requires a label on photorealistic video or realistic audio made with AI ([Meta](https://www.meta.com/en-gb/help/artificial-intelligence/1783222608822690/)). A December 2, 2026 change extends this to realistic images, and clearly stylized content such as cartoons is exempt ([Digital Trends](https://www.digitaltrends.com/social-media/instagram-unlabeled-ai-posts-recommendations/), [Digg](https://digg.com/ai/jmljy73f)). Pixel-art game footage is stylized, so a label looks unlikely to be required, but the "Label as made with AI" option exists ([Instagram help](https://help.instagram.com/761121959519495)). Bobby decides at upload. The Krea 2 license asks for disclosure where a platform requires it.
- Audio: Instagram can mute a Reel whose audio matches licensed music ([Instagram help](https://help.instagram.com/iphone-app/329208821595430)). An original soundtrack is unlikely to match anything, but phase 9 still makes a muted cut in case it does.

## Checkpoints for Bobby

| Checkpoint | When | What he sees |
| --- | --- | --- |
| 1 | After Ojai Avenue plates (phase 5) | The panels and a composite view |
| 2 | After player, enemy, boss and volunteer sprites (phase 6) | Idle, walk and attack frames for Sterling and Juniper, each enemy type, the Broker, and the volunteer officer and car |
| 3 | After first playable level (phase 7) | The level running in the browser |
| Final | After phase 10 | The finished game and social files |

## Review against best practices

| Practice | Covered | Gap |
| --- | --- | --- |
| Initializer plus incremental sessions, progress file, git | Rules 1, 3, 4 | None |
| JSON feature list, only `passes` editable | Rule 2 | None |
| Give the agent a check it can run | Check column per phase | Art quality is subjective, so measurable checks (size, palette, seams) gate first and the look goes to the verifier and checkpoints |
| Independent verification | Rule 7 | None |
| One feature at a time | Rule 4 | None |
| Fresh context over compaction | Rule 6 | None |
| Human in the loop for judgment | Checkpoints and `QUEUE.md` | None. The queue is a vault note with a digest at most once an hour in daylight. |
| Stop runaway work | Rules 10 to 14 | None. Attempt cap, usage cap at half the remaining weekly allowance, and plan-limit handling. |
| A loop that starts sessions and stops safely | Runner paragraph | On paper until phase 0 runs it, especially reading usage headless |

## Open items for Bobby

- Mark keepers on the outfit board ([[Projects/Open Streets of Rage/Outfit Board|Outfit Board]])
- Optional, before launch: download L2 to L4 from CivitAI into `~/models/krea-2`, next to `krea2_darkbrush`, since the agents may not be able to sign in there. The bake-off runs without them if not.
- Install the ntfy phone app and subscribe to the topic the runner prints at first launch, so the digests reach you.
- When phase 0 prints the launch steps, start `run.sh` in tmux.
- Before launch: start the run in bypass-permissions mode as described under Phases, accepting the warning dialog once in an interactive session.

## Known risks

- The community web port ships prebuilt without source in its repo. The same author describes a Docker source build in a [forum thread](https://www.chronocrash.com/forum/threads/i-managed-to-make-a-wasm-port-of-openbor.7176/). Phase 1 should check whether a source build is available.
- The newest OpenBOR build (7735) needs a login to download, so unattended agents use 7533.
- One forum user reported script and scroll-speed differences in the web build ([thread](https://www.chronocrash.com/forum/threads/openbor-wasm-build-github-with-super-doginals-game.7393/)). Phase 1 catches this early.
- Automated Street View capture in a browser may be brittle. Failures go to `QUEUE.md` after 3 attempts.
- Originality: an agent that reaches for another game's sprites, stage art, music or name breaks the Originality decision. The verifier checks each phase's output against it, and anything doubtful goes to `QUEUE.md` instead of into the build.
- Studio capacity (from [[Runbook - Studio Workstation]]): Krea 2 at 1024 px took about 12.7 s per step, so about 100 s an image at 8 steps, and its weights take about 36 GB of the 64 GB. The Hermes llama-swap model can share that memory and cause swapping, so unload it before a generation batch (`/unload` on `127.0.0.1:8080`, which needs its bearer token from the runbook's step 7; don't print it) or start ComfyUI with `--cache-none`. The private ComfyUI on 8189 is not used here. Tile counts in phase 5 should be planned with these timings.
- Krea 2 license, read from the [primary text](https://www.krea.ai/krea-2-licensing): you own your outputs, and commercial use is allowed under $1M annual revenue. Deployments must have reasonable content filtering, and AI use must be disclosed where a platform requires it, which matters for the social post. This is a summary of the license, not legal advice.
