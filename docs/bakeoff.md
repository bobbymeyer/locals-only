# LoRA bake-off (phase 4b)

Same seed (20261211), Krea 2 Turbo, 8 steps, img2img from the input. Script: `scripts/bakeoff_lora.py`. Outputs and contact sheets are in git-ignored `assets-src/bakeoff/`.
Inputs: Ojai test-block frame f003 (to 1024x576, denoise 0.7) and the Sterling idle pose guide (768x768, denoise 0.85). Strength 1.0 for every LoRA.
L1 (Pixel Art 16-Bit 5x5) is not installed (QUEUE "LoRA L1 download"), so it is not in this run. It can be added to `VARIANTS` once downloaded.

| Case | Variant | Palette (colors over 0.2% share, 4-bit rounding) | Grid uniformity (best k) |
| --- | --- | --- | --- |
| plate | base | 62 | 0.57 (4 px) |
| plate | L2 QPixel V2 | 106 | 0.57 (4 px) |
| plate | L3 Sint Pixel | 66 | 0.62 (4 px) |
| plate | L4 PIXELATE 1991 | 69 | 0.70 (4 px) |
| sprite | base | 6 | 0.91 |
| sprite | L2 | 14 | 0.90 |
| sprite | L3 | 21 | 0.96 |
| sprite | L4 | 16 | 0.92 |

Full numbers: `assets-src/bakeoff/metrics.json`. Sprite scores are inflated by the flat background. None of the outputs sits on a clean grid; every variant needs the phase 5 nearest-neighbor downscale and palette snap, so the metrics rank only roughly.

## Feel (looked at the contact sheets)
- **Base**: already pixel-ish and crisp, but signs are garbled.
- **L2 QPixel**: best plates. Readable Ojai storefronts, awnings, lamps, vivid and varied color, strongest 16-bit beat 'em up read. Sprite is clean and legible with the plaid intact. Palette is the largest (106), so it needs the hardest snap to 32.
- **L3 Sint Pixel**: chunky outlines and the most consistent grid. Plates are good (second best). Sprite has a bold outline but is chibi and bulky with a blobby face and muddy plaid; the 0.96 grid score is inflated by the flat background. Weakest sprite fit.
- **L4 PIXELATE 1991**: smooth, photographic shading, large flat areas, weak grid. Worst plate feel.

## Ranking
1. L2 QPixel V2 (plates; fighters until L3 sprites prove better)
2. L3 Sint Pixel (second for plates; for sprites the verifier prefers L4 or base as fallback, since L3 is chibi)
3. Base, 4. L4.

Phase 5 proceeds with L2 for plates. Bobby can override at checkpoint 1 (QUEUE entry "LoRA choice").

Verifier (fresh context): PASS. L2 best for both plates and sprites; L3 close second for plates only.
