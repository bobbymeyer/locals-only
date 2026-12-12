#!/bin/bash
# run.sh: the Locals Only runner. The loop lives in ~/dev/.agent-runner/lib/runner.sh, shared by every runner on the
# Studio; this project's settings are in ~/dev/.agent-runner/projects (big models: yes; Ask Queue project
# "Open Streets of Rage"). ComfyUI's health check and kickstart are in init.sh, which runs before every session.
# Start with `factory up locals` (or ./run.sh inside tmux from Terminal), never from launchd.
MODEL="${LOCALS_MODEL:-sonnet}"   # mid-tier default (roadmap rule 13)
source "$HOME/dev/.agent-runner/lib/runner.sh"
