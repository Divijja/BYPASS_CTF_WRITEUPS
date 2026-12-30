"""Recon: list the AVI structure, then save the title card, end card and a contact sheet.
Usage: python recon.py footage.avi"""
import os
import struct
import sys
from collections import Counter

import cv2
import numpy as np

path = sys.argv[1]
os.makedirs("images", exist_ok=True)
data = open(path, "rb").read()


def walk(off, end, depth=0):
    seen = Counter()
    while off + 8 <= end:
        tag = data[off:off + 4]
        size = struct.unpack("<I", data[off + 4:off + 8])[0]
        if tag in (b"RIFF", b"LIST"):
            print("  " * depth, off, tag, size, data[off + 8:off + 12])
            walk(off + 12, off + 8 + size, depth + 1)
        else:
            seen[tag] += 1
        off += 8 + size + (size & 1)
    if seen:
        print("  " * depth, dict(seen))


print("file size:", len(data))
walk(0, len(data))

cap = cv2.VideoCapture(path)
frames = []
while True:
    ok, frame = cap.read()
    if not ok:
        break
    frames.append(frame[:, :, 0])
print("frames:", len(frames), "size:", frames[0].shape[::-1])

cv2.imwrite("images/title_card.png", frames[0])
cv2.imwrite("images/end_card.png", frames[-1])
pick = [frames[i] for i in np.linspace(0, len(frames) - 1, 16).astype(int)]
cv2.imwrite("images/contact_sheet.png",
            np.vstack([np.hstack(pick[k:k + 4]) for k in range(0, 16, 4)]))
