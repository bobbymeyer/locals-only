#!/usr/bin/env python3
"""wo-4: build the plate source from the north-side (real arcade) capture. Joins the stitched bell-tower/gate
section and the arcade section (both front-on, cleaned of Maps pins) into one 720-high strip with a short cross-fade.
Usage: compose_tower_arcade.py <tower.png> <arcade.png> <out.png> [--tower-w 1450] [--arcade-x0 450] [--arcade-w 1700]"""
import sys, subprocess
import numpy as np
from PIL import Image
def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
def clean(p):
    o = p.replace(".png", "-clean.png"); subprocess.run([sys.executable, "scripts/clean_pins.py", p, o], check=True); return Image.open(o).convert("RGB")
def main():
    t, a, out = sys.argv[1:4]; tw = arg("--tower-w", 1450); ax = arg("--arcade-x0", 450); aw = arg("--arcade-w", 1700); dy = arg("--tower-dy", 35); F = 160
    T = clean(t).crop((0, 0, tw, 720)); A = clean(a).crop((ax, 0, ax + aw, 720))
    asc = arg("--arcade-scale", 1.0)   # arcade was shot closer than the tower; shrink it so both share a scale
    if asc != 1.0:
        A = A.resize((int(aw * asc), int(720 * asc)), Image.LANCZOS); h = A.size[1]; aw = A.size[0]
        ground = arg("--arcade-ground", 560); gy = int(ground * asc); tg = arg("--tower-ground", 500)   # source rows of the kerb
        canvas = Image.new("RGB", (aw, 720)); off = tg - gy; canvas.paste(A, (0, off)); 
        if off > 0: canvas.paste(A.crop((0, 0, aw, 1)).resize((aw, off)), (0, 0))
        if off + h < 720: canvas.paste(A.crop((0, h - 1, aw, h)).resize((aw, 720 - off - h)), (0, off + h))   # extend the road downward
        A = canvas.crop((0, 0, aw, 720))
    ta = np.asarray(T); ta = np.concatenate([np.repeat(ta[:1], dy, 0), ta[:720 - dy]]); T = Image.fromarray(ta)   # align sidewalk back edge with the arcade strip
    W = tw + aw - F; c = np.zeros((720, W, 3), np.float32)
    c[:, :tw] = np.asarray(T, np.float32); ramp = np.linspace(0, 1, F)[None, :, None]
    aa = np.asarray(A, np.float32); c[:, tw:] = aa[:, F:]
    c[:, tw - F:tw] = np.asarray(T, np.float32)[:, tw - F:] * (1 - ramp) + aa[:, :F] * ramp
    pad = arg("--pad", 120); c = np.concatenate([np.repeat(c[:1], pad, 0), c])   # headroom above the roofs, repainted as sky
    Image.fromarray(c.astype(np.uint8)).save(out); print("composed", W, "x", 720 + pad)
main()
