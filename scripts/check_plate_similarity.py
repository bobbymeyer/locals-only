#!/usr/bin/env python3
"""wo-4 check: how closely the stylized plate keeps the structure of its Street View source.
Edge-map overlap: Sobel edges of the source (src_small.png, 1280x240) and of the plate panel (index 0 = sky, painted
with the same gradient as the source for the comparison); score = F1 of edges within a 3 px tolerance, facade rows only
(y 40..168). Also writes checks/plates/side-by-side.png (source above plate). Threshold is calibrated against the
previous stitched plate (v2_stitch, scored against its own source) and set at 1.3x that score.
Invented columns come from plates.json invented_x (written by join_plates.py) and are left out of the score.
Usage: check_plate_similarity.py [--panel P] [--src S] [--threshold T]"""
import json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
D = "assets-src/plates"
def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
def edges(rgb):
    g = rgb.astype(float).mean(-1); g = ndi.gaussian_filter(g, 1.0)
    m = np.hypot(ndi.sobel(g, 0), ndi.sobel(g, 1)); return m > np.percentile(m, 88)
def panel_rgb(path):
    im = Image.open(path); pal = np.array(im.getpalette()[:96]).reshape(32, 3); a = np.asarray(im)
    rgb = pal[a].astype(np.uint8); rgb[a == 0] = (70, 130, 220); return rgb
def score(src, panel, y0=40, y1=168, skip=()):
    s, p = edges(src)[y0:y1], edges(panel)[y0:y1]
    for a, b in skip: s[:, a:b] = False; p[:, a:b] = False   # invented columns (end wall, cross street) have no source
    sd, pd = ndi.binary_dilation(s, iterations=3), ndi.binary_dilation(p, iterations=3)
    rec = (s & pd).sum() / max(s.sum(), 1); prec = (p & sd).sum() / max(p.sum(), 1); return 2 * rec * prec / max(rec + prec, 1e-6)
def main():
    panel = arg("--panel", f"{D}/panel.png"); src = arg("--src", f"{D}/src_small.png")
    p = panel_rgb(panel); s = np.asarray(Image.open(src).convert("RGB")); skip = [tuple(v) for v in json.load(open(f"{D}/plates.json")).get("invented_x", [])]; sc = score(s, p, skip=skip)
    base = None
    try: base = score(np.asarray(Image.open("assets-src/plates/v2_stitch/src_small_old.png").convert("RGB")), panel_rgb(f"{D}/v2_stitch/panel.png"))
    except FileNotFoundError: pass
    thr = arg("--threshold", round(base * 1.3, 3) if base else 0.3)
    import os; os.makedirs("checks/plates", exist_ok=True)
    side = Image.new("RGB", (1280, 480)); side.paste(Image.fromarray(s), (0, 0)); side.paste(Image.fromarray(p), (0, 240)); side.save("checks/plates/side-by-side.png")
    print(f"edge F1 {sc:.3f} excluding invented columns {skip} (previous plate {base if base is None else round(base,3)}, threshold {thr})")
    sys.exit(0 if sc >= thr else 1)
if __name__ == "__main__": main()
