#!/usr/bin/env python3
"""wo-1: per-frame identity consistency for a fighter. Usage: check_consistency.py [char=sterling]
For every frame, mean colour of the head band (top 18% of the silhouette) and of the torso band (next 35%)
is compared with the median over all upright frames; standing height and head-band hue spread are bounded.
Legs band (60-92% of height) must be dark jeans, not bleached white (luminance and fill bounded).
Lying frames (knockdown 2/3) and the crouch frame are skipped."""
import sys, numpy as np
from PIL import Image
import json, os
_a = [x for x in sys.argv[1:] if not x.startswith("-")]; ch = _a[0] if _a else "sterling"
D = f"assets-src/sprites/sheets/{ch}"
man = json.load(open("assets-src/poseguides/manifest.json")) if os.path.exists("assets-src/poseguides/manifest.json") else None
rows = []
for f in sorted(os.listdir(D)):
    im = np.asarray(Image.open(f"{D}/{f}").convert("RGBA")).astype(float)
    a = f[:-4]; h = im.shape[0]
    # frame width = height-based guess: split on empty columns
    cols = (im[..., 3] > 0).any(0); xs = []; s = None
    for x, c in enumerate(list(cols) + [False]):
        if c and s is None: s = x
        if not c and s is not None: xs.append((s, x)); s = None
    # merge close runs (limbs) by the known strip layout: frames are equal width
    n = len(xs); W = im.shape[1]
    for i, (x0, x1) in enumerate(xs):
        sub = im[:, x0:x1]; m = sub[..., 3] > 0; yy, xx = np.where(m)
        if len(yy) < 50: continue
        H = yy.max() - yy.min() + 1; Wd = xx.max() - xx.min() + 1
        if Wd > 1.5 * H or (a == "knockdown" and i >= 1): continue
        top = yy.min(); hb = m.copy(); hb[:top + int(.18 * H)][:] = hb[:top + int(.18 * H)]; hb[top + int(.18 * H):] = False
        tb = m.copy(); tb[:top + int(.18 * H)] = False; tb[top + int(.53 * H):] = False
        lb = m.copy(); lb[:top + int(.6 * H)] = False; lb[top + int(.92 * H):] = False
        legs = sub[lb][:, :3]; lum = float(legs.mean()) if len(legs) else 255.; fill = lb.sum() / max(1, (Wd * int(.32 * H)))
        hp = sub[hb][:, :3]; bleach = float(((hp.min(1) > 185) & ((hp.max(1) - hp.min(1)) < 45)).mean()) if len(hp) else 0.
        rows.append((a, i, H, sub[hb][:, :3].mean(0), sub[tb][:, :3].mean(0), lum, fill, bleach))
heads = np.array([r[3] for r in rows]); torsos = np.array([r[4] for r in rows])
mh, mt = np.median(heads, 0), np.median(torsos, 0)
dh = np.linalg.norm(heads - mh, axis=1); dt = np.linalg.norm(torsos - mt, axis=1)
standing = [r[2] for r in rows if r[0] in ("idle", "walk")]
spread = (max(standing) - min(standing)) / np.median(standing)
print(f"{ch}: {len(rows)} frames, head dev max {dh.max():.1f} mean {dh.mean():.1f}, torso dev max {dt.max():.1f} mean {dt.mean():.1f}, standing height spread {spread:.2f}")
if '-v' in sys.argv:
    for r, d in zip(rows, dh): print(r[0], r[1], 'head %.0f' % d, 'leg lum %.0f fill %.2f bleach %.2f' % (r[5], r[6], r[7]))
HEAD_DEV = float(os.environ.get('HEAD_DEV', 45)); LEG_LUM = float(os.environ.get('LEG_LUM', 170)); LEG_FILL = float(os.environ.get('LEG_FILL', 0.12)); FACE_BLEACH = float(os.environ.get('FACE_BLEACH', 0.06))   # face guard (wo-1)
bad = [(r[0], r[1]) for r, a, b in zip(rows, dh, dt) if a > HEAD_DEV or b > 70 or r[5] > LEG_LUM or r[6] < LEG_FILL or r[7] > FACE_BLEACH]
if bad or spread > 0.12: print("FAIL", bad, spread); sys.exit(1)
print("ok")
