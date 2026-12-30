#!/usr/bin/env python3
"""Residual Signal (BYPASS CTF 2026-27) - full solve, stages 1-4 in one script.
Usage: python3 solve.py [streak_original.png]
Needs: pillow numpy scipy matplotlib
"""
import sys, zlib
import numpy as np
from PIL import Image
import scipy.io.wavfile as wavfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PATH = sys.argv[1] if len(sys.argv) > 1 else 'streak_original.png'
im = Image.open(PATH)
W, H = im.size
print('image:', im.format, im.mode, im.size)

# ---------------- Stage 1: the ledger (PNG text chunk + first 128 rows) ----
print('\n[stage 1] PNG Description chunk:')
print(im.text['Description'])
px = im.convert('RGBA').load()
v = [px[x, y][2] & 3 for y in range(128) for x in range(W)]      # blue, 2 LSBs, rows 0..127, W->E, top->bottom
out1 = bytes(v[i]*64 + v[i+1]*16 + v[i+2]*4 + v[i+3] for i in range(0, len(v), 4))
print('\n[stage 1] hidden message:')
print(out1.decode(errors='replace'))

# ---------------- Stage 2: the receiver (rows 128..end) --------------------
# Per floor: start post = (sum of alpha on that floor) % 32; even floors walk east,
# odd floors walk west, wrapping. Channel cycles R,G,B per post, never reset.
# 4 posts -> 1 "wire" byte; clear byte = (wire - previous wire) mod 256, previous starts at 73.
vals, k = [], 0
for y in range(128, H):
    s = sum(px[x, y][3] for x in range(W)) % 32
    xs = [(s + i) % W for i in range(W)] if y % 2 == 0 else [(s - i) % W for i in range(W)]
    for x in xs:
        vals.append(px[x, y][k % 3] & 3)
        k += 1
wire = bytes(vals[i]*64 + vals[i+1]*16 + vals[i+2]*4 + vals[i+3] for i in range(0, len(vals) - 3, 4))
assert wire[:8].hex() == '9be02c6dc6e61f3f', 'wire check failed'
prev, clear = 73, bytearray()
for b in wire:
    clear.append((b - prev) % 256)
    prev = b
print('\n[stage 2] wire check OK (9b e0 2c 6d c6 e6 1f 3f)')
print('[stage 2] clear text:')
print(bytes(clear[:292]).decode(errors='replace'))

# ---------------- Stage 3: the choir (WAV tape) ----------------------------
# Skip 340 octets, keep next 44 (WAV header) intact; remaining data = 16 equal takes.
tape = bytes(clear[340:])
hdr, data = tape[:44], tape[44:]
n = len(data) // 16
seats = [7, 2, 13, 5, 0, 11, 4, 15, 8, 1, 12, 3, 14, 6, 9, 10]   # seat numbers in tape order
takes = {}
for i, s in enumerate(seats):
    t = data[i*n:(i+1)*n]
    takes[s] = t[::-1] if s % 2 else t                              # odd seats sang backwards
body = bytearray()
for t in range(n):                                                  # one beat from each seat 00..15, repeat
    for s in range(16):
        body.append(takes[s][t])
wav = hdr + bytes(body)
crc = zlib.crc32(wav)
print('\n[stage 3] tape CRC32 = %08x (expected cce47224) -> %s' % (crc, 'OK' if crc == 0xCCE47224 else 'MISMATCH'))
open('out.wav', 'wb').write(wav)

# ---------------- Stage 4: spectrogram (Hann 256, stride 128, low freq at bottom, time to the east)
sr, a = wavfile.read('out.wav')
a = a.astype(float) - 128
S = np.array([np.abs(np.fft.rfft(a[i:i+256] * np.hanning(256))) for i in range(0, len(a) - 256, 128)]).T
plt.figure(figsize=(24, 6))
plt.imshow(np.log1p(S), origin='lower', aspect='auto')
plt.savefig('spectrogram.png', dpi=70)
print('\n[stage 4] wrote out.wav and spectrogram.png - the flag is written in the spectrogram')
print('FLAG: BYPASS_CTF{DUSK_F4LLS_TW1CE}  (read from spectrogram.png)')
