#!/usr/bin/env python3
"""Phase 3 check: frame count, spacing/overlap and heading consistency in a capture manifest."""
import json, math, sys, os
d = sys.argv[1] if len(sys.argv) > 1 else "assets-src/frames/test-block"
m = json.load(open(f"{d}/manifest.json")); fr = m["frames"]
errs = []
if len(fr) < 8: errs.append(f"only {len(fr)} frames")
if len({f["pano"] for f in fr}) != len(fr): errs.append("duplicate panos")
if len({f["heading"] for f in fr}) != 1: errs.append("heading varies")
for f in fr:
    if not os.path.getsize(f"{d}/{f['file']}") > 20000: errs.append(f"{f['file']} tiny")
mlat = 111320; mlng = 111320 * math.cos(math.radians(fr[0]["lat"]))
gaps = [math.hypot((b["lat"]-a["lat"])*mlat, (b["lng"]-a["lng"])*mlng) for a, b in zip(fr, fr[1:])]
foot = 2 * 20 * math.tan(math.radians(fr[0]["fov"] / 2))   # footprint at 20 m range
for i, g in enumerate(gaps):
    if g > foot / 2: errs.append(f"gap {i}->{i+1} {g:.1f} m exceeds 50% overlap limit {foot/2:.1f} m")
print(f"frames={len(fr)} gaps m min={min(gaps):.1f} max={max(gaps):.1f} footprint={foot:.1f} m")
print("FAIL: " + "; ".join(errs) if errs else "capture check ok"); sys.exit(1 if errs else 0)
