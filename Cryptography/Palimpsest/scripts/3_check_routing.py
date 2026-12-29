#!/usr/bin/env python3
"""Test the 'engaged -> parent, otherwise -> child' routing idea on inferred moves.

Uses moves.txt (confidence >= 0.93) plus the calibration traces. Directions are read
off the observed signs, and flips during a pulse are NOT modelled yet, so a few
presses are expected to miss.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from machine import CHILDREN, ENGAGE, PARENT, load

presses = []
for line in open(os.path.join(HERE, "moves.txt")):
    v = line.split()
    if v[2] == "0" and float(v[3]) >= 0.93:
        mask, neg = int(v[4]), int(v[5])
        presses.append((list(map(int, v[6:])), {w: -1 if neg >> w & 1 else 1 for w in range(10) if mask >> w & 1}))
for r in load("short_records.json")["records"]:
    win = r["start_windows"]
    for after in r["windows_after_each_press"]:
        presses.append((win, {w: 1 if (after[w] - win[w]) % 26 == 1 else -1 for w in range(10) if after[w] != win[w]}))
        win = after


def explains(start, win, moved):
    w, seen = start, []
    while w is not None and w != -1 and w not in seen:
        if w not in moved:
            return False
        seen.append(w)
        if (win[w] + moved[w]) % 26 in ENGAGE[w]:
            w = PARENT[w]
        else:
            w = (CHILDREN[w][0] if moved[w] > 0 else CHILDREN[w][-1]) if CHILDREN[w] else None
    return set(seen) == set(moved)


hits = sum(any(explains(s, win, moved) for s in moved) for win, moved in presses)
print(f"routing rule explains {hits} of {len(presses)} presses before flips are modelled")
