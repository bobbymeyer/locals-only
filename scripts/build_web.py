#!/usr/bin/env python3
"""Build the browser bundle: web/vendor engine files + module/ (text) + generated placeholder art.

  scripts/build_web.py            -> build/web        (release: Spike set only)
  scripts/build_web.py --debug    -> build/web-debug  (debug: boss-start level, invincible hero; never shipped)

Run with .tools/venv/bin/python (needs Pillow). Placeholder art is drawn here, nothing is copied from any game.
"""
import argparse, io, os, shutil, subprocess, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TITLE = "Locals Only"

def gif(im, path, duration=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    kw = {"duration": duration} if duration else {}   # a single-frame GIF with no duration flashes for one frame
    im.save(path, "GIF", optimize=False, transparency=0, **kw)  # optimize=False keeps palette indices

# One shared palette for every sprite and plate (OpenBOR's 8-bit screen takes its palette from the level art).
# idx: 0 transparent, 1 sky, 2 sky low, 3 wall, 4 floor, 5 window, 6 Sterling, 7 dummy, 8 boss, 9 dark, 10 white, 11 Juniper, 12 biter
PAL = [(0, 0, 0), (90, 160, 220), (120, 190, 240), (120, 100, 80), (70, 70, 80), (255, 255, 255),
       (255, 0, 255), (0, 200, 0), (255, 140, 0), (30, 30, 30), (255, 255, 255), (0, 200, 200), (200, 40, 40)]
def new_p(size):
    im = Image.new("P", size, 0)
    im.putpalette([c for rgb in PAL for c in rgb] + [0, 0, 0] * (256 - len(PAL)))
    return im

def block(w, h, ci):
    im = new_p((w, h))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=ci)
    d.rectangle([w // 2, h // 8, w - 4, h // 8 + 3], fill=10)
    return im

def font_sheet():
    im = Image.new("P", (144, 144), 0)
    im.putpalette([0, 0, 0, 255, 255, 255, 180, 180, 180] + [0, 0, 0] * 253)
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default(size=8)
    for c in range(32, 127):
        x, y = (c % 16) * 9, (c // 16) * 9
        d.text((x + 1, y), chr(c), fill=1, font=f)
    # threshold anti-aliased pixels to the two palette colours
    px = im.load()
    for yy in range(144):
        for xx in range(144):
            if px[xx, yy] not in (0, 1):
                px[xx, yy] = 1 if px[xx, yy] > 100 else 0
    return im

# Placeholder flow cards (320x240, shared palette). Text is final copy; art is replaced in phase 7b polish if time allows.
# name: (ground palette index, lines). Each card has its own ground colour so scripts/check_flow.mjs can tell them apart.
SCENES = {
    "splash": (9, ["LOCALS ONLY", "", "A gag brawler. Two tourists. One avenue.", "", "(original game, made with OpenBOR)", "", "Press Enter."]),
    "street": (3, ["OJAI AVENUE", "", "Weekend getaway. Parking is a rumor."]),
    "ending": (11, ["WEEKEND OVER", "", "Sterling and Juniper drive back to LA.", "Nobody tells them about the 101."]),
    "gameover": (12, ["GAME OVER", "", "The locals win this one.", "Press Enter."]),
    "howto": (9, ["CONTROLS", "", "Arrows: move", "A: punch   S: kick", "D: jump   F: special", "Enter: start / pause", "", "Press Enter."]),
}
HOLD_CARDS = ("splash", "howto", "gameover")   # wait for a key; the others time out after 3 s
def card(ground, lines):
    im = new_p((320, 240)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 319, 239], fill=ground)
    f = ImageFont.load_default(size=12)
    for i, l in enumerate(lines):
        d.text((160, 60 + i * 20), l, fill=10, font=f, anchor="mm")
    return im

def make_art(dst):
    s = dst / "data"
    for n in ("font", "font2", "font3", "font4", "font5", "font6", "font7", "font8"):
        gif(font_sheet(), s / "sprites" / f"{n}.gif")
    sh = new_p((26, 10))
    ImageDraw.Draw(sh).ellipse([0, 0, 25, 9], fill=9)
    for i in range(1, 7):
        gif(sh, s / "sprites" / f"shadow{i}.gif")
    # hero: magenta block, 32x64 frames; boss: 64x96 orange; dummy: green
    for name, w, h, col, frames in (
        ("biter", 32, 64, 12, ("idle1",)),
        ("dummy", 32, 64, 7, ("idle1",)),
        ("testboss", 64, 96, 8, ("idle1",)),
    ):
        for i, fr in enumerate(frames):
            im = block(w, h, col)
            if fr.startswith("walk") or fr == "idle2":
                ImageDraw.Draw(im).rectangle([2, h - 6 - (i % 3) * 2, w - 3, h - 1], fill=9)
            gif(im, s / "chars" / name / f"{fr}.gif")
    for n, (ground, lines) in SCENES.items():
        gif(card(ground, lines), s / "scenes" / f"{n}.gif", duration=60000 if n in HOLD_CARDS else 3000)
    for n, label in (("logo", "LOCALS ONLY"), ("titleb", "LOCALS ONLY"), ("title", "LOCALS ONLY"), ("select", "SELECT"), ("loading", "LOADING"),
                     ("complete", "COMPLETE"), ("hiscore", "HI SCORES"), ("unlockbg", "")):
        # Light ground, dark text: the engine draws menu and select text dark, so a dark ground hides it (docs/engine-notes.md).
        im = Image.new("P", (320, 240), 1); im.putpalette([0, 0, 0, 235, 225, 190, 20, 20, 40] + [0, 0, 0] * 253)
        ImageDraw.Draw(im).text((160, 40), label, fill=2, font=ImageFont.load_default(size=16), anchor="mm")
        if n == "select":
            # the engine draws only the sprite on this screen, so the choice and the keys are baked in (phase 10 verifier finding)
            dd = ImageDraw.Draw(im); ft = ImageFont.load_default(size=12)
            dd.text((160, 80), "Pick your tourist:  STERLING  or  JUNIPER", fill=2, font=ft, anchor="mm")
            dd.text((160, 100), "Left / Right: switch      Enter: pick", fill=2, font=ft, anchor="mm")
        gif(im, s / "bgs" / f"{n}.gif")
    # background: sky gradient (bglayer) and a 640x240 street panel
    sky = new_p((320, 240))
    d = ImageDraw.Draw(sky); d.rectangle([0, 0, 319, 239], fill=1); d.rectangle([0, 120, 319, 239], fill=2)
    gif(sky, s / "bgs" / "test" / "sky.gif")
    pan = new_p((640, 240))
    d = ImageDraw.Draw(pan)
    d.rectangle([0, 0, 639, 239], fill=2)
    d.rectangle([0, 160, 639, 239], fill=4)      # floor band (engine default lane starts at y 160)
    for x in range(0, 640, 128):                 # facade blocks and grid marks so scrolling is visible
        d.rectangle([x + 8, 30, x + 112, 160], fill=3)
        d.rectangle([x + 24, 50, x + 48, 90], fill=5)
    gif(pan, s / "bgs" / "test" / "panel.gif")
    # format probes (phase 1 notes): a truecolor PNG layer and an ogg track, to see what the build accepts
    tc = new_p((320, 40)); ImageDraw.Draw(tc).rectangle([0, 0, 319, 39], fill=8)
    (s / "bgs" / "test").mkdir(parents=True, exist_ok=True); tc.save(s / "bgs" / "test" / "truecolor.png")
    (s / "music").mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-ac", "2", "-c:a", "vorbis", "-strict", "-2", str(s / "music" / "probe.ogg")], check=True)

LEVELS_DEBUG = """# DEBUG BUILD ONLY. Never shipped.
set	Debug
skipselect	Sterling
file	data/levels/debug_boss.txt
"""
DEBUG_LEVEL = """# Starts at the boss: spawns the boss at once, ends when it is down.
bglayer	data/bgs/test/sky.gif	0.5 0 0 0 0 0 -1 1 0 0 0 0 0 0 1 0 0
panel	data/bgs/test/panel.gif
order	a
music	data/music/boss.ogg
spawn1	40 200 0

spawn	TestBoss
boss	1
health	60
coords	300 200
at	0
"""

MUSIC = {"title": "remix", "ojai": "ojai", "boss": "boss", "round_start": "round_start",
         "round_clear": "round_clear", "game_over": "game_over"}
SFX = ("hit", "whiff", "grab", "knockdown", "special")

def install_audio(stage):
    """Phase 7c: audio/*.ogg -> data/music (title is the engine's menu track remix.ogg) and data/sounds."""
    a = ROOT / "audio"
    (stage / "data" / "music").mkdir(parents=True, exist_ok=True)
    (stage / "data" / "sounds").mkdir(parents=True, exist_ok=True)
    for cue, dst in MUSIC.items():
        shutil.copy(a / f"{cue}.ogg", stage / "data" / "music" / f"{dst}.ogg")
    # Sound effects ship as .wav: this build's sample loader rejects .ogg ("sound_load_sample can't load sample"), only music takes .ogg.
    for cue in SFX:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a / f"{cue}.ogg"), "-ac", "1", "-ar", "44100", "-acodec", "pcm_s16le",
                        str(stage / "data" / "sounds" / f"{cue}.wav")], check=True)

FLOW_WIN = """# FLOW CHECK BUILD ONLY. One short panel, no enemies: the level ends at once, then the ending card plays.
set	Flow
lives	1
credits	0
file	data/levels/flow_win.txt
scene	data/scenes/ending.txt
"""
FLOW_WIN_LEVEL = """bglayer	data/bgs/test/sky.gif	0.5 0 0 0 0 0 -1 1 0 0 0 0 0 0 1 0 0
panel	data/bgs/test/panel.gif
order	a
updatescript	data/scripts/flowwin.c
music	data/music/ojai.ogg
spawn1	40 200 0

spawn	Dummy
coords	260 200
at	0
"""
FLOW_LOSE = """# FLOW CHECK BUILD ONLY. Weak hero, a biter on the first frame: the hero dies and game over plays.
set	Flow
lives	1
credits	0
file	data/levels/flow_lose.txt
"""
FLOW_LOSE_LEVEL = """bglayer	data/bgs/test/sky.gif	0.5 0 0 0 0 0 -1 1 0 0 0 0 0 0 1 0 0
panel	data/bgs/test/panel.gif
order	a
updatescript	data/scripts/card.c
music	data/music/ojai.ogg
spawn1	40 200 0

spawn	Biter
coords	70 200
at	0
"""

FLOW_WIN_SCRIPT = """// FLOW CHECK BUILD ONLY. Shows the street card, then removes the Dummy ~10 s later so the level ends and the ending card can be reached.
void main()
{
    int n = getlocalvar("n");
    if (n == NULL())
    {
        playgif("data/scenes/street.gif", 0, 0, 0);
        n = 0;
    }
    n++;
    setlocalvar("n", n);
    if (n == 600)
    {
        int i;
        for (i = 0; i < openborvariant("ent_max"); i++)
        {
            void e = getentity(i);
            if (getentityproperty(e, "exists") && getentityproperty(e, "type") == openborconstant("TYPE_ENEMY"))
            {
                killentity(e);
            }
        }
    }
}
"""

ROSTER_SET = """# ROSTER CHECK BUILD ONLY (phase 6b). Never shipped.
set	Roster
skipselect	__HERO__
file	data/levels/roster.txt
"""
# One arena: a Surfer (shouts, with the bubble), a Runner, a Rancher, then the Broker. Low health so a few punches kill.
ROSTER_LEVEL = """bglayer	data/bgs/test/sky.gif	0.5 0 0 0 0 0 -1 1 0 0 0 0 0 0 1 0 0
panel	data/bgs/test/panel.gif
order	a
updatescript	data/scripts/roster.c
music	data/music/ojai.ogg
spawn1	40 200 0

spawn	Surfer
health	12
coords	150 200
at	0

spawn	Runner
health	12
coords	240 190
at	0

spawn	Rancher
health	12
coords	300 210
at	0

spawn	Broker
boss	1
health	40
coords	420 200
at	0
"""

ROSTER_SCRIPT = """// ROSTER CHECK BUILD ONLY. Logs every entity's name, health and animation id once a second so scripts/check_roster.mjs can see damage and death.
void main()
{
    int n = getlocalvar("n");
    if (n == NULL()) { n = 0; }
    n++;
    setlocalvar("n", n);
    if (n % 15 == 0)
    {
        int i;
        for (i = 0; i < openborvariant("ent_max"); i++)
        {
            void e = getentity(i);
            if (getentityproperty(e, "exists"))
            {
                log("ROSTER " + n + " " + getentityproperty(e, "name") + " hp=" + getentityproperty(e, "health") + " anim=" + getentityproperty(e, "animationid") + " x=" + getentityproperty(e, "x") + "\\n");
            }
        }
    }
}
"""

COMBO_SET = """# COMBO CHECK BUILD ONLY (wo-2). Never shipped.
set	Combo
skipselect	__HERO__
file	data/levels/combo.txt
"""
# One tough Dummy-like Rancher standing next to the hero, so a scripted A-A-A chain can land all three hits.
COMBO_LEVEL = """bglayer	data/bgs/test/sky.gif	0.5 0 0 0 0 0 -1 1 0 0 0 0 0 0 1 0 0
panel	data/bgs/test/panel.gif
order	a
updatescript	data/scripts/combo.c
music	data/music/ojai.ogg
spawn1	40 200 0

spawn	Rancher
health	200
coords	__RX__ 232
at	0
"""
COMBO_SCRIPT = """// COMBO CHECK BUILD ONLY. Logs the player's and the Rancher's animation id every update frame it changes, and the id constants once.
void main()
{
    int n = getlocalvar("n");
    if (n == NULL()) { n = 0; }
    n++;
    setlocalvar("n", n);
    if (n == 1)
    {
        log("COMBOIDS a1=" + openborconstant("ANI_ATTACK1") + " a2=" + openborconstant("ANI_ATTACK2") + " a3=" + openborconstant("ANI_ATTACK3") + " fall=" + openborconstant("ANI_FALL") + " pain=" + openborconstant("ANI_PAIN") + " idle=" + openborconstant("ANI_IDLE") + " jumpattack=" + openborconstant("ANI_JUMPATTACK") + " back=" + openborconstant("ANI_ATTACKBACKWARD") + "\\n");
    }
    int i;
    for (i = 0; i < openborvariant("ent_max"); i++)
    {
        void e = getentity(i);
        if (getentityproperty(e, "exists"))
        {
            int a = getentityproperty(e, "animationid");
            int h = getentityproperty(e, "health");
            if (getentityproperty(e, "name") == "Rancher" && (a == openborconstant("ANI_IDLE") || a == openborconstant("ANI_WALK")))
            {
                changeentityproperty(e, "position", 70, 232);   // the target stays put while standing; a knockdown still carries it away
            }
            void key = "k" + i;
            void last = getlocalvar(key);
            void cur = a + "/" + h;
            if (last != cur)
            {
                setlocalvar(key, cur);
                log("COMBO " + n + " " + getentityproperty(e, "name") + " anim=" + a + " hp=" + h + " x=" + getentityproperty(e, "x") + " z=" + getentityproperty(e, "z") + "\\n");
            }
        }
    }
}
"""

OJAI_SET = """# OJAI CHECK BUILD ONLY (phase 7). Never shipped. The real level, an invincible Sterling, a script that logs scroll and entities.
set	OjaiCheck
skipselect	Sterling
z	168 224
file	data/levels/ojai.txt
"""
OJAI_SCRIPT = """// OJAI CHECK BUILD ONLY. Logs the camera x and every entity's name, health and x four times a second so scripts/check_level.mjs can follow the run.
void main()
{
    int n = getlocalvar("n");
    if (n == NULL()) { n = 0; }
    n++;
    setlocalvar("n", n);
    if (n % 15 == 0)
    {
        int i;
        log("OJAI " + n + " cam xpos=" + openborvariant("xpos") + "\\n");
        for (i = 0; i < openborvariant("ent_max"); i++)
        {
            void e = getentity(i);
            if (getentityproperty(e, "exists"))
            {
                log("OJAI " + n + " " + getentityproperty(e, "name") + " hp=" + getentityproperty(e, "health") + " x=" + getentityproperty(e, "x") + " z=" + getentityproperty(e, "z") + "\\n");
            }
        }
    }
}
"""

def build(debug):
    variant = debug if isinstance(debug, str) else None
    debug = debug is True
    out = ROOT / "build" / (f"web-flow-{variant}" if variant else "web-debug" if debug else "web")
    if out.exists():
        shutil.rmtree(out)
    stage = ROOT / "build" / ("stage-debug" if debug else f"stage-flow-{variant}" if variant else "stage")
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(ROOT / "module" / "data", stage / "data")
    make_art(stage)
    install_audio(stage)
    if debug:
        (stage / "data" / "levels.txt").write_text(LEVELS_DEBUG)
        (stage / "data" / "levels" / "debug_boss.txt").write_text(DEBUG_LEVEL)
        hero = stage / "data" / "chars" / "sterling" / "sterling.txt"
        hero.write_text(hero.read_text().replace("health\t100\n", "health\t100000\n"))
    if variant == "roster":
        (stage / "data" / "levels.txt").write_text(ROSTER_SET.replace("__HERO__", os.environ.get("ROSTER_HERO", "Sterling")))
        (stage / "data" / "levels" / "roster.txt").write_text(ROSTER_LEVEL)
        (stage / "data" / "scripts" / "roster.c").write_text(ROSTER_SCRIPT)
    elif variant == "combo":
        (stage / "data" / "levels.txt").write_text(COMBO_SET.replace("__HERO__", os.environ.get("ROSTER_HERO", "Sterling")))
        (stage / "data" / "levels" / "combo.txt").write_text(COMBO_LEVEL.replace("__RX__", os.environ.get("COMBO_RX", "70")))
        (stage / "data" / "scripts" / "combo.c").write_text(COMBO_SCRIPT)
        if os.environ.get("COMBO_SED"):
            a, b = os.environ["COMBO_SED"].split("=>")
            hp_ = stage / "data" / "chars" / os.environ.get("ROSTER_HERO", "Sterling").lower() / (os.environ.get("ROSTER_HERO", "Sterling").lower() + ".txt")
            hp_.write_text(hp_.read_text().replace(a, b))
        # the target stands still and never swings, so the chain is deterministic
        rc = stage / "data" / "chars" / "rancher" / "rancher.txt"
        rc.write_text(rc.read_text().replace("anim attack1", "anim follow9").replace("speed\t6", "speed\t6"))
    elif variant == "ojai":
        (stage / "data" / "levels.txt").write_text(OJAI_SET)
        lv = stage / "data" / "levels" / "ojai.txt"
        lv.write_text(lv.read_text().replace("data/scripts/card.c", "data/scripts/ojai_log.c"))
        (stage / "data" / "scripts" / "ojai_log.c").write_text(OJAI_SCRIPT)
        hero = stage / "data" / "chars" / "sterling" / "sterling.txt"
        hero.write_text(hero.read_text().replace("health\t100\n", "health\t100000\n"))
    elif variant == "full":
        # PHASE 10 CHECK BUILD ONLY. The release module unchanged except every fighter is invincible.
        for hero in (stage / "data" / "chars").glob("*/*.txt"):
            t = hero.read_text()
            if hero.parent.name in ("sterling", "juniper") and "health\t100\n" in t:
                hero.write_text(t.replace("health\t100\n", "health\t100000\n"))
        # the level timer (99) runs out mid-boss for a bot and ends the run, so the check build has no timer
        lv = stage / "data" / "levels" / "ojai.txt"
        lv.write_text("notime\t1\nsettime\t0\n" + lv.read_text())
    elif variant:
        (stage / "data" / "levels.txt").write_text(FLOW_WIN if variant == "win" else FLOW_LOSE)
        (stage / "data" / "levels" / f"flow_{variant}.txt").write_text(FLOW_WIN_LEVEL if variant == "win" else FLOW_LOSE_LEVEL)
        if variant == "win":
            (stage / "data" / "scripts" / "flowwin.c").write_text(FLOW_WIN_SCRIPT)
        if variant == "lose":
            sp = stage / "data" / "chars" / "sterling" / "sterling.txt"
            sp.write_text(sp.read_text().replace("health\t100\n", "health\t1\n"))
    (stage / "LICENSE.txt").write_text("Placeholder spike module for Locals Only. Original, generated by scripts/build_web.py.\nPowered by OpenBOR (BSD-3, see content/OPENBOR-LICENSE).\n")
    (out / "content").mkdir(parents=True)
    with zipfile.ZipFile(out / "content" / "game.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(stage.rglob("*")):
            z.write(p, p.relative_to(stage).as_posix() + ("/" if p.is_dir() else ""))
    for f in (ROOT / "web" / "vendor").iterdir():
        shutil.copy(f, out / "content" / f.name)
    html = (ROOT / "web" / "game.html").read_text().replace("__TITLE__", TITLE + (" (debug)" if debug else ""))
    (out / "index.html").write_text(html)
    print("built", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--debug", action="store_true"); ap.add_argument("--flow", choices=["win", "lose", "roster", "combo", "ojai", "full"])
    a = ap.parse_args(); build(a.flow or a.debug)
