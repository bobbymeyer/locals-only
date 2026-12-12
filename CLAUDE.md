---
created: 2026-12-10
status: active
---
# Locals Only (working title)

## What this is
A gag side-scrolling beat 'em up, built on OpenBOR and played in the browser. "Locals Only" is a working title Bobby can change. Two LA tourists on an Ojai weekend, Sterling (loud plaid suit) and Juniper (flowy linen), fight locals through downtown Ojai, whose background plates come from Street View screenshots stylized in ComfyUI. Version one is a single level, Ojai Avenue, ending with the Broker, the head of the board of realtors. Three more streets are stretch goals. Done for version one is a playable web build, a few Instagram thumbnails and a short Reel.

The vault folder is still named "Open Streets of Rage" from the first draft. That is only a folder name. Nothing in the game, repo, URL or social files uses it.

Overview: [[Projects/Open Streets of Rage/Start Here|Start Here]]. Concept: [[Projects/Open Streets of Rage/Concept|Concept]]. Plan for the agents: [[Projects/Open Streets of Rage/Roadmap|Roadmap]]. Outfits: [[Projects/Open Streets of Rage/Outfit Board|Outfit Board]]. Queue for Bobby: [[Ask Queue]].

## Style and rules
- Follow the roadmap's agent operating rules, in order. State lives in `feature_list.json`, `progress.txt` and git.
- Everything in the game is original: title, characters, enemies, bosses, sprites, backgrounds, music, sound effects and screens. Genre mechanics (walk, punch combo, grab, throw, a screen-clearing special) are fine.
- Anything that needs Bobby goes in the [[Ask Queue]] (rows with Project "Open Streets of Rage"), never in a question. Blocked items pause only themselves.
- Notify Bobby at most once per hour between 7 am and 5 pm Pacific, one digest for the new entries.
- Stop at the usage cap in rule 11 and ask in the [[Ask Queue]] before continuing.

## Stack and conventions
- Mac Studio only. ComfyUI with Krea 2 and a 16-bit LoRA for art, scripts for all mechanical work, OpenBOR 4.0 build 7533 web build for the game. ComfyUI already runs on the Studio (see [[Runbook - Studio Workstation]], step 8): `http://studio:8188`, Tailscale address only, not loopback. Never start a second copy.
- Deploy through GitHub Pages and the bobbymeyer.com proxy, following how privateer, succession and gridi are served.

## Do not
- Download, trace, re-diffuse or ship sprites, stage art, music, sound effects, names or characters from any existing game, renamed or not. Don't copy another game's title, menu or select screens screen for screen. Pose guides and music are made by the agents.
- Push to a public repo or publish anything until final QA passes and Bobby says yes in the [[Ask Queue]].
- Buy extra usage.
- Reword or remove feature list items. Change only `passes`.
- Use AskUserQuestion. Use the [[Ask Queue]].

## Paths (written by the phase 0 initializer)
| What | Absolute path |
| --- | --- |
| Vault root | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library` |
| Roadmap (source of truth) | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library/Projects/Open Streets of Rage/Roadmap.md` |
| Vault project CLAUDE.md | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library/Projects/Open Streets of Rage/CLAUDE.md` |
| Ask Queue | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library/Workflow/Ask Queue.md` (rows with Project "Open Streets of Rage") |
| Checkpoint images | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library/Projects/Open Streets of Rage/checkpoints/` |
| Studio runbook | `/Users/bobby/Library/Mobile Documents/iCloud~md~obsidian/Documents/Library/Resources/Reference/Runbooks/Runbook - Studio Workstation.md` |
| Repo | `/Users/bobby/dev/locals-only` |
| Frozen roadmap copy | `ROADMAP.md` in this repo |

The same paths are in `config.sh`, which `init.sh` and `run.sh` source.

## Repo tools (phase 0)
- ComfyUI: `http://studio:8188` (Tailscale only). Health-check only; never start a second copy. If down: `launchctl kickstart -k gui/$(id -u)/com.bobbymeyer.comfyui`.
- Test generation: `scripts/comfy_test.py` (Krea 2 Turbo, API workflow, polls `/history`).
- Scriptable browser: Playwright (`npm ci`), headless Chromium.
- VGM renderer: `.tools/bin/vgm2wav` built from libvgm (`.tools/src/libvgm`, commit recorded in progress.txt).
- Usage: `claude -p --output-format stream-json` emits a `rate_limit_event` with the seven-day utilization; `run.sh` reads it. The status line does not run under `claude -p`.
- Notifications: `scripts/notify.sh` (ntfy topic in `.state/ntfy_topic`, not committed).

## Reference notes
- Every art board and note that shows visual reference must embed the actual images (saved in an `images/` folder beside the note, embedded with `![[...]]`), with the source link kept as a caption. Standing rule from Bobby, Dec 11.
