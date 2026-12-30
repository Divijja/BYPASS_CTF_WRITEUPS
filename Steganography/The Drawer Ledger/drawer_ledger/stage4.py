import json, hashlib, hmac, itertools
import numpy as np
base = ""  # run from this folder
# regenerate stage-2 plaintext
exec(open(base + "stage3.py").read().split("print(pt.decode")[0].replace("print(", "(lambda *a, **k: None)("))
P = json.loads(pt)
tabs = []
for v in P["views"]:
    raw = bytes.fromhex(v["data"])
    t = np.zeros(1024, int)
    for j in range(1024):
        bit = (raw[j // 8] >> (7 - j % 8)) & 1
        t[(v["a"] * j + v["b"]) % 1024] = bit
    tabs.append(t)
T = np.array(tabs)
maj = (T.sum(axis=0) >= 2).astype(int)
print("diff between views:", [(T[i] != maj).sum() for i in range(3)])
w = maj.copy()
coef = {}
N = 10
masks_by_deg = {d: [m for m in range(1024) if bin(m).count("1") == d] for d in range(5)}
xs = np.arange(1024)
for d in range(4, -1, -1):
    for m in masks_by_deg[d]:
        others = [i for i in range(N) if not (m >> i) & 1]
        mvars = [i for i in range(N) if (m >> i) & 1]
        votes = []
        for t in range(1 << len(others)):
            base_x = 0
            for k, i in enumerate(others):
                if (t >> k) & 1: base_x |= 1 << i
            s = 0
            for u in range(1 << len(mvars)):
                x = base_x
                for k, i in enumerate(mvars):
                    if (u >> k) & 1: x |= 1 << i
                s ^= int(w[x])
            votes.append(s)
        c = 1 if sum(votes) * 2 > len(votes) else 0
        coef[m] = c
        if c:
            w = w ^ ((xs & m) == m).astype(int)
F = np.zeros(1024, int)
for m, c in coef.items():
    if c: F ^= ((xs & m) == m).astype(int)
print("distance from majority:", int((F != maj).sum()), [int((F != T[i]).sum()) for i in range(3)])
material = json.dumps([[m, coef[m]] for m in sorted(coef)], separators=(",", ":"))
key = hashlib.sha256(material.encode()).digest()
ct = bytes.fromhex(P["sealed"]["ciphertext"])
stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range((len(ct) + 31) // 32))
pt2 = bytes(a ^ b for a, b in zip(ct, stream))
print(hashlib.sha256(pt2).hexdigest() == P["sealed"]["sha256"])
print(pt2)
