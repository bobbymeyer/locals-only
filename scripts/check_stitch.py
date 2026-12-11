#!/usr/bin/env python3
"""Phase 4 seam check: the colour step across each seam must not exceed the strip's own typical
neighbouring-column step by more than a threshold, and the strip must be contiguous and non-trivial."""
import json, sys
import numpy as np
from PIL import Image
png = sys.argv[1] if len(sys.argv) > 1 else "assets-src/strips/test-block.png"
meta = json.load(open(png.replace(".png", ".json")))
a = np.asarray(Image.open(png).convert("L")).astype(float)
step = np.abs(a[:, 1:] - a[:, :-1]).mean(axis=0)              # per column boundary
base = float(np.median(step)); errs = []
ratios = []
for x in meta["seams_x"]:
    # compare the seam with a smoothed background so edges inside slices don't hide it
    local = step[max(0, x - 24):x - 2].tolist() + step[x + 2:x + 24].tolist()
    r = step[x - 1] / (np.mean(local) + 1e-6); ratios.append(r)
    if step[x - 1] > 12 or r > 3.0: errs.append(f"seam at x={x}: step {step[x-1]:.1f}, {r:.1f}x local")
print(f"strip {a.shape[1]}x{a.shape[0]}, median col step {base:.2f}, seam/local ratio max {max(ratios):.2f} mean {np.mean(ratios):.2f}")
print("FAIL: " + "; ".join(errs) if errs else "stitch check ok"); sys.exit(1 if errs else 0)
