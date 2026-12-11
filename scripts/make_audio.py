#!/usr/bin/env python3
"""Phase 7c: compose original chiptune music and effects as data, write VGM (SN76489), render to ogg.

Everything musical in this file is written for this project: the melodies are the note strings in
TRACKS and JINGLES, the effects are the parameter lists in SFX. Nothing is taken from any game.

Outputs (repo root):
  audio/src/<cue>.vgm   VGM 1.50 source data, SN76489 (3 square voices + noise)
  audio/<cue>.ogg       rendered with libvgm's vgm2wav, encoded by ffmpeg's native Vorbis encoder
  audio/audio-map.txt   cue -> file, source data, tool
Usage: scripts/make_audio.py
"""
import struct, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "audio"
VGM2WAV = ROOT / ".tools" / "bin" / "vgm2wav"
CLOCK, RATE = 3579545, 44100

# ---------------------------------------------------------------- VGM writer
class Vgm:
    def __init__(self):
        self.data = bytearray(); self.samples = 0; self.pending = 0
    def w(self, b):  # raw SN76489 write
        self.data += bytes([0x50, b])
    def tone(self, ch, hz):
        n = max(1, min(1023, round(CLOCK / (32 * hz))))
        self.w(0x80 | ch << 5 | n & 15); self.w(n >> 4)
    def tone_period(self, ch, n):
        n = max(1, min(1023, int(n)))
        self.w(0x80 | ch << 5 | n & 15); self.w(n >> 4)
    def vol(self, ch, att):  # att 0 loud .. 15 off
        self.w(0x90 | ch << 5 | min(15, max(0, int(att))))
    def noise(self, white, rate):
        self.w(0xE0 | (4 if white else 0) | rate)
    def wait(self, n):
        n = int(n); self.samples += n
        while n > 0:
            k = min(n, 65535); self.data += bytes([0x61]) + struct.pack("<H", k); n -= k
    def save(self, path):
        d = bytes(self.data) + bytes([0x66])
        h = bytearray(0x40); h[0:4] = b"Vgm "
        struct.pack_into("<I", h, 0x04, 0x40 + len(d) - 4)
        struct.pack_into("<I", h, 0x08, 0x150)
        struct.pack_into("<I", h, 0x0C, CLOCK)
        struct.pack_into("<I", h, 0x18, self.samples)
        struct.pack_into("<H", h, 0x28, 0x0009); h[0x2A] = 16
        struct.pack_into("<I", h, 0x34, 0x40 - 0x34)
        Path(path).write_bytes(bytes(h) + d)

# ---------------------------------------------------------------- music
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def midi(name):
    n = NOTE[name[0]]; i = 1
    if name[i] == "#": n += 1; i += 1
    elif name[i] == "b": n -= 1; i += 1
    return 12 * (int(name[i:]) + 1) + n
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def parse(bars, per_bar=16):
    """'E5:2 r:1 ...' per bar -> list of (midi|None, ticks); each bar must sum to per_bar ticks."""
    out = []
    for i, bar in enumerate(bars):
        tot = 0
        for tok in bar.split():
            nm, ln = tok.split(":"); ln = int(ln); tot += ln
            out.append((None if nm == "r" else midi(nm), ln))
        assert tot == per_bar, f"bar {i + 1} has {tot} ticks: {bar}"
    return out

CHORD = {  # name -> (root midi at octave 3, triad intervals)
    "A": (57, (0, 4, 7)), "G": (55, (0, 4, 7)), "D": (50, (0, 4, 7)), "E": (52, (0, 4, 7)),
    "F#m": (54, (0, 3, 7)), "C": (48, (0, 4, 7)), "F": (53, (0, 4, 7)), "Am": (57, (0, 3, 7)),
    "Dm": (50, (0, 3, 7)), "Bb": (58, (0, 4, 7)), "Gm": (55, (0, 3, 7)),
}

def bass_bar(ch, style):
    r = CHORD[ch][0]
    if style == "walk":    # root, octave, root, fifth bounce
        pat = [(r, 2), (None, 2), (r + 12, 2), (None, 2), (r, 2), (None, 2), (r + 7, 2), (None, 2)]
    elif style == "drive": # eighth-note pulse
        pat = [(r, 2)] * 8
    else:                  # oom-pah
        pat = [(r, 4), (r + 7, 4), (r, 4), (r + 7, 4)]
    return pat

def arp_bar(ch):
    r, iv = CHORD[ch]; r += 12
    seq = [r + iv[0], r + iv[1], r + iv[2], r + iv[1] + 12]
    return [(seq[i % 4], 1) for i in range(16)]

# drum patterns: one char per tick. k kick, s snare, h hat, . rest
DRUMS = {
    "laid":  "k.h.s.h.k.h.s.hh",
    "bounce": "k.h.s.h.k.k.s.h.",
    "drive": "k.hks.hkk.hks.sk",
}

def render_music(v, lead, bass, arp, drums, bpm, loop_bars=None):
    ticks = sum(l for _, l in lead)
    def expand(seq):
        out = []
        for m, l in seq:
            out += [(m, i, l) for i in range(l)]
        assert len(out) == ticks, (len(out), ticks)
        return out
    L, B, A = expand(lead), expand(bass), expand(arp)
    D = (DRUMS[drums] * (ticks // 16 + 1))[:ticks]
    spt = RATE * 60 / bpm / 4
    t = 0.0
    for k in range(ticks):
        # lead (voice 0): short attack, slow decay, light vibrato-free pulse
        m, i, l = L[k]
        if m is None: v.vol(0, 15)
        else:
            if i == 0: v.tone(0, hz(m))
            v.vol(0, min(8, 2 + i // 2 + (1 if l <= 2 else 0)))
        m, i, l = B[k]
        if m is None: v.vol(1, 15)
        else:
            if i == 0: v.tone(1, hz(m))
            v.vol(1, min(9, 3 + i))
        m, i, l = A[k]
        if m is None: v.vol(2, 15)
        else:
            if i == 0: v.tone(2, hz(m))
            v.vol(2, 8 + (k % 2) * 2)
        d = D[k]
        if d == "k":   v.noise(False, 2); v.vol(3, 1)
        elif d == "s": v.noise(True, 1); v.vol(3, 2)
        elif d == "h": v.noise(True, 0); v.vol(3, 7)
        else:          v.vol(3, 15)
        nxt = (k + 1) * spt
        v.wait(round(nxt) - round(t)); t = nxt
    for ch in range(4): v.vol(ch, 15)

def phrase(prog, leads, style, drums, bpm, repeat=1):
    v = Vgm()
    lead = parse(leads)
    bass, arp = [], []
    for ch in prog:
        bass += bass_bar(ch, style); arp += arp_bar(ch)
    render_music(v, lead * repeat, bass * repeat, arp * repeat, drums, bpm)
    return v

TRACKS = {}

# Ojai Avenue: A mixolydian swagger, 112 bpm. A section x1 then B section.
OJAI_PROG = ["A", "G", "D", "A", "A", "G", "D", "E", "F#m", "F#m", "D", "D", "A", "A", "E", "E"]
OJAI_LEAD = [
    "E5:2 r:1 E5:1 C#5:2 E5:2 A5:4 E5:4",
    "D5:2 r:1 D5:1 B4:2 D5:2 G5:4 D5:4",
    "A4:2 A4:2 D5:2 F#5:2 A5:4 F#5:4",
    "E5:6 C#5:2 A4:8",
    "C#5:2 E5:2 A5:2 E5:2 C#5:2 E5:2 A5:4",
    "B4:2 D5:2 G5:2 D5:2 B4:2 D5:2 G5:4",
    "F#5:4 E5:2 D5:2 A4:4 D5:4",
    "E5:4 G#5:4 B5:4 E6:4",
    "A5:4 F#5:2 A5:2 C#6:4 A5:4",
    "B5:2 A5:2 F#5:4 C#5:8",
    "D6:4 A5:2 F#5:2 D5:4 F#5:4",
    "A5:8 F#5:4 D5:4",
    "C#6:4 E5:2 A5:2 C#6:4 E6:4",
    "E6:8 C#6:4 A5:4",
    "B5:4 G#5:2 E5:2 B5:4 G#5:4",
    "E5:2 G#5:2 B5:2 E6:2 E6:8",
]
# Title: C major bounce, 128 bpm.
TITLE_PROG = ["C", "F", "G", "C", "Am", "F", "G", "G"]
TITLE_LEAD = [
    "G4:2 C5:2 E5:2 G5:2 E5:2 C5:2 G5:4",
    "A4:2 C5:2 F5:2 A5:2 F5:2 C5:2 A5:4",
    "B4:2 D5:2 G5:2 B5:2 G5:2 D5:2 B5:4",
    "C6:4 G5:4 E5:4 C5:4",
    "A4:2 C5:2 E5:2 A5:2 E5:2 C5:2 A5:4",
    "F5:4 A5:4 C6:4 A5:4",
    "D6:4 B5:4 G5:4 D5:4",
    "B5:2 A5:2 G5:4 r:8",
]
# Boss: D minor drive, 156 bpm.
BOSS_PROG = ["Dm", "Bb", "C", "A", "Dm", "Bb", "C", "A"]
BOSS_LEAD = [
    "D5:2 D5:2 F5:2 A5:2 D6:4 C6:2 A5:2",
    "Bb5:2 Bb5:2 D6:2 F6:2 Bb5:8",
    "C6:2 C6:2 E6:2 G6:2 C6:4 G5:4",
    "A5:2 C#6:2 E6:2 A6:2 G6:2 E6:2 C#6:2 A5:2",
    "F5:2 A5:2 D6:2 F6:2 E6:2 D6:2 A5:4",
    "D6:2 F6:2 Bb6:2 F6:2 D6:4 Bb5:4",
    "E6:2 G6:2 C7:2 G6:2 E6:4 C6:4",
    "C#6:2 E6:2 A6:2 E6:2 C#6:2 E6:2 A6:4",
]

# cue -> (builder, loops?)  Music loops via the engine; jingles play once.
def build_tracks():
    return {
        "title": phrase(TITLE_PROG, TITLE_LEAD, "oom", "bounce", 128, repeat=2),
        "ojai": phrase(OJAI_PROG, OJAI_LEAD, "walk", "laid", 112),
        "boss": phrase(BOSS_PROG, BOSS_LEAD, "drive", "drive", 156, repeat=2),
    }

def jingle(lead_str, bass_str, bpm, drums=None):
    v = Vgm()
    lead = parse([lead_str], per_bar=sum(int(t.split(":")[1]) for t in lead_str.split()))
    bass = parse([bass_str], per_bar=sum(int(t.split(":")[1]) for t in lead_str.split()))
    n = sum(l for _, l in lead)
    arp = [(None, n)]
    DRUMS["_none"] = "." * 16
    render_music(v, lead, bass, arp, "_none", bpm)
    return v

def build_jingles():
    return {
        # round start: quick rising call, ends on a held chord note
        "round_start": jingle("E5:2 A5:2 C#6:2 E6:2 A5:2 C#6:2 E6:8", "A3:8 A3:8 A3:4", 132),
        # round clear: little fanfare
        "round_clear": jingle("C5:2 E5:2 G5:2 C6:4 r:1 G5:1 C6:2 E6:8", "C3:4 C3:4 G3:4 C3:10", 120),
        # game over: slow chromatic-ish drop
        "game_over": jingle("E5:4 D#5:4 D5:4 C#5:4 C5:8 A4:12", "A3:16 F3:20", 84),
    }

# ---------------------------------------------------------------- sound effects (60 Hz frame lists)
FRAME = RATE // 60
def sfx(frames):
    """frames: list of (tone_hz|None, tone_att, noise (white, rate, att)|None)"""
    v = Vgm(); v.vol(0, 15); v.vol(3, 15)
    for f, att, nz in frames:
        if f: v.tone(0, f); v.vol(0, att)
        else: v.vol(0, 15)
        if nz: v.noise(nz[0], nz[1]); v.vol(3, nz[2])
        else: v.vol(3, 15)
        v.wait(FRAME)
    v.vol(0, 15); v.vol(3, 15); v.wait(FRAME)
    return v

def sweep(f0, f1, n, att0=1, att1=12, nz=None):
    out = []
    for i in range(n):
        t = i / max(1, n - 1)
        out.append((f0 * (f1 / f0) ** t, att0 + (att1 - att0) * t, nz(i, n) if nz else None))
    return out

def build_sfx():
    return {
        # punch connects: noise crack over a falling thump
        "hit": sfx(sweep(420, 110, 8, 2, 11, lambda i, n: (True, 1, 1 + i * 2))),
        # whiff: soft airy rising swish, no tone
        "whiff": sfx([(None, 15, (True, 0 if i < 3 else 1, 6 + i)) for i in range(7)]),
        # grab: two quick rising blips
        "grab": sfx(sweep(500, 700, 4, 2, 4) + [(None, 15, None)] + sweep(700, 1000, 4, 2, 6)),
        # knockdown: heavy noise thud + long falling tone
        "knockdown": sfx(sweep(300, 70, 22, 2, 13, lambda i, n: (False, 2, 1 + i // 3) if i < 15 else None)),
        # volunteer special: rising arpeggio whoop with noise wash
        "special": sfx([(f, 3 + (i // 6), (True, 1, 5 + i // 5) if i % 3 == 0 else None)
                        for i, f in enumerate([330, 415, 494, 659] * 3 + [880, 988, 1175, 1319] * 3 + [1760] * 6)]),
    }

# ---------------------------------------------------------------- render
def to_ogg(vgm_path, ogg_path, loops=1):
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "x.wav"
        subprocess.run([str(VGM2WAV), "--loops", str(loops), "--fade", "0", str(vgm_path), str(wav)],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "2", "-c:a", "vorbis",
                        "-strict", "-2", "-b:a", "96k", str(ogg_path)], check=True)

def main():
    (AUDIO / "src").mkdir(parents=True, exist_ok=True)
    rows = []
    groups = [("music", "loops in game", build_tracks()), ("jingle", "plays once", build_jingles()),
              ("sfx", "plays once", build_sfx())]
    for kind, note, cues in groups:
        for name, v in cues.items():
            src = AUDIO / "src" / f"{name}.vgm"; v.save(src)
            to_ogg(src, AUDIO / f"{name}.ogg")
            rows.append((f"{kind}/{name}", f"{name}.ogg", f"src/{name}.vgm", note, f"{v.samples / RATE:.1f}s"))
            print(f"{name}: {v.samples / RATE:.1f}s")
    lines = ["# audio-map.txt: cue | file | source data | note | length | tool",
             "# Replace a file to swap a cue. Source data is VGM 1.50 (SN76489: 3 square voices + noise),",
             "# generated by scripts/make_audio.py from note data written for this project.",
             "# Tools: scripts/make_audio.py (original, this repo); vgm2wav from libvgm (render, see audio/LICENSES.md);",
             "# ffmpeg native Vorbis encoder (wav -> ogg, stereo 44.1 kHz).",
             "# Engine use: title = data/music/remix.ogg (menu music), ojai = Ojai Avenue level music,",
             "# Hooked in so far: title (menu), ojai (level), hit and special (hero test attacks); boss only in the debug level.",
             "# Shipped but not yet hooked in (phase 6b/7 entities and level flow): whiff, grab, knockdown, round_start, round_clear, game_over."]
    lines += [" | ".join(r) + " | scripts/make_audio.py + vgm2wav + ffmpeg" for r in rows]
    (AUDIO / "audio-map.txt").write_text("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
