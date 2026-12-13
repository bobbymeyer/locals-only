#!/usr/bin/env python3
"""Phase 7: export the stylized Ojai plates (assets-src/plates, git-ignored) to indexed GIFs under module/data/bgs/ojai.

The GIFs and module/data/levels/ojai.txt are committed so the Pages CI build needs no assets-src. Rerun after make_plates.py.
Run with .tools/venv/bin/python.
"""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "assets-src" / "plates", ROOT / "module" / "data" / "bgs" / "ojai"
DST.mkdir(parents=True, exist_ok=True)
for name, out in (("panel", "panel.gif"), ("bglayer", "bglayer.gif")):
    im = Image.open(SRC / f"{name}.png")
    assert im.mode == "P", name
    im.save(DST / out, "GIF", optimize=False, transparency=0)   # optimize=False keeps palette indices (docs/engine-notes.md)
    print(name, im.size, "->", DST / out)
