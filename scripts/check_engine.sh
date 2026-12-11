#!/bin/bash
# Phase 1 check: both builds load with a clean console, scripted keys move the hero (debug build, which skips select), debug build starts at the boss.
set -e
cd "$(dirname "$0")/.."
PY=.tools/venv/bin/python
$PY scripts/build_web.py >/dev/null; $PY scripts/build_web.py --debug >/dev/null
# Release build has the real flow (select screen, street card); scripts/check_flow.mjs walks it. Here: loads clean only.
KEYS=Enter node scripts/drive.mjs build/web checks/spike
KEYS=Enter,Enter,Enter,Enter node scripts/drive.mjs build/web-debug checks/spike-debug
$PY - <<'P'
import subprocess, re
def bbox(pre, n):
    out = subprocess.run([".tools/venv/bin/python", "scripts/measure_hero.py", pre], capture_output=True, text=True).stdout
    for l in out.splitlines():
        if l.startswith(n + " "):
            m = re.search(r"\((\d+), (\d+), (\d+), (\d+)\)", l)
            return tuple(map(int, m.groups())) if m else None
for pre in ("checks/spike-debug",):
    s, r, u, d = (bbox(pre, n) for n in ("1-start", "2-right", "3-up", "4-down"))
    assert s and r and u and d, f"{pre}: hero not found"
    assert r[0] > s[0] + 60, f"{pre}: hero did not move right {s} -> {r}"
    assert u[1] < r[1] - 60, f"{pre}: hero did not move up {r} -> {u}"
    assert d[1] > u[1] + 60, f"{pre}: hero did not move down {u} -> {d}"
    print(pre, "hero moves right/up/down: ok")
from PIL import Image
im = Image.open("checks/spike-debug-1-start.png").convert("RGB")
assert any(im.getpixel((x, y)) == (255, 140, 0) for x in range(0, im.width, 8) for y in range(0, im.height, 8)), "debug: boss not on screen at start"
print("debug build starts with the boss on screen: ok")
P
echo "check_engine: PASS"
