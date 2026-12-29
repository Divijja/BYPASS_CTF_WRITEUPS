import json, sys, time
from flint import fmpz_mat, nmod_mat

data = json.load(open(sys.argv[1]))
caps = data["captures"]
idx = int(sys.argv[2])
q, rows = caps[idx]
rows = sorted(rows)  # by t
ts = [r[0] for r in rows]
M = []
for t, g, a, b in rows:
    gi = pow(g, -1, q)
    M.append([(x*gi) % q for x in a] + [(y*gi) % q for y in b])
n = len(M); w = len(M[0])
print("q", q, "rows", n, "width", w)

# find pivot rows: Gaussian elimination mod q to pick 44 independent rows
Mm = nmod_mat(n, w, [v for r in M for v in r], q)
# choose pivots greedily: row-reduce transpose
import numpy as np
def pivots(M, q):
    n = len(M); w = len(M[0])
    basis = []  # (pivotcol, vec)
    piv_rows = []
    red = []
    for i in range(n):
        v = M[i][:]
        for pc, bv in red:
            if v[pc]:
                f = v[pc]
                v = [(x - f*y) % q for x, y in zip(v, bv)]
        nz = next((j for j in range(w) if v[j]), None)
        if nz is not None:
            inv = pow(v[nz], -1, q)
            v = [(x*inv) % q for x in v]
            red.append((nz, v))
            piv_rows.append(i)
        if len(piv_rows) == w: break
    return piv_rows
P = pivots(M, q)
print("pivots", len(P))
Q = [i for i in range(n) if i not in set(P)]
M1 = nmod_mat(w, w, [M[i][j] for i in P for j in range(w)], q)
M1inv = M1.inv()
# basis: for each non-pivot row i: c = e_i - M_i M1^{-1} on pivot coords
order = Q + P  # coordinates: non-pivots first then pivots
B = []
for i in Q:
    Mi = nmod_mat(1, w, M[i], q)
    coef = Mi * M1inv
    row = [0]*n
    row[order.index(i)] = 1
    for k, p in enumerate(P):
        row[order.index(p)] = (-int(coef[0, k])) % q
    B.append(row)
for p in P:
    row = [0]*n
    row[order.index(p)] = q
    B.append(row)
B = fmpz_mat(B)
# sanity: check kernel property
t0 = time.time()
R = B.lll()
print("LLL time", time.time()-t0)
import math
RL = [[int(x) for x in row] for row in R.tolist()]
norms = sorted(math.sqrt(sum(x*x for x in row)) for row in RL)
print([round(x,1) for x in norms[:10]])
print([round(x,1) for x in norms[100:132]])
# save
json.dump({"q": q, "order": order, "ts": ts, "R": RL}, open(sys.argv[3], "w"))
