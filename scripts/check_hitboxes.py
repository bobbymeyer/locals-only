#!/usr/bin/env python3
"""wo-3 check: attack and body boxes in the entity files follow the sprite silhouettes, frame by frame.

  .tools/venv/bin/python scripts/check_hitboxes.py

Parses module/data/chars/*/<name>.txt on its own (not through make_entities.py), loads each frame's GIF and checks:
  - body box vs the silhouette: IoU >= BODY_IOU, and box inside the silhouette bbox (+2 px)
  - active attack frames: box's far edge within EDGE_TOL px of the silhouette's far-right edge above the feet (the fist/foot/weapon tip),
    box overlaps the silhouette, and the frame's reach is within REACH_TOL of the animation's longest reach (the contact frame)
  - no attack box in any animation that is not an attack, and never on a frame outside the contact frames
Writes debug overlays (silhouette tint, body box green, attack box red) to checks/hitboxes/<entity>-<anim>.png.
"""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "checks" / "hitboxes"
BODY_IOU, EDGE_TOL, REACH_TOL = 0.5, 5, 8      # REACH_TOL is for 96 px frames, scaled up for the Broker (128)
ATTACK_ANIMS = re.compile(r"^(attack\d|jumpattack|grabattack)$")
CHARGE = {"broker": {"attack2"}}   # shoulder charge: the body is the weapon, so the box is the front torso, not a fist

def parse(path):
    """{anim: [(gif, bbox|None, attack|None)]} with OpenBOR's carry-forward of bbox/attack lines."""
    anims, cur, bbox, atk = {}, None, None, None
    for ln in path.read_text().splitlines():
        t = ln.split()
        if not t: continue
        if t[0] == "anim": cur, bbox, atk = t[1], None, None; anims[cur] = []
        elif t[0] == "bbox" and cur: bbox = tuple(map(int, t[1:5]))
        elif t[0] == "attack" and cur: v = tuple(map(int, t[1:5])); atk = v if v[2] and v[3] else None; dmg = t[5]
        elif t[0] == "frame" and cur: anims[cur].append((t[1], bbox, atk))
    return anims

def mask(gif): return np.asarray(Image.open(ROOT / "module" / gif)) != 0
def sil(m):
    ys, xs = np.where(m); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
def upper_right(m):
    x0, y0, x1, y1 = sil(m); u = m.copy(); u[y0 + int(0.65 * (y1 - y0)):] = False
    return sil(u)[2]
def iou(a, b):
    ax0, ay0, aw, ah = a; bx0, by0, bw, bh = b
    ix = max(0, min(ax0 + aw, bx0 + bw) - max(ax0, bx0)); iy = max(0, min(ay0 + ah, by0 + bh) - max(ay0, by0))
    return ix * iy / (aw * ah + bw * bh - ix * iy)

fails, n_body, n_atk, ious = [], 0, 0, []
OUT.mkdir(parents=True, exist_ok=True)
for txt in sorted((ROOT / "module/data/chars").glob("*/*.txt")):
    ent = txt.parent.name
    if ent in ("dummy", "testboss", "biter", "bubble", "patrol"): continue
    anims = parse(txt)
    for an, frames in anims.items():
        reach = [upper_right(mask(g)) for g, _, _ in frames]
        for i, (g, bb, at) in enumerate(frames):
            m = mask(g); x0, y0, x1, y1 = sil(m); tag = f"{ent}.{an}[{i}]"
            if bb:
                n_body += 1; v = iou(bb, (x0, y0, x1 - x0, y1 - y0)); ious.append(v)
                if v < BODY_IOU: fails.append(f"{tag}: body IoU {v:.2f} < {BODY_IOU}")
                if bb[0] < x0 - 2 or bb[1] < y0 - 2 or bb[0] + bb[2] > x1 + 2 or bb[1] + bb[3] > y1 + 2: fails.append(f"{tag}: body box {bb} outside silhouette {(x0, y0, x1, y1)}")
            if at:
                n_atk += 1
                if not ATTACK_ANIMS.match(an): fails.append(f"{tag}: attack box in a non-attack animation"); continue
                if an in CHARGE.get(ent, ()):
                    if bb and (at[0] < bb[0] or at[0] + at[2] > bb[0] + bb[2] + 8): fails.append(f"{tag}: charge box {at} not on the torso {bb}")
                    continue
                if abs(at[0] + at[2] - reach[i]) > EDGE_TOL: fails.append(f"{tag}: attack far edge {at[0] + at[2]} vs limb tip {reach[i]}")
                if max(reach) - reach[i] > REACH_TOL * m.shape[1] / 96: fails.append(f"{tag}: active on a frame with reach {reach[i]}, contact frame reaches {max(reach)}")
                if not m[at[1]:at[1] + at[3], at[0]:at[0] + at[2]].any(): fails.append(f"{tag}: attack box {at} covers no sprite pixels")
        # overlay strip for every animation that has an attack, plus idle for the body boxes
        if an == "idle" or any(a for _, _, a in frames):
            fw = Image.open(ROOT / "module" / frames[0][0]).width * 3
            sheet = Image.new("RGB", (len(frames) * fw, fw), (40, 40, 60))
            for i, (g, bb, at) in enumerate(frames):
                im = Image.open(ROOT / "module" / g).convert("RGBA").resize((fw, fw), Image.NEAREST)
                bgi = Image.new("RGBA", im.size, (90, 90, 110, 255)); bgi.alpha_composite(im)
                d = ImageDraw.Draw(bgi)
                if bb: d.rectangle([bb[0] * 3, bb[1] * 3, (bb[0] + bb[2]) * 3, (bb[1] + bb[3]) * 3], outline=(0, 255, 0))
                if at: d.rectangle([at[0] * 3, at[1] * 3, (at[0] + at[2]) * 3, (at[1] + at[3]) * 3], outline=(255, 0, 0), width=2)
                sheet.paste(bgi.convert("RGB"), (i * fw, 0))
            sheet.save(OUT / f"{ent}-{an}.png")
print(f"{n_body} body boxes (mean IoU {np.mean(ious):.2f}, min {min(ious):.2f}), {n_atk} active attack frames")
for f in fails: print("FAIL", f)
print("check_hitboxes:", "FAIL" if fails else "ok")
sys.exit(1 if fails else 0)
