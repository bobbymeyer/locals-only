#!/bin/bash
# The release build, exactly as the Pages workflow runs it. PYTHON overrides the interpreter (locally: .tools/venv/bin/python, which has Pillow).
set -e
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" scripts/build_web.py
test -f build/web/index.html
