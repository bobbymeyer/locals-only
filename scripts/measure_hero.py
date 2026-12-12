#!/usr/bin/env python3
"""Find Sterling in the driver's screenshots by his own sprite colours (exact matches). Usage: measure_hero.py <prefix>"""
import sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
pre = sys.argv[1]
sp = Image.open(ROOT / "module/data/chars/sterling/idle0.gif").convert("RGBA")
SPR = {p[:3] for p in sp.getdata() if p[3]}
ENV = {(90, 160, 220), (120, 190, 240), (120, 100, 80), (70, 70, 80), (255, 255, 255), (255, 140, 0), (30, 30, 30), (0, 0, 0)}   # sky, wall, floor, window, boss, text
KEY = SPR - ENV
for n in ("1-start", "2-right", "3-up", "4-down"):
    im = Image.open(f"{pre}-{n}.png").convert("RGB"); px = im.load()
    xs, ys = [], []
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y] in KEY and y > 150:   # below the HUD
                xs.append(x); ys.append(y)
    print(n, "hero bbox", (min(xs), min(ys), max(xs), max(ys)) if xs else None, "size", im.size)
