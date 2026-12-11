#!/usr/bin/env python3
"""Write a one-second VGM 1.50 file with an SN76489 square tone, to test the VGM renderer."""
import struct, sys
out = sys.argv[1]
data = bytes([0x50, 0x80 | 0x0E, 0x50, 0x0F,   # tone 0 period
              0x50, 0x90 | 0x02,                # tone 0 volume
              0x61]) + struct.pack('<H', 44100) + bytes([0x50, 0x9F, 0x66])
hdr = bytearray(0x40)
hdr[0:4] = b'Vgm '
struct.pack_into('<I', hdr, 0x04, 0x40 + len(data) - 4)   # EOF offset
struct.pack_into('<I', hdr, 0x08, 0x150)                    # version 1.50
struct.pack_into('<I', hdr, 0x0C, 3579545)                  # SN76489 clock
struct.pack_into('<I', hdr, 0x18, 44100)                    # total samples
struct.pack_into('<H', hdr, 0x28, 0x0009)                   # SN feedback
hdr[0x2A] = 16                                              # shift register width
struct.pack_into('<I', hdr, 0x34, 0x40 - 0x34)              # data offset
open(out, 'wb').write(bytes(hdr) + data)
