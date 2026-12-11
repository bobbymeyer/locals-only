#!/usr/bin/env python3
"""Phase 2 check: every spec.json entry has a value and a one-line reason."""
import json, sys
spec = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "spec.json"))
need = ["screen", "lane_band", "layer_count", "scroll_ratios", "sprite_frame", "stage_to_sprite_height_ratio"]
bad = [k for k, v in spec.items() if not k.startswith("_") and not (isinstance(v, dict) and "value" in v and str(v.get("why", "")).strip())]
bad += [k for k in need if k not in spec]
if bad: print("FAIL", bad); sys.exit(1)
print("ok", len([k for k in spec if not k.startswith("_")]), "entries")
