# Audio licenses

- Music, jingles and effects: original to this project, composed as note data in `scripts/make_audio.py` (no melodies, covers or rips from any existing game or song). Output files are the project's own.
- `scripts/make_audio.py`: written for this project.
- vgm2wav (render step): built from libvgm (github.com/ValleyBell/libvgm @ b27cbcd), a build tool only. libvgm's emulation cores carry their own licenses (mostly GPL-2.0+/MAME-style); no libvgm code ships in the game, only audio rendered with it.
- ffmpeg (native Vorbis encoder, wav -> ogg): build tool only.
- Playback in the browser is by the OpenBOR WASM runtime (BSD-3, see web/vendor/OPENBOR-LICENSE).
- ffmpeg native Vorbis encoder: ffmpeg version 9.0.2 Copyright (c) 2000-2026 the FFmpeg developers
