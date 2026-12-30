import numpy as np, itertools, hashlib
base = ""  # run from this folder
exec(open(base + "solve.py").read().split("np.save(base")[0].replace("sys.argv[1]", "78").replace("sys.argv[2]", "40"))
R = {i: Rcand[i][0] for i in range(16)}
C = {j: Ccand[j][0] for j in range(16)}
# data rows i>=16: Y[i,j] = R_i(C_j(j%4)) for j in 0..7
for i in range(16, 208):
    cand = [p for p in perms if all(p[C[j][j % 4]] == Y[i, j] for j in range(8))]
    if len(cand) != 1: print("row", i, len(cand))
    R[i] = cand[0] if cand else tuple(range(4))
for j in range(16, 208):
    cand = [p for p in perms if all(R[i][p[i % 4]] == Y[i, j] for i in range(8))]
    if len(cand) != 1: print("col", j, len(cand))
    C[j] = cand[0] if cand else tuple(range(4))
Xd = np.zeros((208, 208), int)
bad = 0
for i in range(208):
    ri = inv(R[i])
    for j in range(208):
        Xd[i, j] = inv(C[j])[ri[Y[i, j]]]
# verify known: rail regions
chk1 = all(Xd[i, j] == xa(i, j) for i in range(16) for j in range(16))
chk2 = all(Xd[i, j] == j % 4 for i in range(16, 208) for j in range(8))
chk3 = all(Xd[i, j] == i % 4 for i in range(8) for j in range(16, 208))
print("checks", chk1, chk2, chk3)
np.save(base + "Xd.npy", Xd)
inner = Xd[16:, 16:]
print(np.bincount(inner.ravel()))
for r in range(0, 6):
    print("".join(map(str, inner[r, :96])))
# rows 8..15 of data cols and cols 8..15 of data rows:
print("rail extras rows8-15, data cols:", Xd[8:16, 16:48])
print("rail extras cols8-15, data rows:", Xd[16:48, 8:16].T)
