#!/usr/bin/env python3
"""Find the magenta placeholder hero in the driver's screenshots. Usage: measure_hero.py <prefix>"""
import sys
from PIL import Image
pre = sys.argv[1]
for n in ("1-start", "2-right", "3-up", "4-down"):
    im = Image.open(f"{pre}-{n}.png").convert("RGB"); px = im.load()
    xs, ys = [], []
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y] == (255, 0, 255):
                xs.append(x); ys.append(y)
    print(n, "hero bbox", (min(xs), min(ys), max(xs), max(ys)) if xs else None, "size", im.size)
