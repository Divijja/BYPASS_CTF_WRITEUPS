#!/usr/bin/env python3
"""Flatten machine.json + samples.json into in.txt for 2_infer_moves.cpp."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from machine import PARENT, PATH, WIRING, load

messages = load("samples.json")["messages"]
rows = [*WIRING, PATH, PARENT, [len(messages)]]
for m in messages:
    rows += [[len(m["plaintext"]), len(m["word_lengths"])], m["start_windows"],
             [m["plaintext"], m["ciphertext"]], m["word_lengths"], *m["word_end_windows"]]
with open("in.txt", "w") as f:
    for row in rows:
        print(*row, file=f)
print("wrote in.txt")
