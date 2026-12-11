#!/usr/bin/env python3
"""Build the browser bundle: web/vendor engine files + module/ (text) + generated placeholder art.

  scripts/build_web.py            -> build/web        (release: Spike set only)
  scripts/build_web.py --debug    -> build/web-debug  (debug: boss-start level, invincible hero; never shipped)

Run with .tools/venv/bin/python (needs Pillow). Placeholder art is drawn here, nothing is copied from any game.
"""
import argparse, io, shutil, subprocess, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TITLE = "Locals Only"

def gif(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "GIF", optimize=False, transparency=0)  # optimize=False keeps palette indices

# One shared palette for every sprite and plate (OpenBOR's 8-bit screen takes its palette from the level art).
# idx: 0 transparent, 1 sky, 2 sky low, 3 wall, 4 floor, 5 window, 6 hero, 7 dummy, 8 boss, 9 dark, 10 white
PAL = [(0, 0, 0), (90, 160, 220), (120, 190, 240), (120, 100, 80), (70, 70, 80), (255, 255, 255),
       (255, 0, 255), (0, 200, 0), (255, 140, 0), (30, 30, 30), (255, 255, 255)]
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
        ("hero", 32, 64, 6, ("idle1", "idle2", "walk1", "walk2", "walk3")),
        ("dummy", 32, 64, 7, ("idle1",)),
        ("testboss", 64, 96, 8, ("idle1",)),
    ):
        for i, fr in enumerate(frames):
            im = block(w, h, col)
            if fr.startswith("walk") or fr == "idle2":
                ImageDraw.Draw(im).rectangle([2, h - 6 - (i % 3) * 2, w - 3, h - 1], fill=9)
            gif(im, s / "chars" / name / f"{fr}.gif")
    for n, label in (("logo", "LOCALS ONLY"), ("titleb", "LOCALS ONLY"), ("title", "LOCALS ONLY (spike)"), ("select", "SELECT"), ("loading", "LOADING"),
                     ("complete", "COMPLETE"), ("hiscore", "HI SCORES"), ("unlockbg", "")):
        im = Image.new("P", (320, 240), 0); im.putpalette([20, 20, 40, 255, 255, 255] + [0, 0, 0] * 254)
        ImageDraw.Draw(im).text((100, 110), label, fill=1, font=ImageFont.load_default(size=12))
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
skipselect	Hero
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
coords	220 200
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
    for cue in SFX:
        shutil.copy(a / f"{cue}.ogg", stage / "data" / "sounds" / f"{cue}.ogg")

def build(debug):
    out = ROOT / "build" / ("web-debug" if debug else "web")
    if out.exists():
        shutil.rmtree(out)
    stage = ROOT / "build" / ("stage-debug" if debug else "stage")
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(ROOT / "module" / "data", stage / "data")
    make_art(stage)
    install_audio(stage)
    if debug:
        (stage / "data" / "levels.txt").write_text(LEVELS_DEBUG)
        (stage / "data" / "levels" / "debug_boss.txt").write_text(DEBUG_LEVEL)
        hero = stage / "data" / "chars" / "hero" / "hero.txt"
        hero.write_text(hero.read_text().replace("health\t100\n", "health\t100000\n"))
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
    ap = argparse.ArgumentParser(); ap.add_argument("--debug", action="store_true")
    build(ap.parse_args().debug)
