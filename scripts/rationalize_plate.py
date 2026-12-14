#!/usr/bin/env python3
"""wo-4: scripted structure over the accurate plate base (Bobby: rectangles for the buildings and real arches).
Reads assets-src/plates/v6_pass1/pass1_base.png (5120x960, 4x panel), redraws the arcade as five evenly spaced arches
(plaster wall, terracotta tile roof, piers with plinths, shop interiors reused from the base), repaints the museum
gate sign, writes assets-src/plates/rational_base.png.  make_plates.py build uses it with PLATE_BASEFILE=that path.
Usage: .tools/venv/bin/python scripts/rationalize_plate.py"""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = "assets-src/plates"
base = Image.open(f"{OUT}/v6_pass1/pass1_base.png").convert("RGB")
a = np.asarray(base).copy(); H, W = a.shape[:2]; FLOOR = 672
X0, PIER, BAY = 2490, 90, 330; N = 5; X1 = X0 + N * (PIER + BAY) + PIER
ROOF_TOP, ROOF_BOT, ARCH_TOP, SPRING = 395, 432, 480, 575
PLASTER = np.array([228, 210, 188]); SHADE = np.array([206, 186, 163]); DARK = np.array([58, 44, 38])
rng = np.random.default_rng(11)
INT = [(2500, 2830), (3040, 3380), (3400, 3730), (3750, 4080), (4350, 4680)]   # source shop interiors, left to right
src_int = [base.crop((x0, 500, x1, FLOOR)).resize((BAY, FLOOR - 500), Image.LANCZOS) for x0, x1 in INT]
# sky above the arcade: continue the clean sky column to its left
t = np.linspace(0, 1, ROOF_BOT)[:, None, None]; sky = (a[2, 2300] * (1 - t) + a[300, 2300] * t).astype(np.uint8)
a[:ROOF_BOT, X0 - 60:X1 + 30] = np.repeat(sky, X1 - X0 + 90, axis=1)
# wall: flat plaster with a soft vertical gradient and light speckle
yy = np.linspace(0, 1, FLOOR - ROOF_BOT)[:, None, None]
wall = PLASTER * (1 - 0.06 * yy) + rng.normal(0, 2.0, (FLOOR - ROOF_BOT, X1 - X0, 1))
a[ROOF_BOT:FLOOR, X0:X1] = np.clip(wall, 0, 255)
img = Image.fromarray(a); d = ImageDraw.Draw(img)
# roof: two courses of scalloped tiles over an eave shadow
for row, (y, c0, c1) in enumerate([(ROOF_TOP + 10, (176, 96, 72), (196, 112, 82)), (ROOF_TOP, (190, 108, 80), (208, 126, 92))]):
    d.rectangle([X0 - 10, y + 6, X1 + 10, y + 24], fill=c0)
    for i, x in enumerate(range(X0 - 10, X1 + 10, 22)):
        d.ellipse([x, y, x + 22, y + 22], fill=c1 if i % 2 else c0, outline=(120, 64, 48))
d.rectangle([X0 - 10, ROOF_BOT - 4, X1 + 10, ROOF_BOT + 8], fill=tuple(SHADE))
for k in range(N):
    px = X0 + k * (PIER + BAY); ox = px + PIER; cx = ox + BAY // 2; rx = BAY // 2
    # opening: dark soffit, shop interior, elliptical head
    m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
    md.rectangle([ox, SPRING, ox + BAY, FLOOR], fill=255); md.ellipse([ox, ARCH_TOP, ox + BAY, 2 * SPRING - ARCH_TOP], fill=255)
    md.rectangle([ox, SPRING, ox + BAY, FLOOR], fill=255)
    op = Image.new("RGB", (W, H), tuple(int(v) for v in DARK)); op.paste(src_int[k], (ox, 500))
    img.paste(op, (0, 0), m)
    # arch ring: inner shadow line and a lighter outer lip
    d.arc([ox - 8, ARCH_TOP - 8, ox + BAY + 8, 2 * SPRING - ARCH_TOP + 8], 180, 360, fill=tuple(int(v) for v in SHADE), width=10)
    d.arc([ox, ARCH_TOP, ox + BAY, 2 * SPRING - ARCH_TOP], 180, 360, fill=(150, 124, 104), width=6)
    d.line([ox - 5, SPRING, ox - 5, FLOOR], fill=tuple(int(v) for v in SHADE), width=10); d.line([ox + BAY + 5, SPRING, ox + BAY + 5, FLOOR], fill=tuple(int(v) for v in SHADE), width=10)
    # wall lantern between arches and a plinth under each pier
    lx = px + PIER // 2 if k else px + PIER // 2
    d.rectangle([px - 4, FLOOR - 22, px + PIER + 4, FLOOR], fill=(196, 178, 156), outline=(150, 128, 108))
d.rectangle([X0 + N * (PIER + BAY) - 4, FLOOR - 22, X1 + 4, FLOOR], fill=(196, 178, 156), outline=(150, 128, 108))
for k in range(N + 1):
    px = X0 + k * (PIER + BAY); d.rectangle([px + PIER // 2 - 7, 520, px + PIER // 2 + 7, 552], fill=(70, 40, 36)); d.ellipse([px + PIER // 2 - 7, 548, px + PIER // 2 + 7, 562], fill=(220, 170, 90))
img = img.filter(ImageFilter.UnsharpMask(1, 40, 2)) if False else img
# museum gate: the garbled lintel text becomes plain plaster with the real name
d = ImageDraw.Draw(img)
d.rectangle([775, 352, 950, 396], fill=(214, 190, 150))
try: f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
except Exception: f = ImageFont.load_default()
d.text((782, 364), "OJAI VALLEY MUSEUM", font=f, fill=(96, 66, 46))
img.save(f"{OUT}/rational_base.png"); print("wrote rational_base.png", img.size, "arcade", X0, X1)
