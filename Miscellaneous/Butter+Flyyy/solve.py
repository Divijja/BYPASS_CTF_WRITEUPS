#!/usr/bin/env python3
"""Butter+Flyyy solver. Usage: python3 solve.py <handout folder>"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "handout")
words = ["i", "am", "a", "good", "boy"]

img = np.hstack([np.array(Image.open(folder / f"{w}.png").convert("RGB")) for w in words])
data = np.packbits(img.ravel() & 1).tobytes()  # row-major, RGB, MSB first

flag = re.search(rb"BYPASS_CTF\{[^}]*\}", data)
print(flag.group().decode() if flag else "flag not found")
