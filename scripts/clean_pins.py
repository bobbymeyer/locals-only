#!/usr/bin/env python3
"""Remove Google Maps POI pins (blue/orange discs with a white halo) from a Street View strip by detecting the
saturated disc, growing a circle around it, and diffusing the surrounding pixels in.
Usage: clean_pins.py <in.png> <out.png> [--radius 34]"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def main():
    src, out = sys.argv[1], sys.argv[2]
    R = int(sys.argv[sys.argv.index("--radius") + 1]) if "--radius" in sys.argv else 34
    a = np.asarray(Image.open(src).convert("RGB"), np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = (b > 170) & (b > r + 70) & (b > g + 30) & (r < 130)
    orange = (r > 150) & (r > b + 80) & (g > 70) & (g < 170) & (g < r - 40)
    teal = (g > 130) & (b > 130) & (r < 110) & (abs(g - b) < 50)   # wo-4: teal landmark pins
    lab, n = ndi.label(ndi.binary_closing(blue | orange | teal, iterations=3))
    mask = np.zeros(blue.shape, bool); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; found = 0
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) < 150 or np.ptp(ys) > 50 or np.ptp(xs) > 50: continue
        cy, cx = ys.mean(), xs.mean(); mask |= (yy - cy) ** 2 + (xx - cx) ** 2 < R * R; found += 1
    fill = a.copy(); known = ~mask
    for sig in (6, 12, 24):   # normalized Gaussian fill, widening until every masked pixel has support
        k = known.astype(np.float32); w = ndi.gaussian_filter(k, sig)
        s_ = ndi.gaussian_filter(np.where(known[..., None], fill, 0), (sig, sig, 0))
        upd = mask & ~known & (w > 0.05); fill[upd] = s_[upd] / w[upd][:, None]; known = known | upd
    Image.fromarray(fill.astype(np.uint8)).save(out); print("pins removed", found)

if __name__ == "__main__": main()
