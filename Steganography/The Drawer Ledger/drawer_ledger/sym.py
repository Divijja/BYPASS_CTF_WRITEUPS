import numpy as np, collections
from PIL import Image
base = ""  # run from this folder
r = np.load(base + "r.npy").astype(int); C = np.load(base + "C.npy").astype(int)
J = collections.defaultdict(lambda: np.zeros((4, 4), int))
cells = {}
for j in range(288):
    for i in range(288):
        cc = C[j*8:j*8+8, i*8:i*8+8].ravel(); rr = r[j*8:j*8+8, i*8:i*8+8].ravel()
        d = {}
        for x, y in zip(cc, rr): d[x] = y
        cells[(j, i)] = d
        ks = sorted(d)
        for a in range(len(ks)):
            for b in range(a+1, len(ks)):
                J[(ks[a], ks[b])][d[ks[a]], d[ks[b]]] += 1
# rho[c][k] = rank of color c for symbol k; reference color 34: rho = identity
rho = {34: list(range(4))}
adj = collections.defaultdict(list)
for (a, b), M in J.items():
    adj[a].append((b, M)); adj[b].append((a, M.T))
q = [34]
while q:
    a = q.pop(0)
    for b, M in adj[a]:
        if b in rho: continue
        # M[ra, rb] with a first
        if (a, b) in J: Mab = J[(a, b)]
        else: Mab = J[(b, a)].T
        # for symbol k: ra = rho[a][k]; rb = argmax Mab[ra]
        rb = []
        ok = True
        for k in range(4):
            ra = rho[a][k]
            row = Mab[ra]
            if row.sum() < 20: ok = False; break
            rb.append(int(row.argmax()))
        if ok and len(set(rb)) == 4:
            rho[b] = rb; q.append(b)
print(len(rho), "colors solved of", len({c for d in cells.values() for c in d}))
inv = {c: {v: k for k, v in enumerate(p)} for c, p in rho.items()}
S = np.full((288, 288), -1); agree = 0; dis = 0
for (j, i), d in cells.items():
    votes = collections.Counter(inv[c][v] for c, v in d.items() if c in inv)
    if votes:
        S[j, i] = votes.most_common(1)[0][0]
        if len(votes) > 1: dis += 1
print("disagree cells", dis)
np.save(base + "S.npy", S)
img = np.where(S < 0, 128, S * 85).astype(np.uint8)
Image.fromarray(img).resize((288*3, 288*3), Image.NEAREST).save(base + "S.png")
print(np.bincount(S.ravel() + 1))
