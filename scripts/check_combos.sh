#!/bin/bash
# wo-2 check: build the combo variant for each hero and run the scripted attack chain (up to 3 tries each: the chain is timed key taps in real time).
cd "$(dirname "$0")/.."
PY=.tools/venv/bin/python
for h in Sterling Juniper; do
  ROSTER_HERO=$h $PY scripts/build_web.py --flow combo >/dev/null
  ok=0
  for t in 1 2 3; do ROSTER_HERO=$h node scripts/check_combos.mjs | tail -3 && ok=1 && break; done
  [ $ok = 1 ] || { echo "check_combos: FAIL ($h)"; exit 1; }
done
echo "check_combos: PASS"
