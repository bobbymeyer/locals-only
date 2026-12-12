#!/usr/bin/env python3
"""Phase 0b: draw mannequin pose-guide strips by script (forward-kinematics stick figure,
thick limbs, solid silhouette). Original; nothing traced or downloaded.
Run: .tools/venv/bin/python scripts/make_poseguides.py
Output: assets-src/poseguides/<rig>/<anim>.png (strip, N frames side by side, grey bg,
silhouette in white) plus <anim>_mask.png (1-bit), and assets-src/poseguides/manifest.json.
Frame size and figure height come from spec.json."""
import json, math, os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(ROOT, "spec.json")))
OUT = os.path.join(ROOT, "assets-src", "poseguides")
SS = 4  # supersample

RIGS = {
    # frame w,h and figure height from spec.json; build = limb/torso thickness scale
    "fighter": dict(frame=SPEC["sprite_frame"]["value"], build=1.0),
    "surfer":  dict(frame=SPEC["sprite_frame"]["value"], build=1.15, hat=None),
    "runner":  dict(frame=SPEC["sprite_frame"]["value"], build=0.85),
    "rancher": dict(frame=SPEC["sprite_frame"]["value"], build=1.25, hat="brim"),
    "broker":  dict(frame=SPEC["boss_frame"]["value"], build=1.3),
    "officer": dict(frame=SPEC["sprite_frame"]["value"], build=0.9),
}

def P(**k):
    d = dict(x=0, h=0.47, t=0, rot=0, fa=(20, 40), ba=(-20, -40), fl=(10, 5), bl=(-10, -5),
             prop=None, lean_head=0)
    d.update(k); return d

# angles in degrees from straight down (arms/legs) or from up (torso); + = toward facing (right)
STAND = P()
def walk(ph):  # ph 0..1
    s = math.sin(ph * 2 * math.pi); c = math.cos(ph * 2 * math.pi)
    return P(h=0.47 + 0.01 * abs(c), t=3, fa=(-30 * s, -30 * s - 25), ba=(30 * s, 30 * s - 25),
             fl=(28 * s, 28 * s - 15 * max(0, -c)), bl=(-28 * s, -28 * s - 15 * max(0, c)))

ANIMS = {
 "idle": [P(h=0.47+d, fa=(25+a,60), ba=(-10-a,-50)) for d, a in [(0,0),(-0.005,3),(-0.01,6),(-0.005,3)]],
 "walk": [walk(i / 6) for i in range(6)],
 "punch1": [P(t=8, fa=(30, 80), ba=(-20,-60)), P(t=14, fa=(88, 90), ba=(-25,-70), fl=(25,10), bl=(-30,-20)),
            P(t=14, fa=(90, 90), ba=(-25,-70), fl=(25,10), bl=(-30,-20))],
 "punch2": [P(t=8, ba=(30, 80), fa=(-20,-60)), P(t=16, ba=(90, 92), fa=(-30,-70), fl=(30,10), bl=(-30,-25)),
            P(t=16, ba=(92, 92), fa=(-30,-70), fl=(30,10), bl=(-30,-25))],
 "punch3": [P(t=-6, fa=(-60,-100), fl=(-15,-10), bl=(-30,-10)),
            P(t=10, fa=(60, 80), fl=(15,5), bl=(-25,-10)),
            P(t=22, fa=(100, 100), ba=(-40,-80), fl=(40,10), bl=(-40,-25)),
            P(t=22, fa=(100, 100), ba=(-40,-80), fl=(40,10), bl=(-40,-25))],
 "jump": [P(h=0.40, t=8, fa=(40,70), ba=(-30,-60), fl=(30,80), bl=(-30,60)),
          P(h=0.75, t=0, fa=(70,90), ba=(-70,-90), fl=(40,90), bl=(-20,50)),
          P(h=0.62, t=0, fa=(60,60), ba=(-60,-60), fl=(30,60), bl=(-20,40)),
          P(h=0.50, t=6, fa=(20,40), ba=(-20,-40), fl=(15,10), bl=(-15,-5))],
 "grab": [P(t=10, fa=(70,100), ba=(60,95)), P(t=14, fa=(85,85), ba=(80,80), fl=(25,10), bl=(-30,-20))],
 "throw": [P(t=-10, fa=(120,60), ba=(110,50), fl=(10,5), bl=(-20,-10)),
           P(t=-18, fa=(150,120), ba=(140,110)),
           P(t=22, fa=(60,20), ba=(50,15), fl=(30,10), bl=(-35,-20)),
           P(t=10, fa=(30,40), ba=(-10,-30))],
 "hurt": [P(t=-14, x=-0.04, fa=(-40,-90), ba=(-60,-100), fl=(5,5), bl=(-20,-10)),
          P(t=-18, x=-0.06, fa=(-50,-95), ba=(-65,-105), fl=(5,5), bl=(-25,-10))],
 "knockdown": [P(t=-25, x=-0.10, h=0.45, fa=(-60,-120), ba=(-80,-120), fl=(-5,-20), bl=(-25,-30)),
               P(rot=-60, x=-0.05, h=0.40, fa=(-80,-120), ba=(-100,-130), fl=(10,0), bl=(-10,-10)),
               P(rot=-90, x=0.12, h=0.10, fa=(-60,-80), ba=(-90,-90), fl=(0,0), bl=(-5,-5)),
               P(rot=-90, x=0.12, h=0.08, fa=(-70,-70), ba=(-80,-80), fl=(0,0), bl=(0,0)),
               P(rot=-50, x=0.0, h=0.30, fa=(30,60), ba=(10,40), fl=(30,90), bl=(-20,70))],
 "special": [P(t=-6, fa=(150,170), ba=(130,160)), P(t=-8, fa=(160,170), ba=(140,160))],
}

# per-rig extra attack/behaviour animations
EXTRA = {
 "surfer": {  # shouts "Locals only!" then a wide haymaker
    "attack": [P(t=-10, fa=(-90,-120), ba=(-40,-70)), P(t=18, fa=(100,100), ba=(-30,-60), fl=(30,10), bl=(-30,-20)),
               P(t=22, fa=(110,100), ba=(-30,-60), fl=(30,10), bl=(-35,-20)), P(t=8, fa=(40,60), ba=(-20,-40))],
    "shout": [P(t=-8, fa=(60,90), ba=(40,80)), P(t=-10, fa=(70,100), ba=(50,90))]},
 "runner": {  # flying/running kick
    "attack": [P(t=10, fa=(-60,-80), ba=(60,80), fl=(-30,-20), bl=(-50,-10)),
               P(t=-10, h=0.55, fa=(-70,-90), ba=(60,80), fl=(100,95), bl=(-40,10)),
               P(t=-12, h=0.55, fa=(-70,-90), ba=(60,80), fl=(105,95), bl=(-40,10)),
               P(t=6, fa=(30,50), ba=(-20,-40), fl=(25,10), bl=(-20,-10))]},
 "rancher": {  # overhead work-glove swing
    "attack": [P(t=-12, fa=(170,160), ba=(160,150)), P(t=6, fa=(150,120), ba=(140,110)),
               P(t=24, fa=(80,60), ba=(70,50), fl=(25,10), bl=(-30,-15)), P(t=20, fa=(60,40), ba=(55,35), fl=(25,10), bl=(-30,-15))]},
 "broker": {
    "sign_swing": [P(t=-10, x=-0.05, fa=(125,115), ba=(115,105)), P(t=-14, x=-0.07, fa=(135,125), ba=(125,115)),
                   P(t=18, x=-0.25, fa=(95,95), ba=(90,90), fl=(30,10), bl=(-35,-20)),
                   P(t=24, x=-0.22, fa=(80,70), ba=(70,60), fl=(30,10), bl=(-35,-20)),
                   P(t=10, x=-0.1, fa=(40,50), ba=(30,40))],
    "charge": [P(t=30, h=0.44, fa=(-50,-60), ba=(-60,-70), fl=(35,10), bl=(-40,-20)),
               P(t=34, h=0.43, fa=(-50,-60), ba=(-60,-70), fl=(-25,-50), bl=(40,5)),
               P(t=30, h=0.44, fa=(-50,-60), ba=(-60,-70), fl=(35,10), bl=(-40,-20)),
               P(t=34, h=0.43, fa=(-50,-60), ba=(-60,-70), fl=(-25,-50), bl=(40,5))],
    "call_in": [P(t=-6, fa=(150,170), ba=(30,60)), P(t=-8, fa=(160,175), ba=(40,70)), P(t=-6, fa=(150,170), ba=(30,60))]},
 "officer": {  # leans out of the patrol car window and sets off flares
    "flare": [P(h=0.40, t=20, fa=(60,60), ba=(40,50)), P(h=0.40, t=24, fa=(110,90), ba=(40,50)), P(h=0.40, t=24, fa=(120,100), ba=(40,50))]},
}
# which base animations each rig needs
BASE = {
 "fighter": ["idle","walk","punch1","punch2","punch3","jump","grab","throw","hurt","knockdown","special"],
 "surfer":  ["idle","walk","hurt","knockdown","grab"],
 "runner":  ["idle","walk","hurt","knockdown","grab"],
 "rancher": ["idle","walk","hurt","knockdown","grab"],
 "broker":  ["idle","walk","hurt","knockdown"],
 "officer": ["idle"],
}

LEN = dict(torso=0.30, neck=0.04, head=0.075, ua=0.16, fa_=0.15, th=0.24, sh=0.23)

def vec(a, up=False):
    r = math.radians(a)
    return (math.sin(r), math.cos(r)) if up else (math.sin(r), -math.cos(r))

def pose_points(p):
    """Return joint coordinates (x right, y up, figure-height units, origin at feet-centre)."""
    hip = (p["x"], p["h"])
    rot = math.radians(p["rot"])
    def rotp(pt):
        dx, dy = pt[0] - hip[0], pt[1] - hip[1]
        return (hip[0] + dx*math.cos(rot) - dy*math.sin(rot), hip[1] + dx*math.sin(rot) + dy*math.cos(rot))
    def add(a, d, l): return (a[0] + vec(d, d is None)[0]*l, a[1] + vec(d)[1]*-1*l * -1)
    def down(a, ang, l): v = vec(ang); return (a[0] + v[0]*l, a[1] + v[1]*l)  # y up, angle from down
    def up_(a, ang, l): v = vec(ang, True); return (a[0] + v[0]*l, a[1] + v[1]*l)
    neck = up_(hip, p["t"], LEN["torso"])
    sh = up_(hip, p["t"], LEN["torso"] * 0.92)
    head = up_(neck, p["t"] * 0.7, LEN["neck"] + LEN["head"])
    j = {"hip": hip, "neck": neck, "head": head}
    for side, a in (("f", p["fa"]), ("b", p["ba"])):
        el = down(sh, a[0], LEN["ua"]); wr = down(el, a[1], LEN["fa_"])
        j[side+"_el"], j[side+"_wr"] = el, wr
    for side, a in (("f", p["fl"]), ("b", p["bl"])):
        kn = down(hip, a[0], LEN["th"]); an = down(kn, a[1], LEN["sh"])
        j[side+"_kn"], j[side+"_an"] = kn, an
    j["sh"] = sh
    return {k: rotp(v) for k, v in j.items()}

def render(p, rig, frame, fig_h):
    cfg = RIGS[rig]; b = cfg["build"]
    W, H = frame["w"], frame["h"]
    img = Image.new("L", (W*SS, H*SS), 0); d = ImageDraw.Draw(img)
    j = pose_points(p)
    ox, base = W/2, H - 1  # feet centre at bottom, 1px above edge
    def px(pt): return ((ox + pt[0]*fig_h)*SS, (base - pt[1]*fig_h)*SS)
    def limb(a, c, w):
        A, C = px(j[a]), px(j[c]); r = w*SS/2
        d.line([A, C], fill=255, width=int(w*SS)); 
        for q in (A, C): d.ellipse([q[0]-r, q[1]-r, q[0]+r, q[1]+r], fill=255)
    lw, tw = 4.5*b*fig_h/72, 11*b*fig_h/72
    for s in ("b",):  # back limbs
        limb("sh", s+"_el", lw); limb(s+"_el", s+"_wr", lw*0.9)
        limb("hip", s+"_kn", lw*1.15); limb(s+"_kn", s+"_an", lw)
    limb("hip", "neck", tw)
    hr = LEN["head"]*fig_h*SS; hc = px(j["head"])
    d.ellipse([hc[0]-hr, hc[1]-hr, hc[0]+hr, hc[1]+hr], fill=255)
    if cfg.get("hat"):
        d.line([(hc[0]-hr*1.5, hc[1]-hr*0.6), (hc[0]+hr*1.5, hc[1]-hr*0.6)], fill=255, width=int(2*SS))
    limb("hip", "f_kn", lw*1.15); limb("f_kn", "f_an", lw)
    limb("sh", "f_el", lw); limb("f_el", "f_wr", lw*0.9)
    # foot nubs
    for s in ("f","b"):
        a = px(j[s+"_an"]); d.line([a, (a[0]+5*SS*b*fig_h/72, a[1])], fill=255, width=int(3*SS))
    if p["prop"] == "sign":  # yard sign: pole from fist, rectangle on top
        w = px(j["f_wr"]); e = px(j["f_el"])
        dx, dy = w[0]-e[0], w[1]-e[1]; n = math.hypot(dx, dy) or 1; dx, dy = dx/n, dy/n
        tip = (w[0]+dx*17*SS*fig_h/88, w[1]+dy*17*SS*fig_h/88)
        d.line([w, tip], fill=255, width=int(2*SS))
        px_, py_ = -dy, dx; sw, sh_ = 11*SS*fig_h/88, 8*SS*fig_h/88
        c = (tip[0]+dx*sh_/2, tip[1]+dy*sh_/2)
        d.polygon([(c[0]+px_*sw+dx*sh_, c[1]+py_*sw+dy*sh_), (c[0]-px_*sw+dx*sh_, c[1]-py_*sw+dy*sh_),
                   (c[0]-px_*sw-dx*sh_, c[1]-py_*sw-dy*sh_), (c[0]+px_*sw-dx*sh_, c[1]+py_*sw-dy*sh_)], fill=255)
    return img.resize((W, H), Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)

CAR_FRAME = {"w": 128, "h": 96}   # sedan side view is wider than a fighter frame; 96 clipped it at the right edge

def car_frame(frame):
    """Patrol-car silhouette (generic sedan block, no real brand) for the officer special."""
    W, H = frame["w"], frame["h"]; img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 52, W-4, 78], 6, fill=255)          # body
    d.polygon([(22, 52), (32, 34), (W-34, 34), (W-20, 52)], fill=255)  # cabin
    for cx in (24, W-24): d.ellipse([cx-9, 68, cx+9, 90], fill=255)
    d.rectangle([W//2-8, 28, W//2+8, 34], fill=255)             # light bar
    return img

def main():
    os.makedirs(OUT, exist_ok=True); manifest = {}
    for rig, cfg in RIGS.items():
        fr = cfg["frame"]; fig_h = SPEC["boss_frame" if rig == "broker" else "sprite_frame"]["value"]["figure_height"]
        anims = {n: ANIMS[n] for n in BASE[rig]}; anims.update(EXTRA.get(rig, {}))
        d = os.path.join(OUT, rig); os.makedirs(d, exist_ok=True)
        manifest[rig] = {"frame": [fr["w"], fr["h"]], "figure_height": fig_h, "anims": {}}
        if rig == "officer": anims["car"] = None
        for name, poses in anims.items():
            afr = CAR_FRAME if poses is None else fr          # the car prop gets its own, wider frame
            frames = [car_frame(afr)] if poses is None else [render(p, rig, fr, fig_h) for p in poses]
            n = len(frames)
            if poses is None: manifest[rig].setdefault("anim_frames", {})[name] = [afr["w"], afr["h"]]
            strip = Image.new("L", (afr["w"]*n, afr["h"]), 0)
            for i, f in enumerate(frames): strip.paste(f, (i*afr["w"], 0))
            strip.convert("1").save(os.path.join(d, f"{name}_mask.png"))
            vis = Image.new("RGB", strip.size, (90, 90, 90)); vis.paste((255,255,255), mask=strip)
            dv = ImageDraw.Draw(vis)
            for i in range(n): dv.line([(i*afr["w"], 0), (i*afr["w"], afr["h"])], fill=(60,60,200))
            vis.save(os.path.join(d, f"{name}.png"))
            manifest[rig]["anims"][name] = n
    json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    print(json.dumps({r: m["anims"] for r, m in manifest.items()}))

if __name__ == "__main__":
    main()
