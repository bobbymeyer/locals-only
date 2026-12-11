#!/bin/bash
# Phase 7b check: build the release build and the two flow-check variants, walk each in headless Chromium from a fresh load.
set -e
cd "$(dirname "$0")/.."
PY=.tools/venv/bin/python
$PY scripts/build_web.py >/dev/null; $PY scripts/build_web.py --flow win >/dev/null; $PY scripts/build_web.py --flow lose >/dev/null
node scripts/check_flow.mjs release build/web
node scripts/check_flow.mjs win build/web-flow-win
node scripts/check_flow.mjs lose build/web-flow-lose
echo "check_flow: PASS"
