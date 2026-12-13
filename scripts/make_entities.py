#!/usr/bin/env python3
"""Phase 6b: slice the phase 6 sprite sheets into per-frame GIFs on the level palette and write the OpenBOR entity files.

  .tools/venv/bin/python scripts/make_entities.py

Reads assets-src/sprites/sheets (git-ignored) and assets-src/plates/plates.json (the level palette), writes
module/data/chars/<name>/*.gif + <name>.txt, module/data/scripts/anim.c and module/data/models.txt. The output is committed so
the Pages CI build (which has no assets-src) still has the fighters. All art is the project's own (phase 6); nothing from any game.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHEETS = ROOT / "assets-src" / "sprites" / "sheets"
CH = ROOT / "module" / "data" / "chars"
PAL = json.load(open(ROOT / "assets-src" / "plates" / "plates.json"))["palette"]   # 32 entries, index 0 = transparent magenta

PAL_FLAT = [c for rgb in PAL for c in rgb] + [0, 0, 0] * (256 - len(PAL))
# quantize against the 31 real colours only, so no opaque pixel lands on index 0 (transparent)
_flat31 = [c for rgb in PAL[1:] for c in rgb]
_flat31 += _flat31[-3:] * (256 - 31)
P31 = Image.new("P", (1, 1)); P31.putpalette(_flat31)

def to_level_palette(rgba):
    """RGBA -> indexed image on the level palette; alpha 0 -> index 0."""
    a = np.asarray(rgba)
    q = np.asarray(Image.fromarray(a[..., :3]).quantize(palette=P31, dither=Image.NONE)).astype(np.uint8) + 1
    q[a[..., 3] == 0] = 0
    im = Image.fromarray(q, "P"); im.putpalette(PAL_FLAT)
    return im

def save_gif(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "GIF", optimize=False, transparency=0)

def nearest(rgb):
    return min((sum((a - b) ** 2 for a, b in zip(rgb, c)), i) for i, c in enumerate(PAL) if i)[1]


# ---- hitboxes follow the sprites (wo-3) ----
# body box per frame: the torso, i.e. silhouette columns holding at least BODY_COL of the tallest column (thin limbs trimmed).
# attack box per active frame: from the body's right edge back-off to the silhouette's far right, rows of the pixels out there.
BODY_COL = 0.2
def _mask(path):
    return np.asarray(Image.open(path)) != 0

def silhouette_bbox(m):
    ys, xs = np.where(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else (0, 0, 0, 0)

def body_box(m):
    """x y w h of the torso/legs mass of mask m."""
    cols = m.sum(0)
    keep = np.where(cols >= BODY_COL * cols.max())[0]
    x0, x1 = int(keep.min()), int(keep.max()) + 1
    ys = np.where(m[:, x0:x1].any(1))[0]
    return x0, int(ys.min()), x1 - x0, int(ys.max()) + 1 - int(ys.min())

def reach_box(m, arm=22, tip=8, pad=3):
    """x y w h of the striking limb: the rightmost `tip` columns of the silhouette above the feet (rows of the fist, +-pad),
    reaching back `arm` px. Falls back to None when the fighter has nothing out past the torso."""
    sx0, sy0, sx1, sy1 = silhouette_bbox(m)
    upper = m.copy(); upper[sy0 + int(0.65 * (sy1 - sy0)):] = False      # ignore the legs and feet
    ux0, uy0, ux1, uy1 = silhouette_bbox(upper)
    bx, by, bw, bh = body_box(m)
    if ux1 - (bx + bw) < 4:
        return None
    ys = np.where(upper[:, ux1 - tip:ux1].any(1))[0]
    y0, y1 = max(int(ys.min()) - pad, 0), int(ys.max()) + 1 + pad
    return ux1 - arm, y0, arm, y1 - y0

def charge_box(m):
    """Shoulder charge: the front half of the torso box."""
    bx, by, bw, bh = body_box(m)
    return bx + bw // 2, by, bw - bw // 2 + 6, bh

def slice_sheet(cast, anim, out):
    """Cut sheets/<cast>/<anim>.png into frames (frame width from sprites.json); returns file names."""
    meta = json.load(open(ROOT / "assets-src" / "sprites" / "sprites.json"))["sheets"][f"{cast}/{anim}"]
    w, h = meta["frame"]
    rgba = Image.open(SHEETS / cast / f"{anim}.png").convert("RGBA")
    names = []
    for i in range(meta["frames"]):
        nm = f"{anim}{i}.gif"
        save_gif(to_level_palette(rgba.crop((i * w, 0, (i + 1) * w, h))), out / nm)
        names.append(nm)
    return names

# ---- speech bubble ("Locals only!") drawn in the level palette ----
def make_bubble(out):
    ink, paper = nearest((35, 20, 44)), nearest((241, 234, 222))
    w, h = 84, 26
    im = Image.new("P", (w, h), 0); im.putpalette(PAL_FLAT)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 7], 4, fill=paper, outline=ink)
    d.polygon([(10, h - 8), (22, h - 8), (12, h - 1)], fill=paper, outline=ink)
    d.line([(11, h - 8), (21, h - 8)], fill=paper)
    txt = Image.new("L", (w, h), 0)
    ImageDraw.Draw(txt).text((w // 2, (h - 6) // 2), "LOCALS ONLY!", fill=255, font=ImageFont.load_default(size=9), anchor="mm")
    t = np.asarray(txt) > 110
    px = im.load()
    for y in range(h):
        for x in range(w):
            if t[y, x]: px[x, y] = ink
    pad = 70   # the bubble hangs this far above the anchor point (the entity's feet); the engine ignored the spawn height
    full = Image.new("P", (w, h + pad), 0); full.putpalette(PAL_FLAT); full.paste(im, (0, 0))
    save_gif(full, out / "bubble0.gif")

# ---- entity text ----
def anim(name, frames, delay, off, body=None, attacks=None, extra=(), loop=0, per_frame=None):
    """frames: gif paths. body: truthy -> per-frame torso bbox from the sprite. attacks: {frame_index: 'dmg [drop]'} (box from the
    sprite's reach on that frame). per_frame: {i: [lines before frame]}"""
    L = [f"anim {name}", f"\tloop\t{loop}", f"\tdelay\t{delay}", f"\toffset\t{off[0]} {off[1]}"]
    L += [f"\t{e}" for e in extra]
    cur = None
    for i, fr in enumerate(frames):
        m = _mask(ROOT / "module" / fr)
        if body:
            L.append("\tbbox\t%d %d %d %d" % body_box(m))
        want = (attacks or {}).get(i)
        rb = None
        if want:
            rb = charge_box(m) if want.startswith("B ") else reach_box(m)
            want = want.removeprefix("B ")
        line = "attack\t%d %d %d %d %s" % (*rb, want) if rb else "attack\t0 0 0 0 0"
        if line != cur and (rb or cur):
            L.append("\t" + line)
            cur = line if rb else None
        for ln in (per_frame or {}).get(i, []):
            L.append(f"\t{ln}")
        L.append(f"\tframe\t{fr}")
    return "\n".join(L) + "\n\n"

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)

F96 = (48, 95)       # feet anchor in a 96x96 frame
BODY = "30 22 36 72"
def frames_of(cast, anims):
    out = CH / cast
    return {a: [f"data/chars/{cast}/{n}" for n in slice_sheet(cast, a, out)] for a in anims}

def build_fighter(cast, name):
    out = CH / cast
    f = frames_of(cast, ("idle", "walk", "punch1", "punch2", "punch3", "jump", "grab", "throw", "hurt", "knockdown", "special"))
    idle = Image.open(SHEETS / cast / "idle.png").convert("RGBA").crop((0, 0, 96, 96))
    save_gif(to_level_palette(idle.crop((24, 6, 72, 54)).resize((32, 32), Image.NEAREST)), out / "icon.gif")
    T = [f"name\t{name}", "health\t100", "speed\t10", "type\tplayer", "shadow\t1", "nolife\t1", f"icon\tdata/chars/{cast}/icon.gif",
         "mp\t100", "jumpheight\t3.5", "atchain\t1 2 3", "grabdistance\t34", "animationscript\tdata/scripts/anim.c", ""]
    s = "\n".join(T) + "\n"
    s += anim("idle", f["idle"], 14, F96, BODY, loop=1)
    s += anim("walk", f["walk"], 8, F96, BODY, loop=1)
    s += anim("attack1", f["punch1"], 9, F96, BODY, {1: "6"}, extra=["sound\tdata/sounds/hit.wav"])
    s += anim("attack2", f["punch2"], 9, F96, BODY, {1: "8"}, extra=["sound\tdata/sounds/hit.wav"])
    s += anim("attack3", f["punch3"], 9, F96, BODY, {2: "12 1"}, extra=["sound\tdata/sounds/knockdown.wav"])
    s += anim("jump", f["jump"], 10, F96, BODY)
    s += anim("jumpattack", [f["punch2"][1]], 20, F96, BODY, {0: "8 1"})
    s += anim("grab", f["grab"], 10, F96, BODY, extra=["sound\tdata/sounds/grab.wav"])
    s += anim("grabattack", [f["punch1"][1], f["punch1"][0]], 8, F96, BODY, {0: "5"}, extra=["sound\tdata/sounds/hit.wav"])
    s += anim("throw", f["throw"], 8, F96, BODY, extra=["throwframe\t2", "sound\tdata/sounds/knockdown.wav"])
    s += anim("pain", f["hurt"], 8, F96, BODY)
    s += anim("fall", f["knockdown"][:4], 9, F96, extra=["sound\tdata/sounds/knockdown.wav"])
    s += anim("rise", [f["knockdown"][3], f["knockdown"][4]], 12, F96, BODY)
    s += anim("special", f["special"], 14, F96, extra=["energycost\t100", "sound\tdata/sounds/special.wav"], per_frame={0: ["@cmd\tcallpatrol"]})
    write(out / f"{cast}.txt", s)

def build_enemy(cast, name, health, speed, atk_dmg, shout=False):
    f = frames_of(cast, ("idle", "walk", "hurt", "knockdown", "grab", "attack") + (("shout",) if shout else ()))
    T = [f"name\t{name}", f"health\t{health}", f"speed\t{speed}", "type\tenemy", "shadow\t1", "aggression\t60",
         "animationscript\tdata/scripts/anim.c"]
    s = "\n".join(T) + "\n\n"
    s += anim("idle", f["idle"], 14, F96, BODY, loop=1)
    s += anim("walk", f["walk"], 9, F96, BODY, loop=1)
    s += anim("attack1", f["attack"], 8, F96, BODY, {1: f"{atk_dmg}", 2: f"{atk_dmg}"}, extra=["sound\tdata/sounds/whiff.wav"])
    s += anim("pain", f["hurt"], 8, F96, BODY)
    s += anim("grabbed", f["grab"], 10, F96, BODY)
    s += anim("fall", f["knockdown"][:4], 9, F96)
    s += anim("rise", [f["knockdown"][3], f["knockdown"][4]], 12, F96, BODY)
    s += anim("death", f["knockdown"][:4], 9, F96)
    if shout:   # plays once as the surfer enters; the bubble is spawned from frame 0
        s += anim("spawn", f["shout"], 18, F96, BODY, per_frame={0: ["@cmd\tbubble"]})
    write(CH / cast / f"{cast}.txt", s)

F128 = (64, 127)
BBODY = "40 28 48 96"
def build_broker():
    out = CH / "broker"
    f = frames_of("broker", ("idle", "walk", "hurt", "knockdown", "sign_swing", "charge", "call_in"))
    idle = Image.open(SHEETS / "broker" / "idle.png").convert("RGBA").crop((0, 0, 128, 128))
    save_gif(to_level_palette(idle.crop((36, 14, 92, 70)).resize((32, 32), Image.NEAREST)), out / "icon.gif")
    T = ["name\tBroker", "health\t300", "speed\t7", "type\tenemy", "shadow\t1", "aggression\t80", "nodrop\t1",
         "animationscript\tdata/scripts/anim.c", "icon\tdata/chars/broker/icon.gif"]
    s = "\n".join(T) + "\n\n"
    s += anim("idle", f["idle"], 14, F128, BBODY, loop=1)
    s += anim("walk", f["walk"], 9, F128, BBODY, loop=1)
    s += anim("attack1", f["sign_swing"], 8, F128, BBODY, {2: "14 1", 3: "14 1"})   # sign swing (haymaker)
    s += anim("attack2", f["charge"], 6, F128, BBODY, {1: "B 12 1", 2: "B 12 1", 3: "B 12 1"},
              per_frame={1: ["move\t5"], 2: ["move\t5"], 3: ["move\t3"]})                                    # shoulder charge
    s += anim("attack3", f["call_in"], 14, F128, BBODY, per_frame={1: ["@cmd\tcallin"]})                     # calls in two enemies
    s += anim("pain", f["hurt"], 8, F128, BBODY)
    s += anim("fall", f["knockdown"][:4], 9, F128)
    s += anim("rise", [f["knockdown"][3], f["knockdown"][4]], 12, F128, BBODY)
    s += anim("death", f["knockdown"][:4], 9, F128)
    write(out / "broker.txt", s)

def build_patrol():
    out = CH / "patrol"
    car = slice_sheet("officer", "car", out)[0]
    idle = slice_sheet("officer", "idle", out)
    flare = slice_sheet("officer", "flare", out)
    p = lambda n: f"data/chars/patrol/{n}"
    s = "name\tPatrol\ntype\tnone\nshadow\t0\nspeed\t10\nanimationscript\tdata/scripts/anim.c\n\n"
    # the car rolls in from the left, stops, the officer leans out and the flares go off (flares() knocks every enemy down)
    s += "anim idle\n\tloop\t0\n\toffset\t64 95\n\tdelay\t5\n"
    for _ in range(22):
        s += f"\tmove\t6\n\tframe\t{p(car)}\n"
    s += "\tmove\t0\n\toffset\t48 95\n\tdelay\t10\n"
    s += f"\tframe\t{p(idle[0])}\n\t@cmd\tflares 30\n\tframe\t{p(flare[0])}\n\tframe\t{p(flare[1])}\n\tframe\t{p(flare[2])}\n\tframe\t{p(idle[1])}\n"
    s += f"\t@cmd\tpatrolgone\n\tframe\t{p(idle[2])}\n"
    write(out / "patrol.txt", s)

def build_bubble():
    out = CH / "bubble"
    make_bubble(out)
    write(out / "bubble.txt", "name\tBubble\ntype\tnone\nshadow\t0\nlifespan\t2\n\nanim idle\n\tloop\t0\n\tdelay\t90\n\toffset\t42 95\n\tframe\tdata/chars/bubble/bubble0.gif\n")

ANIM_C = r'''// Phase 6b animation scripts (original). Called from `@cmd` lines in the entity files.

// spawn helper: spawns the named model at x, z, height a and returns it
void spawn01(char name, float x, float z, float a)
{
	void vSpawn;
	clearspawnentry();
	setspawnentry("name", name);
	vSpawn = spawn();
	changeentityproperty(vSpawn, "position", x, z, a);
	return vSpawn;
}

// Knocks every enemy on screen down (bosses take a fixed share instead). Called by the Patrol entity at the flare frame.
void flares(int dmg)
{
	void self = getlocalvar("self");
	int n = openborvariant("ent_max");
	int i;
	for (i = 0; i < n; i++)
	{
		void e = getentity(i);
		if (getentityproperty(e, "exists") == 0) continue;
		if (getentityproperty(e, "type") != openborconstant("TYPE_ENEMY")) continue;
		if (getentityproperty(e, "health") <= 0) continue;
		int d = dmg;
		if (getentityproperty(e, "boss") == 1) d = 30;
		damageentity(e, self, d, 1, openborconstant("ATK_NORMAL"));
	}
}

// The car drives off once the officer is done.
void patrolgone()
{
	void self = getlocalvar("self");
	killentity(self);
}

// The Volunteer special: the fighter spawns the Patrol entity at the left of the screen.
void callpatrol()
{
	void self = getlocalvar("self");
	int x = openborvariant("xpos");
	int z = getentityproperty(self, "z");
	void p = spawn01("Patrol", x - 60, z, 0);
	changeentityproperty(p, "direction", 1);
}

// "Locals only!" bubble over a surfer.
void bubble()
{
	void self = getlocalvar("self");
	int x = getentityproperty(self, "x");
	int z = getentityproperty(self, "z");
	void b = spawn01("Bubble", x + 10, z, 0);
	changeentityproperty(b, "direction", 1);
}

// The Broker calls in two surfers, once, when his health is half gone.
void callin()
{
	void self = getlocalvar("self");
	if (getglobalvar("calledin") != NULL()) return;
	if (getentityproperty(self, "health") > getentityproperty(self, "maxhealth") / 2) return;
	setglobalvar("calledin", 1);
	int x = getentityproperty(self, "x");
	int z = getentityproperty(self, "z");
	spawn01("Surfer", x - 90, z, 0);
	spawn01("Surfer", x + 90, z, 0);
}
'''

MODELS = """# Locals Only: roster. Fighter/enemy art is generated by scripts/make_entities.py from the phase 6 sprites.
maxplayers 1
load	Sterling	data/chars/sterling/sterling.txt
load	Juniper		data/chars/juniper/juniper.txt
load	Surfer		data/chars/surfer/surfer.txt
load	Runner		data/chars/runner/runner.txt
load	Rancher		data/chars/rancher/rancher.txt
load	Broker		data/chars/broker/broker.txt
load	Patrol		data/chars/patrol/patrol.txt
load	Bubble		data/chars/bubble/bubble.txt
load	Dummy		data/chars/dummy/dummy.txt
load	TestBoss	data/chars/testboss/testboss.txt
load	Biter		data/chars/biter/biter.txt
"""

if __name__ == "__main__":
    build_fighter("sterling", "Sterling")
    build_fighter("juniper", "Juniper")
    build_enemy("surfer", "Surfer", 30, 8, 6, shout=True)
    build_enemy("runner", "Runner", 24, 12, 5)
    build_enemy("rancher", "Rancher", 45, 6, 9)
    build_broker()
    build_patrol()
    build_bubble()
    write(ROOT / "module" / "data" / "scripts" / "anim.c", ANIM_C)
    write(ROOT / "module" / "data" / "models.txt", MODELS)
    print("entities written")
