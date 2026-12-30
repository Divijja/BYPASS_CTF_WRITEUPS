import numpy as np, itertools, hashlib, sys
base = ""  # run from this folder
S = np.load(base + "S.npy")
R0, C0 = int(sys.argv[1]), int(sys.argv[2])   # square origin row, col
Y = S[R0:R0 + 208, C0:C0 + 208]
print("neg", (Y < 0).sum())
perms = list(itertools.permutations(range(4)))
def comp(p, q):  # p(q(x))
    return tuple(p[q[x]] for x in range(4))
def inv(p):
    r = [0] * 4
    for i, v in enumerate(p): r[v] = i
    return tuple(r)
def xa(i, j):
    return hashlib.sha256(("[%d,%d]" % (i, j)).encode()).digest()[0] % 4
X = np.array([[xa(i, j) for j in range(16)] for i in range(16)])
# solve anchor: R_0 = id; Y_ij = R_i(C_j(X_ij))
Rr = {0: tuple(range(4))}
Cc = {}
for j in range(16):
    c = [p for p in perms if p[X[0][j]] == Y[0, j]]
    Cc[j] = c
# backtracking over C_j candidates and R_i
sols = []
def rows_ok(Cs):
    Rs = {0: tuple(range(4))}
    for i in range(1, 16):
        cand = [p for p in perms if all(p[Cs[j][X[i][j]]] == Y[i, j] for j in range(16))]
        if not cand: return None
        Rs[i] = cand
    return Rs
# use column-by-column constraint: choose each C_j with 6 options (4 fixed) -> 6^16 too many; do iterative propagation
Rcand = {i: list(perms) for i in range(1, 16)}; Rcand[0] = [tuple(range(4))]
Ccand = {j: list(Cc[j]) for j in range(16)}
changed = True
while changed:
    changed = False
    for j in range(16):
        new = [c for c in Ccand[j] if all(any(r[c[X[i][j]]] == Y[i, j] for r in Rcand[i]) for i in range(16))]
        if len(new) != len(Ccand[j]): Ccand[j] = new; changed = True
    for i in range(1, 16):
        new = [r for r in Rcand[i] if all(any(r[c[X[i][j]]] == Y[i, j] for c in Ccand[j]) for j in range(16))]
        if len(new) != len(Rcand[i]): Rcand[i] = new; changed = True
print("C sizes", [len(Ccand[j]) for j in range(16)])
print("R sizes", [len(Rcand[i]) for i in range(16)])
np.save(base + "Ysq.npy", Y)
