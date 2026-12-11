#!/bin/bash
# Phase 8 check: (1) the workflow's build step runs locally and the output serves under /locals-only/ with exact-case lookup,
# (2) the blog repo's local branch `locals-only` (unpushed) builds. The project-list entry is its own last commit: the blog refuses
# private repos, so that commit builds only once the repo is public (phase 8b); the check builds the branch without it.
set -e
cd "$(dirname "$0")/.."
grep -q 'scripts/ci_build.sh' .github/workflows/pages.yml
PYTHON=.tools/venv/bin/python scripts/ci_build.sh >/dev/null
node scripts/check_deploy.mjs
BLOG="$HOME/dev/bobbymeyerdotcom-locals-only"
[ "$(git -C "$BLOG" branch --show-current)" = locals-only ]
git -C "$BLOG" ls-remote --exit-code --heads origin locals-only >/dev/null 2>&1 && { echo "blog branch is pushed; it must stay local until 8b"; exit 1; } || true
T=$(mktemp -d); git -C "$BLOG" worktree list >/dev/null
git -C "$BLOG" archive HEAD~1 | tar -x -C "$T"; ln -s "$HOME/dev/bobbymeyerdotcom/node_modules" "$T/node_modules"
(cd "$T" && GITHUB_TOKEN=$(gh auth token) npm run build >/dev/null 2>&1) && test -f "$T/dist/posts/locals-only/splash.svg" && grep -q 'locals-only' "$T/netlify.toml"
rm -rf "$T"
echo "check_deploy.sh: PASS (workflow build, case-sensitive serve under /locals-only/, blog branch builds)"
