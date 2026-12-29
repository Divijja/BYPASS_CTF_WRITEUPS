import json, sys, time, math
from flint import fmpz_mat, nmod_mat

def build_T(rows, q):
    rows = sorted(rows)
    ts = [r[0] for r in rows]
    T = []
    for t, g, a, b in rows:
        gi = pow(g, -1, q)
        T.append([(x*gi) % q for x in a] + [(y*gi) % q for y in b])
    return ts, T

def left_kernel(T, q):
    n = len(T); w = len(T[0])
    Tt = nmod_mat(w, n, [T[i][j] for j in range(w) for i in range(n)], q)  # w x n
    X, nullity = Tt.nullspace()
    # columns 0..nullity-1 of X (n x n) are basis vectors
    return [[int(X[i, k]) for i in range(n)] for k in range(nullity)]

def run(path, order, out):
    data = json.load(open(path))
    caps = data["captures"]
    D = 144
    B = fmpz_mat(D, D, [1 if i == j else 0 for i in range(D) for j in range(D)])
    for step, ci in enumerate(order):
        q, rows = caps[ci]
        t0 = time.time()
        ts, T = build_T(rows, q)
        K = left_kernel(T, q)           # 88 vectors over present rows
        assert len(K) == len(ts) - 44, len(K)
        # embed in D coords
        Mf = [[0]*D for _ in K]
        for r, vec in enumerate(K):
            for pos, t in enumerate(ts):
                Mf[r][t] = vec[pos]
        Mfull = nmod_mat(len(K), D, [v for row in Mf for v in row], q)
        Bq = nmod_mat(D, D, [int(x) % q for x in B.entries()], q)
        G = Mfull * Bq.transpose()      # (88 x D) ; lambda B x = ... G lambda^T = 0
        Nn, nul = G.nullspace()
        lam = nmod_mat(nul, D, [int(Nn[i, k]) for k in range(nul) for i in range(D)], q)
        R = lam.rref()[0]
        rows_r = [[int(R[i, j]) for j in range(D)] for i in range(nul)]
        piv = []
        for r in rows_r:
            piv.append(next(j for j in range(D) if r[j]))
        basis = rows_r[:]
        for j in range(D):
            if j not in set(piv):
                e = [0]*D; e[j] = q; basis.append(e)
        Lam = fmpz_mat(basis)
        Bn = (Lam * B).lll()
        B = Bn
        norms = sorted(math.log2(max(1.0, math.sqrt(sum(int(x)**2 for x in row)))) for row in B.tolist())
        print(f"step {step} prime {q} nullity {nul} time {time.time()-t0:.1f}s  log2 norms first/13th/14th/last: {norms[0]:.1f} {norms[12]:.1f} {norms[13]:.1f} {norms[-1]:.1f}", flush=True)
    json.dump([[int(x) for x in row] for row in B.tolist()], open(out, "w"))

if __name__ == "__main__":
    run(sys.argv[1], list(range(12)), sys.argv[2])
