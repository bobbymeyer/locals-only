#!/usr/bin/env python3
"""Every kept Street View frame is on Ojai Ave; set-aside frames exist and are not read by the plate scripts."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).resolve().parent.parent
src = (R / "scripts/set_aside_frames.py").read_text()
ns = {"__file__": str(R / "scripts/set_aside_frames.py")}; exec(src.split("def main")[0], ns)
bad = [(m.parent.name, f["title"]) for m in (R/"assets-src/frames").glob("*/manifest.json") for f in json.loads(m.read_text())["frames"] if ns["off_avenue"](f["title"])]
aside = sum(len(json.loads(m.read_text())["frames"]) for m in (R/"assets-src/frames-set-aside").glob("*/manifest.json"))
leak = [p.name for p in (R/"scripts").glob("*.py") if "frames-set-aside" in p.read_text() and p.name not in ("set_aside_frames.py", "check_frames_ojai.py")]
print("off-avenue kept:", len(bad), "set aside:", aside, "scripts reading set-aside:", leak)
sys.exit(1 if bad or aside == 0 or leak else 0)
