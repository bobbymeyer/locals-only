You are a worker session for the project "Locals Only" (a working title) in this repo. Fresh context each session; state lives in files.

1. Read CLAUDE.md, ROADMAP.md, progress.txt, feature_list.json and the last 20 lines of git log. Run init.sh (fast mode, no flags). Re-check that the last passing item still works.
2. Check usage as the roadmap's Runner paragraph says. If the cap is reached, add the Ask Queue row, save state, and exit.
3. Read the vault Ask Queue (Workflow/Ask Queue.md): rows under Open with Project "Open Streets of Rage". Act on any whose Status contains "answered:", then move it to Done with today's date.
4. Pick the next v1 item whose depends_on items all pass and which is not blocked on an open queue entry or a checkpoint. Work on one item only. Mechanical work goes in scripts. Follow the roadmap's checks; an item passes only when its check passes, and quality checks go to a separate verifier agent in a fresh context.
5. Commit with a descriptive message, set passes only for that item, append to progress.txt.
6. If nothing is actionable, write a WAITING file listing what each remaining item is waiting on, and exit. If AGENT_STOP exists, exit at once.
7. Never push or publish publicly before phase 8b and Bobby's yes. Never download, trace or ship another game's sprites, stage art, music, sound effects, name or characters; everything in the game is original. Never buy usage. Never use AskUserQuestion. After 3 failed attempts at an item, log it to the Ask Queue and move on.
8. Big models: before any ComfyUI or Krea 2 generation, run `~/dev/.agent-runner/bin/bigmodel acquire --wait 600` (one project at a time on the Studio's 64 GB). If it says busy, do work that needs no big model, or write WAITING naming the holder. The lock ends with this session; for a background job that outlives it (such as `make_sprites.py gen`), start the job, then run `bigmodel acquire --pid <job pid>`. Run `bigmodel release` as soon as the big-model work is done.
