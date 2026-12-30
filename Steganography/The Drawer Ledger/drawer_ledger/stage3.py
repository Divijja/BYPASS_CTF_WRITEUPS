import json, hashlib, hmac, sys
from ortools.sat.python import cp_model
base = ""  # run from this folder
D = json.load(open(base + "grids.json")); G = D["G"]; cells = D["cells"]
d = open(base + "payload_place_row.bin", "rb").read()
n = int.from_bytes(d[4:6], "big"); J = json.loads(d[6:6 + n])
info = []
for k, c in enumerate(cells):
    r, cc, gA, gB, gC, mA, mB, mC, rel = c
    A, B, C = G[0][r][cc], G[1][r][cc], G[2][r][cc]
    cost = ((mA * 131 + mB * 137 + mC * 149 + gA * 73 + gB * 193 + gC * 211) ^ (r * 257 + cc * 19 + A * 37 + B * 41 + C * 43)) % 65521
    info.append((r, cc, A, B, C, gA, gB, gC, cost))
m = cp_model.CpModel()
x = [m.NewBoolVar(f"x{k}") for k in range(256)]
for idx in range(8):
    # idx 0 row,1 col,2 A,3 B,4 C,5 gA,6 gB,7 gC
    for v in range(16):
        m.AddExactlyOne([x[k] for k in range(256) if info[k][idx] == v])
m.Minimize(sum(info[k][8] * x[k] for k in range(256)))
s = cp_model.CpSolver(); s.parameters.num_workers = 8; s.parameters.max_time_in_seconds = 300
r = s.Solve(m)
print(s.StatusName(r), s.ObjectiveValue(), "expected", J["minimum_cost"])
sel = sorted([info[k][:8] for k in range(256) if s.Value(x[k])])
print(sel)
material = json.dumps([G[0], G[1], G[2], [list(t) for t in sel]], separators=(",", ":"))
key = hashlib.sha256(material.encode()).digest()
ct = bytes.fromhex(J["sealed"]["ciphertext"])
stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range((len(ct) + 31) // 32))
pt = bytes(a ^ b for a, b in zip(ct, stream))
print(hashlib.sha256(pt).hexdigest() == J["sealed"]["sha256"])
print(pt.decode("utf8", "replace"))
print("grid_sha256 candidates:", hashlib.sha256(json.dumps(G, separators=(",", ":")).encode()).hexdigest(), J["grid_sha256"])
