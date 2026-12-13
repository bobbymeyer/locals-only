# Social (phase 9)

Built by `scripts/make_social.sh` (records a scripted run of the Ojai check build with Playwright, renders the branded backgrounds in Chromium, cuts with ffmpeg). Outputs are in `social/` (not committed): `reel.mp4`, `reel-muted.mp4`, `post-4x5.png`, `post-square.png`. Check: `scripts/check_social.sh`.

- Reel: 1080x1920, H.264, 30 fps, 30 s, original level music (audio/ojai.ogg) under the footage. Footage is the game's 960x720 (3x of 320x240) centred on the background.
- Muted cut: the same video with no audio track, in case Instagram mutes the audio.
- 4:5 (1080x1350) and 1:1 (1080x1080) stills; the key content is the 960x720 frame in the middle.
- The footage comes from the invincible check build, so Sterling never dies; the hit and special effects are not in the recording (browser recording has no audio).

## Caption draft

Two LA tourists. One quiet weekend in Ojai. The locals have notes. 🌵

LOCALS ONLY, a pixel-art brawler set on Ojai Avenue. Playable in the browser soon.

#pixelart #indiegame #beatemup #ojai #gamedev

## AI label

The art was generated with Krea 2 plus a pixel-art LoRA, then processed by scripts. It is clearly stylized pixel art, not photorealistic, so Meta's label rule (realistic video, audio or, from Dec 2, 2026, images) looks unlikely to apply. The "Label as made with AI" option exists; Bobby decides at upload. The Krea 2 license asks for disclosure where a platform requires it. The music is original (SN76489-style, written for this project).
