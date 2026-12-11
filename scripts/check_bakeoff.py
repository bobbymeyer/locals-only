#!/usr/bin/env python3
"""Phase 4b check: all 8 bake-off outputs and metrics exist, the ranking doc names a top two, the queue row exists."""
import json, os, subprocess, sys
d = "assets-src/bakeoff"
m = json.load(open(f"{d}/metrics.json"))
need = [f"{c}/{v}" for c in ("plate", "sprite") for v in ("base", "L2_qpixel", "L3_sint", "L4_pixelate")]
bad = [k for k in need if k not in m or not os.path.exists(f"{d}/{k.replace('/', '_')}.png")]
doc = open("docs/bakeoff.md").read()
if bad or "## Ranking" not in doc or "L2" not in doc or "L3" not in doc: print("FAIL", bad); sys.exit(1)
if subprocess.call(["scripts/queue.sh", "has-open", "LoRA choice"]) != 0:
    print("FAIL no open queue row"); sys.exit(1)
print("ok bake-off: 8 outputs, metrics, ranking, queue row")
