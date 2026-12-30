import json, hashlib, hmac, itertools
from ortools.sat.python import cp_model
base = ""  # run from this folder
d = open(base + "payload_place_row.bin", "rb").read()
n = int.from_bytes(d[4:6], "big")
J = json.loads(d[6:6 + n])
rec = d[6 + n:6 + n + 2304]
cells = []
for k in range(256):
    b = rec[k * 9:(k + 1) * 9]
    g = int.from_bytes(b[0:2], "big")
    gA, gB, gC = (g >> 8) & 15, (g >> 4) & 15, g & 15
    mA, mB, mC = (int.from_bytes(b[2 + 2 * t:4 + 2 * t], "big") for t in range(3))
    cells.append((k // 16, k % 16, gA, gB, gC, mA, mB, mC, b[8]))
print(cells[:3], g >> 12)
m = cp_model.CpModel()
V = [[[m.NewIntVar(0, 15, f"v{t}_{c[0]}_{c[1]}") for c in cells] for t in range(1)] for _ in range(1)]
# variables per grid per cell
var = [[m.NewIntVar(0, 15, f"g{t}_{k}") for k in range(256)] for t in range(3)]
for k, c in enumerate(cells):
    for t in range(3):
        mask = c[5 + t]
        m.AddAllowedAssignments([var[t][k]], [(v,) for v in range(16) if mask >> v & 1])
for t in range(3):
    for r in range(16):
        m.AddAllDifferent([var[t][r * 16 + c] for c in range(16)])
    for c in range(16):
        m.AddAllDifferent([var[t][r * 16 + c] for r in range(16)])
    for g in range(16):
        m.AddAllDifferent([var[t][k] for k, c in enumerate(cells) if c[2 + t] == g])
# orthogonality: pair code distinct
for a, b in ((0, 1), (1, 2), (0, 2)):
    codes = []
    for k in range(256):
        cv = m.NewIntVar(0, 255, f"o{a}{b}_{k}")
        m.Add(cv == var[a][k] * 16 + var[b][k])
        codes.append(cv)
    m.AddAllDifferent(codes)
# relation
rel = [(3 * a + 5 * b + 7 * c + a * b + b * c + c * a) % 13 for a in range(16) for b in range(16) for c in range(16)]
for k, c in enumerate(cells):
    allowed = [(a, b, cc) for a in range(16) for b in range(16) for cc in range(16)
               if (3 * a + 5 * b + 7 * cc + a * b + b * cc + cc * a) % 13 == c[8]
               and c[5] >> a & 1 and c[6] >> b & 1 and c[7] >> cc & 1]
    m.AddAllowedAssignments([var[0][k], var[1][k], var[2][k]], allowed)
s = cp_model.CpSolver()
s.parameters.max_time_in_seconds = 600
s.parameters.num_workers = 8
r = s.Solve(m)
print(s.StatusName(r))
G = [[[s.Value(var[t][rr * 16 + cc]) for cc in range(16)] for rr in range(16)] for t in range(3)]
json.dump({"G": G, "cells": cells}, open(base + "grids.json", "w"))
for t in range(3):
    print("\n".join(" ".join("%2d" % v for v in row) for row in G[t])); print()
