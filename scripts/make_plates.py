#!/usr/bin/env python3
"""Phase 5 plate pipeline (Ojai Avenue). Stages (each cached under assets-src/plates/):
  prep    crop + rescale the stitched strip to a 5120x960 source (4x the 1280x240 panel; ground line at y=168*4)
  tiles   img2img each 1024x960 tile (stride 768, 256 overlap) through Krea 2 Turbo + QPixel V2 at one seed
  bg      sky and Topa Topa ridge source drawn by script, stylized the same way (1280x480)
  build   feather-blend tiles, box-down by 4, quantize everything to ONE 32-colour palette (index 0 = transparent),
          key the sky out of the panel, write indexed PNGs + plates.json (tile joins) + palette.json
Usage: .tools/venv/bin/python scripts/make_plates.py [prep|tiles|bg|build|all] [--x0 N]   Never starts ComfyUI."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import bakeoff_lora as B   # reuse the ComfyUI workflow, upload and run helpers

OUT = os.environ.get("PLATE_OUT", "assets-src/plates"); os.makedirs(OUT, exist_ok=True)
STRIP = os.environ.get("PLATE_STRIP", "assets-src/strips/arcade-south.png")   # wo-4: tower-arcade-clean.png
SEED = 20261211; LORA = ("Style/qpixel-v2-krea2.safetensors", 1.0)
FEATHER = 48   # 4x px of cross-fade at each join: wide fades double-expose the facades
G = 4; PW, PH = int(os.environ.get("PLATE_PW", 1280)), 240; TW, STRIDE = 1024, 768   # wo-4: PLATE_PW/PLATE_OUT build the second panel
SCALE = float(os.environ.get("PLATE_SCALE", 0.78)); GROUND_SRC = int(os.environ.get("PLATE_GROUND", 405))          # strip row that becomes the facade base (spec facade_ground_line 168)
PROMPT = ("16-bit side-scrolling beat 'em up background, sunlit small-town Ojai California street, "
          "keep the buildings, trees and layout of the source exactly, flat colors, limited palette, pixel art, no people")
DENOISE = float(os.environ.get("PLATE_DENOISE", 0.42))   # checkpoint 1: 0.62 repainted too loosely, Bobby asked for closer to source
PROMPT = os.environ.get("PLATE_PROMPT", PROMPT)
B.SEED = SEED
def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d

def sky_fix(im):
    """wo-4: the new capture has a grey overcast sky the stylizer keeps grey (and the sky key then misses). Flood the
    low-saturation bright region from the top (rows above 330 only) and paint a blue gradient there."""
    from scipy import ndimage as ndi
    a = np.asarray(im, np.float32); mx = a.max(-1); sat = (mx - a.min(-1)) / np.maximum(mx, 1)
    cand = (sat < 0.2) & (mx > 110); rows = int(os.environ.get("PLATE_SKYROWS", 330)); cand0 = cand.copy(); cand[rows:] = False
    loose = (sat < 0.3) & (mx > 70); loose[rows - 40:] = False
    if not os.environ.get("PLATE_SKYROWS"): loose[:, 1000:] = False
    cand |= loose
    if os.environ.get("PLATE_SKYYELLOW"):   # wo-4: seg2 has a yellow-green glow sky; take bright, warm-or-grey pixels above the skyline
        yl = (mx > 150) & (sat < 0.65) & (a[..., 2] <= a[..., 1] + 25); yl[int(os.environ["PLATE_SKYYELLOW"]):] = False; cand |= yl
    wide = int(os.environ.get("PLATE_SKYWIDE", 0))   # wo-4: sky rows stay low over the arcade roofs, deeper over the tower section
    top = int(os.environ.get("PLATE_SKYTOP", 0))   # headroom rows added above the roofs are always sky
    if top: cand[:top] |= ((sat < 0.25) & (mx > 90))[:top]
    if wide: cand[rows:480, :wide] = cand0[rows:480, :wide]   # dark cloud bank on the left
    lab, _ = ndi.label(ndi.binary_opening(cand, iterations=2)); m = np.isin(lab, np.unique(lab[:3][lab[:3] > 0]))
    t = np.linspace(0, 1, a.shape[0])[:, None, None]
    a[m] = np.broadcast_to(np.array([70, 130, 220]) * (1 - t) + np.array([185, 215, 245]) * t, a.shape)[m]
    return Image.fromarray(a.astype(np.uint8))

def prep():
    if os.environ.get("PLATE_PASS2"):   # wo-4: second pass starts from pass 1's blended 5120x960 output, not the photo strip
        Image.open(f"{OUT}/pass1_base.png").convert("RGB").save(f"{OUT}/src.png"); print("prep pass2 from pass1_base"); return
    x0 = arg("--x0", 3700); s = Image.open(STRIP).convert("RGB")
    if os.environ.get("PLATE_SKYFIX"): s = sky_fix(s)
    top = GROUND_SRC - 168 / SCALE; box = (x0, int(top), x0 + int(PW / SCALE), int(top + PH / SCALE))
    im = s.crop(box).resize((PW * G, PH * G), Image.LANCZOS); im.save(f"{OUT}/src.png")
    Image.open(f"{OUT}/src.png").resize((PW, PH)).save(f"{OUT}/src_small.png"); print("prep", box)

def tile_xs(): return list(range(0, PW * G - TW, STRIDE)) + [PW * G - TW]

def tiles():
    src = Image.open(f"{OUT}/src.png")
    for i, x in enumerate(tile_xs()):
        d = f"{OUT}/tile{i}.png"
        if os.path.exists(d): continue
        name = B.upload(src.crop((x, 0, x + TW, PH * G)), f"plate_tile{i}.png")
        B.run(B.workflow(name, (TW, PH * G), DENOISE, PROMPT, LORA[0], LORA[1])).save(d); print("tile", i, x, flush=True)

FLOOR_Y = 168 * G; FH = PH * G - FLOOR_Y
FLOOR_PROMPT = ("16-bit side-scrolling beat 'em up ground, flat straight horizontal bands in side view: sunlit sidewalk "
                "pavers at the top, a grey curb line, then asphalt street at the bottom, flat colors, limited palette, pixel art, no cars, no people")
def floor_source():
    a = np.zeros((FH, PW * G, 3), np.uint8); rng = np.random.default_rng(3)
    a[:] = (214, 190, 160); a[FH * 5 // 6:] = (110, 110, 120); a[FH * 5 // 6 - 10:FH * 5 // 6] = (170, 165, 160)
    a = np.clip(a.astype(int) + rng.integers(-8, 8, a.shape), 0, 255).astype(np.uint8)
    for x in range(0, PW * G, 256): a[:FH * 5 // 6 - 10, x:x + 3] = (170, 150, 125)
    return Image.fromarray(a)

def floor():
    src = floor_source()
    for i, x in enumerate(tile_xs()):
        d = f"{OUT}/floor{i}.png"
        if os.path.exists(d): continue
        name = B.upload(src.crop((x, 0, x + TW, FH)), f"plate_floor{i}.png")
        B.run(B.workflow(name, (TW, FH), 0.6, FLOOR_PROMPT, LORA[0], LORA[1])).save(d); print("floor", i, flush=True)

def bg_source():
    w, h = 1280, 480; im = Image.new("RGB", (w, h)); px = np.zeros((h, w, 3), np.float32)
    t = np.linspace(0, 1, h)[:, None]; top = np.array([70, 130, 220]); bot = np.array([200, 225, 245])
    px[:] = (top * (1 - t) + bot * t)[:, None, :]; im = Image.fromarray(px.astype(np.uint8))
    d = ImageDraw.Draw(im); rng = np.random.default_rng(7); xs = np.arange(0, w + 40, 40)
    ys = 250 + 40 * np.sin(xs / 170.0) + rng.integers(-18, 18, len(xs))
    d.polygon([(0, h)] + list(zip(xs.tolist(), ys.astype(int).tolist())) + [(w, h)], fill=(190, 130, 120))
    return im.filter(ImageFilter.GaussianBlur(2))

def bg():
    d = f"{OUT}/bg_gen.png"
    if os.path.exists(d): return
    name = B.upload(bg_source(), "plate_bgsrc.png")
    p = ("16-bit side-scrolling game background, blue sky with a few small clouds and a distant pink-orange "
         "mountain ridge (Topa Topa mountains, Ojai), flat colors, limited palette, pixel art, no buildings, no trees")
    B.run(B.workflow(name, (1280, 480), 0.7, p, LORA[0], LORA[1])).save(d); print("bg done")

BGDIR = os.environ.get("PLATE_BGDIR", OUT)
def build():
    xs = tile_xs(); W = PW * G; acc = np.zeros((PH * G, W, 3), np.float32); ws = np.zeros((1, W, 1), np.float32)
    ov = TW - STRIDE; joins = []
    for i, x in enumerate(xs):
        t = np.asarray(Image.open(f"{OUT}/tile{i}.png").convert("RGB"), np.float32)
        lo = xs[i] ; prev_end = xs[i - 1] + TW if i else None
        wt = np.ones((1, TW, 1), np.float32)
        if i:
            o = prev_end - x; m = (o - FEATHER) // 2; wt[0, :m, 0] = 0; wt[0, m:m + FEATHER, 0] = (np.arange(FEATHER) + 0.5) / FEATHER; joins.append(((x + prev_end) // 2) // G)
        acc[:, x:x + TW] += t * wt; ws[:, x:x + TW] += wt
    base = acc / np.maximum(ws, 1e-6)
    fa = np.zeros((FH, W, 3), np.float32); fw = np.zeros((1, W, 1), np.float32)
    for i, x in enumerate(xs):
        t = np.asarray(Image.open(f"{OUT}/floor{i}.png").convert("RGB"), np.float32); wt = np.ones((1, TW, 1), np.float32)
        if i:
            o = xs[i - 1] + TW - x; m = (o - FEATHER) // 2; wt[0, :m, 0] = 0; wt[0, m:m + FEATHER, 0] = (np.arange(FEATHER) + 0.5) / FEATHER
        fa[:, x:x + TW] += t * wt; fw[:, x:x + TW] += wt
    base[FLOOR_Y:] = fa / np.maximum(fw, 1e-6)
    if os.environ.get("PLATE_BASEFILE"):   # wo-4: scripted structure pass replaces everything above the floor
        base[:FLOOR_Y] = np.asarray(Image.open(os.environ["PLATE_BASEFILE"]).convert("RGB"), np.float32)[:FLOOR_Y]
    big = Image.fromarray(base.astype(np.uint8))
    if os.environ.get("PLATE_BASESAVE"): big.save(f"{OUT}/pass1_base.png")
    panel = big.resize((PW, PH), Image.BOX)
    bgim = Image.open(f"{BGDIR}/bg_gen.png").convert("RGB").resize((640, PH), Image.BOX)
    # shared palette from both layers, index 0 reserved (transparent)
    both = Image.new("RGB", (PW + 640, PH)); both.paste(panel, (0, 0)); both.paste(bgim, (PW, 0))
    q = both.quantize(colors=31, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[:93]).reshape(31, 3)
    full = np.vstack([[255, 0, 255], pal]).astype(np.uint8)
    def idx(img):
        a = np.asarray(img, int)[:, :, None, :]; return (np.abs(a - full[None, None, 1:, :]).sum(-1).argmin(-1) + 1).astype(np.uint8)
    pi, bi = idx(panel), idx(bgim)
    # key the sky out of the panel: flood fill from the top over sky-coloured palette entries
    top_idx = np.bincount(pi[:6].ravel(), minlength=32); sky = {i for i in range(1, 32) if top_idx[i] > 0.05 * pi[:6].size}
    for i in range(1, 32):
        r, g, b = (int(v) for v in full[i])
        if b > r + 25 and b > 150 and g > 120: sky.add(i)
    ok = np.isin(pi, list(sky)); seen = np.zeros_like(ok); stack = [(0, x) for x in range(PW) if ok[0, x]]
    while stack:
        y, x = stack.pop()
        if y < 0 or y >= PH or x < 0 or x >= PW or seen[y, x] or not ok[y, x]: continue
        seen[y, x] = True; stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    mk = Image.fromarray((seen * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(11)).filter(ImageFilter.MaxFilter(11))
    seen = (np.asarray(mk) > 127) & seen   # opening: drops speckle holes in foliage
    pi[seen] = 0
    def save(a, n):
        im = Image.fromarray(a, "P"); im.putpalette(full.flatten().tolist() + [0] * (768 - 96)); im.save(f"{OUT}/{n}", transparency=0)
    save(pi, "panel.png"); save(bi, "bglayer.png")
    json.dump({"palette": full.tolist(), "joins_x": joins, "tile_xs": [x // G for x in xs], "panel": [PW, PH], "bglayer": [640, PH],
               "sky_keyed_px": int(seen.sum()), "lora": LORA[0], "seed": SEED, "denoise": DENOISE, "prompt": PROMPT},
              open(f"{OUT}/plates.json", "w"), indent=1)
    print("built panel", panel.size, "joins", joins, "sky keyed", int(seen.sum()))

if __name__ == "__main__":
    st = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "all"
    for name, fn in (("prep", prep), ("tiles", tiles), ("floor", floor), ("bg", bg), ("build", build)):
        if st in (name, "all"): fn()
