#!/usr/bin/env python3
"""Phase 4: slit-scan stitch with multiband blending. Each frame contributes a vertical slice centred on
the camera axis, as wide as the along-route distance to its neighbours. Low frequencies (sky, light) are
cross-faded over a wide feather after per-row-band exposure matching; high frequencies (edges) over a
narrow one, so seams neither band nor ghost. Window offsets are searched to line up parallax.
Usage: stitch_strip.py <frames_dir> <out.png> [--range-m 20] [--feather-low 240] [--feather-high 16] [--search 30]"""
import json, math, sys
import numpy as np
from PIL import Image, ImageFilter

def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d

def blend(slices, widths, FEA, gains=None):
    """slices: list of HxWx3 float arrays already cut with FEA/2 padding each side."""
    h = FEA // 2; out_w = sum(widths); H = slices[0].shape[0]
    strip = np.zeros((H, out_w, 3), np.float32); wsum = np.zeros((1, out_w, 1), np.float32)
    ramp = (np.arange(FEA, dtype=np.float32) + 0.5) / FEA; x = 0
    for i, sl in enumerate(slices):
        wt = np.ones((1, sl.shape[1], 1), np.float32)
        if i: wt[0, :FEA, 0] = ramp
        if i < len(slices) - 1: wt[0, -FEA:, 0] = 1 - ramp
        xs = x - h; lo = max(0, -xs); hi = min(sl.shape[1], out_w - xs)
        strip[:, xs + lo:xs + hi] += sl[:, lo:hi] * wt[:, lo:hi]; wsum[:, xs + lo:xs + hi] += wt[:, lo:hi]
        x += widths[i]
    return strip / np.maximum(wsum, 1e-6)

def main():
    d, out = sys.argv[1], sys.argv[2]
    rng = arg("--range-m", 20.0); FL = arg("--feather-low", 240); FH = arg("--feather-high", 16); SEARCH = arg("--search", 30)
    m = json.load(open(f"{d}/manifest.json")); fr = m["frames"]
    W = m["route"]["width"]; fov = fr[0]["fov"]
    ppm = W / (2 * rng * math.tan(math.radians(fov / 2)))
    mlat = 111320; mlng = 111320 * math.cos(math.radians(fr[0]["lat"]))
    x0, y0 = fr[0]["lng"] * mlng, fr[0]["lat"] * mlat
    x1, y1 = fr[-1]["lng"] * mlng, fr[-1]["lat"] * mlat
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
    s = [((f["lng"] * mlng - x0) * ux + (f["lat"] * mlat - y0) * uy) for f in fr]
    edges = [s[0] - (s[1] - s[0]) / 2] + [(a + b) / 2 for a, b in zip(s, s[1:])] + [s[-1] + (s[-1] - s[-2]) / 2]
    imgs, lows = [], []
    for f in fr:
        im = Image.open(f"{d}/{f['file']}").convert("RGB")
        imgs.append(np.asarray(im).astype(np.float32))
        lows.append(np.asarray(im.filter(ImageFilter.GaussianBlur(14))).astype(np.float32))
    widths = [max(1, round((edges[i + 1] - edges[i]) * ppm)) for i in range(len(fr))]
    pad = max(FL, FH) // 2; dxs = []; wins = []; prev = None
    for i, img in enumerate(imgs):
        w = widths[i]; a = W // 2 - w // 2
        if a - pad < 0 or a + w + pad > W: sys.exit(f"slice {i} width {w}px + feather exceeds frame; gaps too large")
        if i:
            pa, pw, pim = prev; pb = pim[:, pa + pw - 20:pa + pw + 20].mean(axis=2); best = None
            for t in range(-SEARCH, SEARCH + 1):
                if a + t - pad < 0 or a + t + w + pad > W: continue
                cb = img[:, a + t - 20:a + t + 20].mean(axis=2)
                e = np.abs((cb - cb.mean()) - (pb - pb.mean())).mean()
                if best is None or e < best[0]: best = (e, t)
            a += best[1]
        dxs.append(a - (W // 2 - w // 2)); wins.append(a); prev = (a, w, img)
    # per-row-band exposure: scale each low slice so its left band matches the previous slice's right band
    ghost = []; cumgain = np.ones((len(fr), imgs[0].shape[0], 3), np.float32)
    bands = 12; H = imgs[0].shape[0]
    for i in range(1, len(fr)):
        pa, pw = wins[i - 1], widths[i - 1]; a = wins[i]
        pb = lows[i - 1][:, pa + pw - 30:pa + pw + 30] * cumgain[i - 1][:, None, :]
        cb = lows[i][:, a - 30:a + 30]
        g = np.ones((H, 3), np.float32)
        edges_r = np.linspace(0, H, bands + 1).astype(int); cent = []; vals = []
        for r0, r1 in zip(edges_r, edges_r[1:]):
            cent.append((r0 + r1) / 2); vals.append((pb[r0:r1].mean(axis=(0, 1)) + 1) / (cb[r0:r1].mean(axis=(0, 1)) + 1))
        vals = np.clip(np.array(vals), 0.6, 1.6)
        for c in range(3): g[:, c] = np.interp(np.arange(H), cent, vals[:, c])
        cumgain[i] = g
        ghost.append(float(np.abs(np.asarray(Image.fromarray(np.clip(pb, 0, 255).astype(np.uint8))).mean(axis=2) -
                                  (cb * g[:, None, :]).mean(axis=2)).mean()))
    def cut(arrs, F, gain=False):
        h = F // 2
        return [(arrs[i][:, wins[i] - h:wins[i] + widths[i] + h] * (cumgain[i][:, None, :] if gain else 1)) for i in range(len(arrs))]
    low = blend(cut(lows, FL, True), widths, FL)
    highs = [imgs[i] - lows[i] for i in range(len(imgs))]
    high = blend(cut(highs, FH), widths, FH)
    strip = np.clip(low + high, 0, 255).astype(np.uint8)
    seams = list(np.cumsum(widths)[:-1])
    Image.fromarray(strip).save(out)
    json.dump({"px_per_m": ppm, "range_m": rng, "seams_x": [int(x) for x in seams], "size": list(strip.shape[1::-1]),
               "slice_w": widths, "feather_low": FL, "feather_high": FH, "dx": dxs, "ghost": ghost}, open(out.replace(".png", ".json"), "w"))
    print(f"strip {strip.shape[1]}x{strip.shape[0]} from {len(fr)} slices")

main()
