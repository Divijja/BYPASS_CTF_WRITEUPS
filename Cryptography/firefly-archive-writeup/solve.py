#!/usr/bin/env python3
"""Firefly Archive (BYPASS CTF) solver.

Usage:  python solve.py [challenge_dir]     (default: ./challenge)

1. Decompose each archive (vellum, glass) into 21 second-order jets
   (point, slope, curvature) via the moment/Hankel matrix and the
   multiplication operators M_x, M_y over F_p, eigenvalues in F_{p^2}.
2. Recover the 7 lines (vellum) and 7 conics (glass), match them while
   respecting Galois conjugation, and fit the inverse quadratic Cremona map.
3. Pull the glass jets back, take curvature_B - curvature_A, derive the key,
   check the MAC and decrypt the flag.
"""
import sys, os, json, math, itertools, hashlib, hmac

CHAL = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'challenge'))
sys.path.insert(0, CHAL)
from jet_spec import K, P, DEGREE, key_for
from challenge import transform_quadratic_jet
from sympy.polys.galoistools import gf_factor
from sympy.polys.domains import ZZ
import sympy, warnings
warnings.filterwarnings("ignore")

d = json.load(open(os.path.join(CHAL, 'instance.json')))
ZERO, ONE = K(0), K(1)
D = 12


def moments(coeffs):
    L = {}
    for a, b, c in coeffs:
        L[a, b] = c * pow(math.comb(DEGREE, a) * math.comb(DEGREE - a, b), -1, P) % P
    return L


def rref_rows(M, p=P):
    """return indices of independent rows (greedy)"""
    basis = []  # (pivot, row)
    idx = []
    for k, row in enumerate(M):
        r = row[:]
        for piv, br in basis:
            if r[piv]:
                f = r[piv]
                r = [(x - f * y) % p for x, y in zip(r, br)]
        nz = next((j for j, x in enumerate(r) if x), None)
        if nz is None:
            continue
        inv = pow(r[nz], -1, p)
        r = [x * inv % p for x in r]
        # reduce existing
        nb = []
        for piv, br in basis:
            if br[nz]:
                f = br[nz]
                br = [(x - f * y) % p for x, y in zip(br, r)]
            nb.append((piv, br))
        basis = nb + [(nz, r)]
        idx.append(k)
    return idx


def solve_mod(A, B, p=P):
    """A n x n, B n x m; return A^{-1} B mod p"""
    n = len(A)
    M = [A[i][:] + B[i][:] for i in range(n)]
    for c in range(n):
        r = next(r for r in range(c, n) if M[r][c])
        M[c], M[r] = M[r], M[c]
        inv = pow(M[c][c], -1, p)
        M[c] = [x * inv % p for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [(x - f * y) % p for x, y in zip(M[r], M[c])]
    return [row[n:] for row in M]


def kmat_kernel(M):
    """kernel of matrix over K (list of rows)"""
    rows = [r[:] for r in M]
    ncol = len(rows[0])
    pivs = []
    rr = 0
    for c in range(ncol):
        r = next((r for r in range(rr, len(rows)) if rows[r][c]), None)
        if r is None:
            continue
        rows[rr], rows[r] = rows[r], rows[rr]
        inv = rows[rr][c].inverse()
        rows[rr] = [x * inv for x in rows[rr]]
        for r2 in range(len(rows)):
            if r2 != rr and rows[r2][c]:
                f = rows[r2][c]
                rows[r2] = [x - f * y for x, y in zip(rows[r2], rows[rr])]
        pivs.append(c)
        rr += 1
    free = [c for c in range(ncol) if c not in pivs]
    ker = []
    for fc in free:
        v = [ZERO] * ncol
        v[fc] = ONE
        for i, pc in enumerate(pivs):
            v[pc] = -rows[i][fc]
        ker.append(v)
    return ker


def kmv(M, v):
    return [sum((a * b for a, b in zip(row, v)), ZERO) for row in M]


def sqrtp(a):
    r = pow(a, (P + 1) // 4, P)
    assert r * r % P == a % P
    return r


def charpoly_mod(A, p=P):
    """Hessenberg reduction then recurrence; returns coefficient list high->low"""
    n = len(A)
    H = [r[:] for r in A]
    for m in range(1, n - 1):
        piv = next((i for i in range(m, n) if H[i][m - 1]), None)
        if piv is None:
            continue
        if piv != m:
            H[m], H[piv] = H[piv], H[m]
            for r in H:
                r[m], r[piv] = r[piv], r[m]
        inv = pow(H[m][m - 1], -1, p)
        for i in range(m + 1, n):
            u = H[i][m - 1] * inv % p
            if u:
                H[i] = [(a - u * b) % p for a, b in zip(H[i], H[m])]
                for r in H:
                    r[m] = (r[m] + u * r[i]) % p
    # recurrence
    polys = [[1]]  # p_0 = 1 (coeffs low->high)

    def sub(a, b):
        m = max(len(a), len(b))
        a = a + [0] * (m - len(a)); b = b + [0] * (m - len(b))
        return [(x - y) % p for x, y in zip(a, b)]
    for k in range(n):
        # p_{k+1} = (x - h_kk) p_k - sum_{i<k} h_ik * prod_{j=i+1..k} h_{j,j-1} * p_i
        pk = polys[-1]
        new = sub([0] + pk, [H[k][k] * c % p for c in pk])
        t = 1
        for i in range(k - 1, -1, -1):
            t = t * H[i + 1][i] % p
            coef = H[i][k] * t % p
            if coef:
                new = sub(new, [coef * c % p for c in polys[i]])
        polys.append(new)
    return list(reversed(polys[-1]))


def decompose(coeffs):
    L = moments(coeffs)
    mons = [(a, b) for t in range(D + 1) for a in range(t + 1) for b in [t - a]]
    H = [[L[m[0] + n[0], m[1] + n[1]] for n in mons] for m in mons]
    idx = rref_rows(H)
    print('rank', len(idx))
    B = [mons[i] for i in idx]
    HB = [[L[m[0] + n[0], m[1] + n[1]] for n in B] for m in B]
    HX = [[L[m[0] + n[0] + 1, m[1] + n[1]] for n in B] for m in B]
    HY = [[L[m[0] + n[0], m[1] + n[1] + 1] for n in B] for m in B]
    Mx = solve_mod(HB, HX)
    My = solve_mod(HB, HY)
    n = len(B)
    # char poly of Mx via sympy over GF(p)
    x = sympy.symbols('x')
    _, facs = gf_factor(charpoly_mod(Mx), P, ZZ)
    roots = []
    for f, e in facs:
        cs = [int(c) % P for c in f]
        cs = [c * pow(cs[0], -1, P) % P for c in cs]
        if len(cs) == 2:
            roots.append((K(-cs[1]), e))
        elif len(cs) == 3:
            b, c = cs[1], cs[2]
            disc = (b * b - 4 * c) % P
            s = K(0, sqrtp((-disc) % P))  # sqrt(disc)= i*sqrt(-disc)
            inv2 = pow(2, -1, P)
            roots.append(((K(-b) + s) * inv2, e))
            roots.append(((K(-b) - s) * inv2, e))
        else:
            raise Exception('deg %d' % len(cs))
    print('roots', len(roots), set(e for _, e in roots))
    MxK = [[K(v) for v in row] for row in Mx]
    MyK = [[K(v) for v in row] for row in My]
    jets = []
    for x0, e in roots:
        N = [[MxK[i][j] - (x0 if i == j else ZERO) for j in range(n)] for i in range(n)]
        # kernel of N^3
        N2 = [[sum((N[i][k] * N[k][j] for k in range(n)), ZERO) for j in range(n)] for i in range(n)]
        N3 = [[sum((N2[i][k] * N[k][j] for k in range(n)), ZERO) for j in range(n)] for i in range(n)]
        ker = kmat_kernel(N3)
        assert len(ker) == 3, len(ker)
        e0 = next(v for v in ker if any(kmv(N2, v)))
        e1 = kmv(N, e0)
        e2 = kmv(N, e1)
        ye = kmv(MyK, e0)
        # solve ye = y0 e0 + s e1 + c e2
        A = [[e0[i], e1[i], e2[i], ye[i]] for i in range(n)]
        ker2 = kmat_kernel(A)
        assert len(ker2) == 1
        v = ker2[0]
        sc = -(v[3].inverse())
        y0, s, c = v[0] * sc, v[1] * sc, v[2] * sc
        jets.append((x0, y0, s, c))
    return jets



# ---------------------------------------------------------------- step 1
print('[*] decomposing vellum ...')
A = decompose(d['vellum'])
print('[*] decomposing glass ...')
G = decompose(d['glass'])

# ---------------------------------------------------------------- step 2/3
def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def normalize(v):
    s = next(a for a in v if a).inverse()
    return tuple(a*s for a in v)


def conj(t):
    return tuple(x.conjugate() for x in t)

# lines among vellum points
Ppts = [j[:2] for j in A]
by_line = {}
for i, j in itertools.combinations(range(21), 2):
    l = normalize(cross((*Ppts[i], ONE), (*Ppts[j], ONE)))
    by_line.setdefault(l, set()).update((i, j))
lines = [sorted(s) for s in by_line.values() if len(s) >= 6]
print('lines', len(lines), [len(s) for s in lines])

# conics among glass points
Qpts = [j[:2] for j in G]


def mono(p):
    x, y = p
    return [x*x, x*y, y*y, x, y, ONE]

Mq = [mono(p) for p in Qpts]
conics = set()
for sub in itertools.combinations(range(21), 5):
    if any(set(sub) <= c for c in conics):
        continue
    ker = kmat_kernel([Mq[i] for i in sub])
    if len(ker) != 1:
        continue
    v = ker[0]
    on = frozenset(k for k in range(21) if not sum((a*b for a, b in zip(v, Mq[k])), ZERO))
    if len(on) >= 6:
        conics.add(on)
conics = [sorted(c) for c in conics]
print('conics', len(conics), [len(c) for c in conics])

def pair_index(groups, n):
    m = {}
    for k in range(n):
        g = tuple(sorted(i for i, s in enumerate(groups) if k in s))
        assert len(g) == 2, g
        m[g] = k
    return m

Pidx = pair_index(lines, 21)
Qidx = pair_index(conics, 21)
Pconj = [Ppts.index(conj(p)) for p in Ppts]
Qconj = [Qpts.index(conj(q)) for q in Qpts]
inv_P = {v: k for k, v in Pidx.items()}

for perm in itertools.permutations(range(7)):
    corr = {}
    for g, k in Pidx.items():
        corr[k] = Qidx[tuple(sorted((perm[g[0]], perm[g[1]])))]
    if any(corr[Pconj[k]] != Qconj[corr[k]] for k in range(21)):
        continue
    # fit quadratic map F: Q -> P,  rows of F over (x^2,xy,y^2,x,y,1)
    eqs = []
    for k in range(21):
        px, py = Ppts[k]
        m = mono(Qpts[corr[k]])
        eqs.append(m + [ZERO]*6 + [-px*t for t in m])
        eqs.append([ZERO]*6 + m + [-py*t for t in m])
    ker = kmat_kernel(eqs)
    if len(ker) != 1:
        continue
    v = ker[0]
    F = [v[0:6], v[6:12], v[12:18]]
    print('found map for perm', perm)
    records = []
    ok = True
    for k in range(21):
        back = transform_quadratic_jet(G[corr[k]], F)
        assert back[:2] == Ppts[k]
        if back[2] != A[k][2]:
            ok = False
        records.append((A[k][0], A[k][1], back[3] - A[k][3]))
    print('slopes agree:', ok)
    key = key_for(records)
    ct = bytes.fromhex(d['seal']['ciphertext'])
    mac = hmac.digest(key, b'jet-switch/v1/mac/' + ct, 'sha256')
    print('mac ok:', mac.hex() == d['seal']['mac'])
    pad = hashlib.shake_256(b'jet-switch/v1/pad/' + key).digest(len(ct))
    print(bytes(a ^ b for a, b in zip(ct, pad)))
