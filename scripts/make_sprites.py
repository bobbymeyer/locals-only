#!/usr/bin/env python3
"""Phase 6 sprite pipeline. Stages (cached under assets-src/sprites/):
  gen    img2img every pose-guide frame through Krea 2 Turbo + QPixel V2 at ONE fixed seed per cast, 768x768 working size
  build  key the flat background (clipped to the guide silhouette, slightly grown), box-down to the frame size,
         snap everything to ONE cast palette (31 colours + index 0 transparent), write sheets/<char>/<anim>.png
         (indexed strips, same layout as the guides), cast_palette.json and sprites.json
Usage: .tools/venv/bin/python scripts/make_sprites.py [gen|build|all] [--only char[:anim[:i]]]
Never starts ComfyUI. Run `gen` under nohup (about 1 min per frame; finished frames are cached)."""
import json, os, sys
import numpy as np
import scipy.ndimage as ndi
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import bakeoff_lora as B

G = "assets-src/poseguides"; OUT = "assets-src/sprites"
RAW = f"{OUT}/raw"; SHEETS = f"{OUT}/sheets"
SEED = 20261212; LORA = ("Style/qpixel-v2-krea2.safetensors", 1.0); WORK = 768; DENOISE = 0.85
B.SEED = int(os.environ.get("SPRITE_SEED", SEED))   # SPRITE_SEED: one-off reseed when regenerating a bad frame
BG = (200, 0, 200)   # flat magenta: no cast colour is near it, and index 0 is magenta too
STYLE = ("16-bit beat 'em up character sprite, side view facing right, plain flat magenta background, "
         "flat colors, limited palette, bold dark outline, pixel art, ")
# char -> (rig, look). Looks are best guesses at the open "Outfit keepers" entry: hats and big accessories are
# left off because the guide silhouettes are bare mannequins and the keying clips to the silhouette.
CAST = {
    "sterling": ("fighter", "a tall sloppy white man in a rumpled hunter-green plaid sport coat with red windowpane check hanging open over a wrinkled graphic t-shirt, "
                 "baggy jeans, beat-up scuffed sneakers, dreadlocks gathered up and tied in a short tight bun at the back of the head with a hair tie, no hair hanging down"),
    "juniper": ("fighter", "a woman in a flowy cream linen shirt and wide-leg linen trousers, tan sandals, a gold cuff bracelet, "
                "long dark hair in a loose ponytail"),
    "surfer": ("surfer", "a sun-bleached surfer local in a gray hoodie, faded board shorts and flip flops, messy blond hair"),
    "runner": ("runner", "a lean trail runner in a plain white t-shirt under a coral hydration vest, black running shorts, a headband and trail shoes"),
    "rancher": ("rancher", "a weathered rancher in a tan canvas work jacket, blue jeans, brown boots and a short gray beard"),
    "broker": ("broker", "a smug realtor in a navy blazer with a big white SOLD name badge, cream-white trousers on BOTH legs, the far leg the same cream colour as the near leg, dark brown loafers, "
               "natural peach skin, slicked-back dark hair, a big grin, no props in hands"),
    "officer": ("officer", "a very old volunteer police officer, white hair and mustache, tan uniform shirt, "
                "yellow reflective vest, a badge, a flare in one hand"),
}
CAR_LOOK = "a white sedan patrol car seen from the side with a green stripe and a small light bar on the roof, no text"
ANIM_WORDS = {"idle": "standing idle", "walk": "walking", "punch1": "throwing a jab", "punch2": "throwing a cross punch",
    "punch3": "throwing a big finishing punch", "jump": "jumping", "grab": "grabbing with both arms", "throw": "throwing someone",
    "hurt": "flinching in pain", "knockdown": "falling backward", "special": "raising one arm", "attack": "swinging a punch",
    "shout": "shouting with mouth open", "sign_swing": "swinging one arm in a big overhead haymaker", "charge": "charging forward with a shoulder",
    "call_in": "holding a phone to his ear", "flare": "holding up a lit road flare", "car": ""}

def frames(rig, man):
    return [(a, i) for a, n in man[rig]["anims"].items() for i in range(n)]

def jobs(man, only):
    o = (only or "").split(":") if only else []
    for ch, (rig, _) in CAST.items():
        if o and o[0] != ch: continue
        for a, i in frames(rig, man):
            if len(o) > 1 and o[1] != a: continue
            if len(o) > 2 and int(o[2]) != i: continue
            yield ch, rig, a, i

def fsize(rig, a, man):
    return tuple(man[rig].get("anim_frames", {}).get(a, man[rig]["frame"]))

def guide_frame(rig, a, i, man):
    w, h = fsize(rig, a, man)
    im = Image.open(f"{G}/{rig}/{a}.png").convert("RGB").crop((i * w, 0, (i + 1) * w, h))
    m = Image.open(f"{G}/{rig}/{a}_mask.png").convert("L").crop((i * w, 0, (i + 1) * w, h))
    return im, m

def lying(rig, a, i, man):
    """Guide silhouette much wider than tall = a body flat on the ground (knockdown 2 and 3)."""
    if a == "car": return False   # a wide prop, not a body
    _, m = guide_frame(rig, a, i, man); y, x = np.where(np.asarray(m) > 127)
    return (x.max() - x.min()) > 1.8 * (y.max() - y.min())

def prompt(ch, a, flat=False, i=0):
    rig, look = CAST[ch]
    if a == "knockdown" and i == 1 and not flat: return STYLE + look + ", mid-air, whole body tilted diagonally backward, falling onto their back, legs kicked up, arms flung out"
    if a == "knockdown" and i == 4: return STYLE + look + ", crouched low getting up off the ground, one knee down, one hand pressed on the ground, head bowed, body compact and low"
    if a == "knockdown" and i == 0 and rig == "broker": return STYLE + look + ", knocked off balance, leaning far back, one arm flung up"
    if flat: return STYLE.replace("side view facing right", "seen from the side, lying flat on their back on the ground, "
        "whole body horizontal, head at the left, feet at the right") + look + ", knocked out cold"
    if rig == "officer" and a == "car":
        return ("16-bit beat 'em up prop sprite, a vehicle only, no people, side view facing right, plain flat magenta background, "
                "flat colors, limited palette, bold dark outline, pixel art, " + CAR_LOOK)
    return STYLE + f"{look}, {ANIM_WORDS[a]}"

FACE_GUARD = {"sterling"}   # wo-1: chars whose frames get the bleached-face check (limit below)
BLEACH_MAX = 0.05; GUARD_TRIES = 6

def head_bleach(rig, a, i, man, raw):
    """Fraction of near-white, unsaturated pixels in the head band (top 18%) of the keyed figure. Good frames 0.00-0.01,
    white-blown faces 0.13-0.25. None for a body lying flat."""
    _, m = guide_frame(rig, a, i, man)
    f = np.asarray(key(raw, m, fsize(rig, a, man))).astype(int); mk = f[..., 3] > 0; yy, xx = np.where(mk)
    H = yy.max() - yy.min() + 1
    if (xx.max() - xx.min()) > 1.5 * H: return None
    mk[yy.min() + int(.18 * H):] = False; px = f[mk][:, :3]
    return float(((px.min(1) > 185) & ((px.max(1) - px.min(1)) < 45)).mean()) if len(px) else 0.0

def gen(man, only):
    todo = list(jobs(man, only)); print(len(todo), "frames")
    for n, (ch, rig, a, i) in enumerate(todo):
        d = f"{RAW}/{ch}/{a}_{i}.png"
        if os.path.exists(d): continue
        os.makedirs(os.path.dirname(d), exist_ok=True)
        im, m = guide_frame(rig, a, i, man)
        # clean guide: flat magenta, white silhouette (drops the blue divider column), enlarged by nearest neighbour
        g = Image.new("RGB", im.size, BG); g.paste((255, 255, 255), mask=m)
        if g.width != g.height:   # non-square frame (the car): pad, don't stretch
            q = Image.new("RGB", (max(g.size),) * 2, BG); q.paste(g, (0, q.height - g.height)); g = q
        name = B.upload(g.resize((WORK, WORK), Image.NEAREST), f"sprite_{ch}.png")
        base = B.SEED
        for k in range(GUARD_TRIES if ch in FACE_GUARD else 1):   # face guard: reseed until the face is not white-blown
            B.SEED = base + 1000 * k
            out = B.run(B.workflow(name, (WORK, WORK), DENOISE, prompt(ch, a, lying(rig, a, i, man), i) + (", natural tanned skin tone on face and hands, full colour, not white, not pale" if k >= 2 else ""), *LORA))
            hb = head_bleach(rig, a, i, man, out.convert("RGB")) if ch in FACE_GUARD else None
            print(f"   try {k} seed {B.SEED} head_bleach {hb}", flush=True)
            if hb is None or hb <= BLEACH_MAX: break
        B.SEED = base; out.save(d)
        print(f"[{n+1}/{len(todo)}] {ch} {a} {i}", flush=True)

def key(raw, mask, frame, strict=False):
    # strict: broker only (lilac-shaded white trousers look like the magenta bg shadow)
    """RGB (WORK x WORK) + guide mask -> RGBA at frame size. The model redraws the figure at its own scale and
    position, so: key out the flat magenta, keep the
    main figure, then scale it uniformly so its bbox height matches the guide silhouette's, feet on the guide's
    bottom row, bbox centred on the guide bbox centre."""
    w, h = frame
    a = np.asarray(raw).astype(int)
    # magenta-ish = both red and blue well above green; catches the flat bg, its shadow and enclosed gaps (legs, arms)
    mag = (np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) > 35
    lum = a.sum(-1)
    edge = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    near = np.sqrt(((a - np.median(edge, axis=0)) ** 2).sum(-1)) < 75       # the real flat bg, wherever it shows (gaps too)
    med = np.median(edge, axis=0); mag = mag & (lum < med.sum() - 20) & (np.logical_not(strict) | (np.hypot((a[..., 0] - a[..., 1]) - (med[0] - med[1]), (a[..., 2] - a[..., 1]) - (med[2] - med[1])) < 60))   # drop-shadow only: darker than the bg, never skin
    lab0, _ = ndi.label(mag)                                               # magenta-ish only if it touches the border
    border = np.unique(np.concatenate([lab0[0], lab0[-1], lab0[:, 0], lab0[:, -1]])); border = border[border > 0]
    bgm = near | mag                                         # pink skin inside the figure is no longer keyed
    fgm = ndi.binary_erosion(~bgm, iterations=2)           # drops the magenta fringe
    fgm = ndi.binary_opening(fgm, iterations=1)
    lab, k = ndi.label(fgm)
    sizes = ndi.sum(fgm, lab, range(1, k + 1))
    fgm = np.isin(lab, [i + 1 for i, z in enumerate(sizes) if z >= 0.02 * sizes.max()])
    fgm = ndi.binary_fill_holes(fgm)
    ys, xs = np.where(fgm); bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    gm = np.asarray(mask) > 127; gy, gx = np.where(gm); gb = (gx.min(), gy.min(), gx.max() + 1, gy.max() + 1)
    s = (gb[3] - gb[1]) / (bb[3] - bb[1])                  # guide height / figure height
    if gb[2] - gb[0] > 1.8 * (gb[3] - gb[1]): s = min(s, (gb[2] - gb[0]) / (bb[2] - bb[0]))   # body lying flat: fit by width
    rgba = Image.fromarray(np.dstack([a.astype(np.uint8), fgm.astype(np.uint8) * 255]), "RGBA").crop(bb)
    rgb = Image.fromarray(np.where(fgm[..., None], a, 0).astype(np.uint8)).crop(bb)
    al = Image.fromarray(fgm.astype(np.uint8) * 255).crop(bb)
    tw, th = max(1, round(rgb.width * s)), max(1, round(rgb.height * s))   # s already maps WORK px to frame px
    rgb = rgb.resize((tw, th), Image.BOX); al = al.resize((tw, th), Image.BOX)
    cov = np.asarray(al).astype(float) / 255
    col = np.asarray(rgb).astype(float) / np.maximum(cov[..., None], 1e-3)
    piece = Image.fromarray(np.dstack([np.clip(col, 0, 255), (cov > 0.5) * 255]).astype(np.uint8), "RGBA")
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(piece, (round((gb[0] + gb[2]) / 2 - tw / 2), gb[3] - th), piece)
    if strict:   # broker: the strict key leaves pin-holes in face/neck shading; close them, colour from the nearest opaque pixel
        arr = np.asarray(out).copy(); al = arr[..., 3] > 0
        closed = ndi.binary_closing(np.pad(al, 2), structure=np.ones((3, 3)), iterations=1)[2:-2, 2:-2]
        _, (iy, ix) = ndi.distance_transform_edt(~al, return_indices=True)
        new_px = closed & ~al; arr[new_px, :3] = arr[iy[new_px], ix[new_px], :3]; arr[new_px, 3] = 255
        out = Image.fromarray(arr, "RGBA")
    return out

def build(man, only):
    cut = {}
    for ch, rig, a, i in jobs(man, only):
        p = f"{RAW}/{ch}/{a}_{i}.png"
        if not os.path.exists(p): raise SystemExit(f"missing {p}; run gen first")
        _, m = guide_frame(rig, a, i, man)
        cut[(ch, rig, a, i)] = key(Image.open(p).convert("RGB"), m, fsize(rig, a, man), strict=(ch == "broker"))
    # one cast palette: median cut over every opaque pixel of every frame
    px = np.concatenate([np.asarray(f)[..., :3][np.asarray(f)[..., 3] > 0] for f in cut.values()])
    sample = Image.fromarray(px[np.random.RandomState(1).permutation(len(px))[:400000]].reshape(-1, 1, 3))
    pal_img = sample.quantize(31, Image.MEDIANCUT, dither=Image.NONE)
    pal = np.array(pal_img.getpalette()[:93]).reshape(-1, 3)
    full = np.zeros(768, np.uint8); full[3:96] = pal.reshape(-1); full[0:3] = (255, 0, 255)   # index 0 transparent magenta
    qp = full.copy(); qp[96:] = np.tile(full[3:6], 224)   # unused entries duplicate colour 1 so nothing quantizes past index 31
    palimg = Image.new("P", (1, 1)); palimg.putpalette(qp.tolist())
    sheets = {}
    for (ch, rig, a, i), f in cut.items():
        sheets.setdefault((ch, rig, a), {})[i] = f
    meta = {"seed": SEED, "lora": LORA[0], "denoise": DENOISE, "work": WORK, "palette": pal.tolist(), "sheets": {}}
    for (ch, rig, a), fs in sheets.items():
        w, h = fsize(rig, a, man); n = len(fs)
        rgba = Image.new("RGBA", (w * n, h), (0, 0, 0, 0))
        for i, f in fs.items(): rgba.paste(f, (i * w, 0))
        arr = np.asarray(rgba); opaque = arr[..., 3] > 0
        pi = palimg
        if ch == "broker":   # the shared palette has Sterling's greens; they bleed into the Broker's face/neck shading
            qb = qp.copy().reshape(-1, 3)
            for k in range(1, 32):
                r_, g_, b_ = (int(v) for v in qb[k])
                if (g_ > r_ + 6 and g_ > b_ + 6) or (b_ > r_ + 8 and r_ + g_ + b_ > 390): qb[k] = (255, 0, 255)   # greens, and light blue-greys (they turn the far trouser leg grey)
            pi = Image.new("P", (1, 1)); pi.putpalette(qb.reshape(-1).tolist())
        q = np.asarray(Image.fromarray(arr[..., :3]).quantize(palette=pi, dither=Image.NONE)).copy()
        q[~opaque] = 0
        im = Image.fromarray(q, "P"); im.putpalette(full.tolist())
        d = f"{SHEETS}/{ch}"; os.makedirs(d, exist_ok=True); im.save(f"{d}/{a}.png", transparency=0, optimize=False)
        meta["sheets"][f"{ch}/{a}"] = {"frames": n, "frame": [w, h], "rig": rig}
    json.dump(meta, open(f"{OUT}/sprites.json", "w"), indent=1)
    print("built", len(meta["sheets"]), "sheets,", len(cut), "frames")

if __name__ == "__main__":
    man = json.load(open(f"{G}/manifest.json"))
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    st = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "all"
    if st in ("gen", "all"): gen(man, only)
    if st in ("build", "all"): build(man, only)
