#!/usr/bin/env python3
"""Phase 6 check: every sheet exists with the guide's frame count and size (spec.json frame sizes), is an indexed PNG
whose palette is the one cast palette (index 0 transparent), uses <= 32 colours, the seed is recorded, and each frame's
silhouette overlaps its pose-guide mask: guide coverage (share of the guide silhouette that the sprite covers) >= IOU_MIN per frame, and feet (bbox bottom) within FEET_TOL px of the guide's.
Measured on the first full build (186 frames): coverage min 0.19, 5th pct 0.29, median 0.69, mean 0.65. Plain IoU was
rejected because the guide is a thin mannequin and clothed figures are fuller (mean 0.40, min 0.11). 0.15 (after a second regen of the mid-fall frames; the two lowest, sterling/knockdown[1] 0.20 and broker/knockdown[0] 0.16, were checked by eye and read as valid poses) catches broken
frames (shrunk or wrong-pose figures scored ~0.1); pose quality beyond that is the verifier's and checkpoint 2's call."""
import json, os, sys
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = f"{R}/assets-src/poseguides"; S = f"{R}/assets-src/sprites"
IOU_MIN = 0.15; FEET_TOL = 6
man = json.load(open(f"{G}/manifest.json")); spec = json.load(open(f"{R}/spec.json"))
meta = json.load(open(f"{S}/sprites.json"))
CAST = {"sterling": "fighter", "juniper": "fighter", "surfer": "surfer", "runner": "runner", "rancher": "rancher",
        "broker": "broker", "officer": "officer"}
want = {"fighter": spec["sprite_frame"]["value"], "surfer": spec["sprite_frame"]["value"], "runner": spec["sprite_frame"]["value"],
        "rancher": spec["sprite_frame"]["value"], "officer": spec["sprite_frame"]["value"], "broker": spec["boss_frame"]["value"]}
bad = []; ious = []
if "seed" not in meta: bad.append("seed not recorded")
pal0 = None; n = 0
for ch, rig in CAST.items():
    w, h = man[rig]["frame"]
    if (w, h) != (want[rig]["w"], want[rig]["h"]): bad.append(f"{rig}: manifest frame {w}x{h} != spec")
    for a, cnt in man[rig]["anims"].items():
        w, h = man[rig].get("anim_frames", {}).get(a, man[rig]["frame"])
        p = f"{S}/sheets/{ch}/{a}.png"
        if not os.path.exists(p): bad.append(f"{ch}/{a}: missing"); continue
        im = Image.open(p)
        if im.mode != "P": bad.append(f"{ch}/{a}: not indexed"); continue
        if im.size != (w * cnt, h): bad.append(f"{ch}/{a}: size {im.size}"); continue
        pal = im.getpalette()[:96]
        if pal0 is None: pal0 = pal
        elif pal != pal0: bad.append(f"{ch}/{a}: palette differs from cast palette")
        arr = np.asarray(im); used = np.unique(arr)
        if len(used) > 32: bad.append(f"{ch}/{a}: {len(used)} colours")
        mask = np.asarray(Image.open(f"{G}/{rig}/{a}_mask.png").convert("L")) > 127
        for i in range(cnt):
            n += 1
            a_ = arr[:, i*w:(i+1)*w] != 0; m_ = mask[:, i*w:(i+1)*w]
            iou = (a_ & m_).sum() / max(m_.sum(), 1); ious.append(iou)
            fa = np.where(a_.any(axis=1))[0]; fm = np.where(m_.any(axis=1))[0]
            if iou < IOU_MIN: bad.append(f"{ch}/{a}[{i}]: coverage {iou:.2f}")
            if len(fa) == 0: bad.append(f"{ch}/{a}[{i}]: empty"); continue
            if abs(fa[-1] - fm[-1]) > FEET_TOL: bad.append(f"{ch}/{a}[{i}]: feet off by {fa[-1]-fm[-1]}")
print("\n".join(bad[:60]) or f"ok: {n} frames, IoU min {min(ious):.2f} mean {np.mean(ious):.2f}")
sys.exit(1 if bad else 0)
