# Frame capture spec (phase 3)

Method: scripts/capture_frames.mjs drives the installed Google Chrome, headed, with no stealth
or disguises (Bobby's QUEUE answer). Per point it opens a Street View URL
`maps/@lat,lng,3a,<fov>y,<heading>h,<pitch>t`, waits 7 s, reads the pano id from the redirected URL,
hides all page UI with CSS (`body *{visibility:hidden} canvas{visible}`) and screenshots the view.
Needs a logged-in-free session only; no API key, no token.

| Setting | Value | Why |
| --- | --- | --- |
| Heading | 0 (north side of Ojai Ave; street runs east-west) | Side-facing: perpendicular to travel, constant across the route |
| FOV | 75 | Street View default; footprint ~30 m at 20 m range |
| Pitch | 90 (horizon) | Facades stay level for slit-scan |
| Viewport | 1280x720 | Downscales to a 240 high plate with room for rectify |
| Route step | 8 m requested; Maps snaps to nearest pano, duplicates are dropped | Real pano spacing is 6-14 m |
| Required overlap | consecutive frames >= 50% (spacing <= half the footprint, 15 m) | Slit-scan needs overlap |

Credit: frames are Google Street View screenshots used as private source material for stylization
(per the concept); never shipped raw. Frames stay in git-ignored assets-src/frames/.
Check: scripts/check_capture.py.
