#!/usr/bin/env python3
"""Phase 0b check: every animation v1 needs has a strip with a noted frame count, strip width
matches count x frame width, every frame has a non-empty silhouette that fits inside the frame,
and assets-src/LICENSES.md records every outside asset (none, from no game)."""
import json, os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(R, "assets-src", "poseguides")
m = json.load(open(os.path.join(G, "manifest.json")))
need = {
 "fighter": "idle walk punch1 punch2 punch3 jump grab throw hurt knockdown special",
 "surfer": "idle walk attack shout hurt knockdown grab", "runner": "idle walk attack hurt knockdown grab",
 "rancher": "idle walk attack hurt knockdown grab",
 "broker": "idle walk sign_swing charge call_in hurt knockdown", "officer": "idle flare car"}
bad = []
for rig, names in need.items():
    for a in names.split():
        n = m.get(rig, {}).get("anims", {}).get(a)
        if not n: bad.append(f"{rig}/{a}: no frame count"); continue
        w, h = m[rig].get("anim_frames", {}).get(a, m[rig]["frame"])
        im = Image.open(os.path.join(G, rig, a + "_mask.png")).convert("L")
        if im.size != (w * n, h): bad.append(f"{rig}/{a}: size {im.size}")
        for i in range(n):
            bb = im.crop((i*w, 0, (i+1)*w, h)).getbbox()
            if not bb: bad.append(f"{rig}/{a}[{i}] empty")
            elif bb[0] == 0 or bb[2] == w or bb[1] == 0: bad.append(f"{rig}/{a}[{i}] touches edge {bb}")
lic = open(os.path.join(R, "assets-src", "LICENSES.md")).read()
if "No outside assets" not in lic and "| Source" not in lic: bad.append("LICENSES.md missing record")
print("\n".join(bad) or f"ok: {sum(len(v['anims']) for v in m.values())} strips")
sys.exit(1 if bad else 0)
