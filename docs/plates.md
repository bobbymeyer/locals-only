# Plates (phase 5)
Script: `scripts/make_plates.py` (stages prep, tiles, floor, bg, build), check: `scripts/check_plates.py`. Outputs in git-ignored `assets-src/plates/`: `panel.png` (1280x240), `bglayer.png` (640x240), `composite.png`, `plates.json` (palette, joins, seed).

- Source: new capture `scripts/route_ojai_arcade.json` (E Ojai Ave, heading 180, south-side storefronts, 17 frames) stitched with `stitch_strip.py` to `assets-src/strips/arcade-south.png`. The phase 3 test block faced Libbey Park (trees), so it was not used. The route's pano positions wander across the road, so the stitch is rough and only serves as a layout reference.
- Rectify: crop at scale 0.78 so the facade base lands on row 168 (spec facade_ground_line), 4x working size 5120x960.
- Stylize: Krea 2 Turbo + QPixel V2 (strength 1.0), seed 20261211, denoise 0.62, seven 1024x960 tiles, stride 768. Tiles cross-fade over only 48 px at 4x (a 256 px fade double-exposed facades; verifier attempt 1 failed on that).
- Floor: rows 168-240 are regenerated from a script-drawn flat band (sidewalk, curb, street) so the lane band is flat, not photo perspective.
- Sky: separate bglayer from a scripted gradient and ridge (Topa Topa) stylized by the same LoRA. Panel sky is flood-keyed to palette index 0, with an opening filter to drop speckle.
- Palette: one 31-colour median-cut palette for both layers plus index 0 (transparent, magenta). Box downscale by 4 (not nearest) then snap.
- Not done: foreground layer (poles, trees, cars). Segmentation/inpainting skipped; two layers is the roadmap minimum.
- Known flaws (verifier minor): faint ghost palms and a lamp-post in the right third inherited from the source, a few pale speckles in palm canopy, pseudo-text signs.
- Segment: arcade south side, from about -119.2438 to -119.2422 lng at lat 34.448, panel x0 3700 of the strip. Spec segment fields not edited.
