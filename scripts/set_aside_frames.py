#!/usr/bin/env python3
"""Move Street View frames that are not on Ojai Ave (side and residential streets) to
assets-src/frames-set-aside/<set>/, keeping them (never deleted) and out of the plates.
Ojai Ave is also CA-150, so those titles stay. Business-name titles stay (they sit on the avenue).
Usage: scripts/set_aside_frames.py [--dry]"""
import json, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent / "assets-src"
OK = re.compile(r"(Ojai Ave|CA-150)")
STREET = re.compile(r"\b(St|Rd|Dr|Ln|Way|Blvd|Pl|Ct)$|^Ojai, California$|^default$")
def off_avenue(title):
    t = re.sub(r"^\d+ ", "", title.replace(" - Google Maps", ""))
    return not OK.search(t) and bool(STREET.search(t))
def main(dry):
    n = 0
    for man in sorted((ROOT / "frames").glob("*/manifest.json")):
        d = json.loads(man.read_text()); keep, aside = [], []
        for f in d["frames"]:
            (aside if off_avenue(f["title"]) else keep).append(f)
        if not aside: continue
        dest = ROOT / "frames-set-aside" / man.parent.name
        print(man.parent.name, "set aside", len(aside), sorted({f["title"] for f in aside}))
        if dry: continue
        dest.mkdir(parents=True, exist_ok=True)
        for f in aside:
            src = man.parent / f["file"]
            if src.exists(): shutil.move(src, dest / f["file"])
        (dest / "manifest.json").write_text(json.dumps({"route": d["route"], "frames": aside}, indent=1))
        d["frames"] = keep; man.write_text(json.dumps(d, indent=1)); n += len(aside)
    print("total set aside", n)
main("--dry" in sys.argv)
