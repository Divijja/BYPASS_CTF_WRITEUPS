"""Diff frames sharing a CAP-ID, then verify the SHA256 chain.
Usage: python solve.py footage.avi"""
import os
import sys
from collections import defaultdict
from hashlib import sha256
import cv2
import numpy as np

# Load every frame (greyscale, so one channel is enough)
cap = cv2.VideoCapture(sys.argv[1])
frames = []
while True:
    ok, frame = cap.read()
    if not ok:
        break
    frames.append(frame[:, :, 0])

# Group the CCTV frames by the CAP number drawn in the footer
groups = defaultdict(list)
for i in range(72, 900):                      # skip the title and end cards
    cap_id = frames[i][243:, 132:192] > 100
    groups[cap_id.tobytes()].append(i)

# Subtract frames that share a CAP-ID and amplify the difference
os.makedirs("images/diffs", exist_ok=True)
pairs = [g for g in groups.values() if len(g) > 1]
print(len(pairs), "pairs")
for a, b in pairs:
    diff = cv2.absdiff(frames[a][:240], frames[b][:240])
    cv2.imwrite(f"images/diffs/diff_{a}_{b}.png", cv2.convertScaleAbs(diff, alpha=60))

# Records read from the diff images: (seq, prev, next, data)
records = [
    (1, "9f07be62", "693a93d0", "BYPASS_CTF{"),
    (2, "693a93d0", "90ac1074", "th3_w4rd_"),
    (2, "693a93d0", "1cc6824c", "th3_r3l4y_"),
    (2, "693a93d0", "84437af6", "th3_c4m3r4_"),
    (2, "177cb821", "e60c0ef2", "br0k3n_"),
    (3, "616aaf03", "f939324b", "n0_s1gn4l_"),
    (3, "84437af6", "8238ab5a", "n3v3r_"),
    (3, "90ac1074", "0669f8d2", "w4s_"),
    (3, "84437af6", "04a46b25", "4lw4ys_"),
    (3, "84437af6", "ae1f3985", "st1ll_"),
    (3, "1cc6824c", "2009f83e", "n3v3r_"),
    (4, "ae1f3985", "3fe8e008", "h3r3"),
    (4, "2009f83e", "92f3b4e7", "w3nt_d4rk"),
    (4, "04a46b25", "b6cf587a", "w4tch1ng"),
    (4, "8238ab5a", "edf64ad1", "l0st_f0r3v3r"),
    (4, "0669f8d2", "fbd226d1", "n3v3r_3mpty"),
    (4, "8238ab5a", "d52a77bc", "bl1nk3d"),
    (5, "fbd226d1", "28aba32f", "}"),
    (5, "d52a77bc", "61c61436", "}"),
    (5, "92f3b4e7", "a769b943", "}"),
]

def walk(prev, seq, text):
    if seq == 6:
        print("VALID  " if prev == "61c61436" else "decoy  ", text, prev)
        return
    for s, p, n, data in records:
        if s == seq and p == prev:
            tag = sha256(f"{p}|{s:02d}|{data}".encode()).hexdigest()[:8]
            if tag == n:
                walk(n, seq + 1, text + data)

walk("9f07be62", 1, "")
