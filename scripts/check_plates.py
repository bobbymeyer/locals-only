#!/usr/bin/env python3
"""Phase 5 check: panel and bglayer are indexed PNGs of the spec size, share one palette of at most 32 colours,
and the column-to-column colour step at every tile join stays within a threshold calibrated on the stitched
sample (the 95th percentile of ordinary column steps in the panel, times 1.5). Exit 1 on any failure."""
import json, sys
import numpy as np
from PIL import Image
D = "assets-src/plates"; spec = json.load(open("spec.json")); meta = json.load(open(f"{D}/plates.json"))
errs = []; W, H = spec["screen"]["value"]["w"], spec["screen"]["value"]["h"]
pal = np.array(meta["palette"])
for name, w in (("panel", None), ("bglayer", None)):
    im = Image.open(f"{D}/{name}.png")
    if im.mode != "P": errs.append(f"{name} is {im.mode}, not indexed")
    if im.height != H: errs.append(f"{name} height {im.height} != {H}")
    if name == "panel" and (im.width % W or im.width != spec["level_length"]["value"]["panel_width_px"]): errs.append(f"panel width {im.width}")
    a = np.asarray(im); used = np.unique(a)
    if len(used) > spec["palette"]["value"]["colors_per_level"]: errs.append(f"{name} uses {len(used)} indices")
    if im.getpalette()[:96] != [int(v) for v in pal.flatten()]: errs.append(f"{name} palette differs from plates.json")
rgb = pal[np.asarray(Image.open(f"{D}/panel.png"))].astype(float)
step = np.abs(rgb[:, 1:] - rgb[:, :-1]).mean(axis=(0, 2)); thr = np.percentile(step, 95) * 1.5
for x in meta["joins_x"]:
    s = step[x - 3:x + 3].max()
    print(f"join x={x}: step {s:.1f} (threshold {thr:.1f})")
    if s > thr: errs.append(f"tile join at x={x}: step {s:.1f} > {thr:.1f}")
print("FAIL: " + "; ".join(errs) if errs else "plates check ok"); sys.exit(1 if errs else 0)
