#!/usr/bin/env python3
"""wo-4: join the arcade panel (assets-src/plates/v7_arcade_only, 1280 px) and the shopping-centre panel
(assets-src/plates_sc, built by make_plates.py with PLATE_OUT/PLATE_PW) into one level panel, requantized to ONE
31-colour palette shared with the bglayer. Writes assets-src/plates/panel.png, bglayer.png, plates.json (joins_x
include the arcade|shopping seam) and assets-src/plates/src_small.png (both sources side by side, for the similarity check).
Usage (final: --pier 1172 --blend 0): .tools/venv/bin/python scripts/join_plates.py [--blend N]"""
import json, sys
import numpy as np
from PIL import Image
D, A, B = "assets-src/plates", "assets-src/plates/v7_arcade_only", "assets-src/plates_sc"
BLEND = int(sys.argv[sys.argv.index("--blend") + 1]) if "--blend" in sys.argv else 0
def load(path, meta):
    im = Image.open(path); pal = np.array(meta["palette"], np.uint8); idx = np.asarray(im)
    return pal[idx].astype(np.float32), idx == 0
ma, mb = json.load(open(f"{A}/plates.json")), json.load(open(f"{B}/plates.json"))
ra, ka = load(f"{A}/panel.png", ma); rb, kb = load(f"{B}/panel.png", mb)
bg_rgb, _ = load(f"{A}/bglayer.png", ma)
sky = np.array([100, 160, 230], np.float32)
ra[ka] = sky; rb[kb] = sky
ra[:, -4:] = ra[:, -5:-4]; ka[:, -4:] = ka[:, -5:-4]   # the sky-key opening leaves the last columns unkeyed
PIER = int(sys.argv[sys.argv.index("--pier") + 1]) if "--pier" in sys.argv else 0   # last clean arcade column; beyond it the old photo ghost is replaced by a plain plaster end wall
if PIER:
    for x in range(PIER, ra.shape[1] - 2):
        ra[:166, x] = ra[:166, PIER - 6]; ka[:166, x] = ka[:166, PIER - 6]
    ra[:166, -3:] = ra[:166, PIER - 6][:, None, :] * 0.72; ka[:166, -3:] = ka[:166, PIER - 6][:, None]   # shaded end edge of the wall
wa = ra.shape[1]; rgb = np.concatenate([ra, rb], 1); key = np.concatenate([ka, kb], 1)
if BLEND:   # optional short cross-fade across the seam (ramps the two panels over BLEND px each side)
    t = (np.arange(2 * BLEND) + 0.5) / (2 * BLEND); lo = wa - BLEND
    for i, w in enumerate(t):
        xa = min(wa - 1, lo + i) if lo + i < wa else wa - 1; xb = lo + i - wa
        pa = ra[:, lo + i] if lo + i < wa else ra[:, -1]; pb = rb[:, xb] if xb >= 0 else rb[:, 0]
        rgb[:, lo + i] = pa * (1 - w) + pb * w
        key[:, lo + i] = (ka[:, min(lo + i, wa - 1)] & kb[:, max(xb, 0)])   # sky only where both sides are sky
H = rgb.shape[0]; W = rgb.shape[1]
both = Image.new("RGB", (W + bg_rgb.shape[1], H)); both.paste(Image.fromarray(rgb.astype(np.uint8)), (0, 0)); both.paste(Image.fromarray(bg_rgb.astype(np.uint8)), (W, 0))
q = both.quantize(colors=31, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
pal = np.array(q.getpalette()[:93]).reshape(31, 3); full = np.vstack([[255, 0, 255], pal]).astype(np.uint8)
def idx(a):
    out = np.empty(a.shape[:2], np.uint8)
    for y0 in range(0, a.shape[0], 40):
        c = a[y0:y0 + 40, :, None, :].astype(int); out[y0:y0 + 40] = (np.abs(c - full[None, None, 1:, :]).sum(-1).argmin(-1) + 1)
    return out
pi, bi = idx(rgb), idx(bg_rgb); pi[key] = 0
def save(a, n):
    im = Image.fromarray(a, "P"); im.putpalette(full.flatten().tolist() + [0] * (768 - 96)); im.save(f"{D}/{n}", transparency=0)
save(pi, "panel.png"); save(bi, "bglayer.png")
src = Image.new("RGB", (W, H)); src.paste(Image.open(f"{A}/src_small.png").convert("RGB"), (0, 0)); src.paste(Image.open(f"{B}/src_small.png").convert("RGB"), (wa, 0)); src.save(f"{D}/src_small.png")
joins = list(ma["joins_x"]) + [wa] + [x + wa for x in mb["joins_x"]]
meta = dict(ma); meta.update({"palette": full.tolist(), "joins_x": joins, "panel": [W, H], "arcade_panel_px": wa, "shopping_panel_px": W - wa})
json.dump(meta, open(f"{D}/plates.json", "w"), indent=1); print("joined", W, "x", H, "joins", joins)
