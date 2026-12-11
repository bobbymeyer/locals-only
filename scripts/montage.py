#!/usr/bin/env python3
"""Montage canvas shots into one contact sheet. Usage: montage.py out.png in1.png in2.png ..."""
import sys
from PIL import Image
ims = [Image.open(p).convert("RGB") for p in sys.argv[2:]]
w, h = ims[0].size; s = 0.5; tw, th = int(w * s), int(h * s); cols = 4
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * th), (40, 40, 40))
for i, im in enumerate(ims):
    sheet.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
sheet.save(sys.argv[1])
