#!/usr/bin/env python3
"""Nocturne Relay - full solver (BYPASS CTF)

  pip install numpy ortools
  python3 nocturne_solve.py Nocturne_Relay.wav [-v]

Stage 1  parse the RIFF chunks (nrly / nIDX / nARC hold the specs and archive)
Stage 2  demodulate the DTMF hidden in L-R, Hamming-correct, rebuild the key
Stage 3  walk the 61-record archive; every record's answers decrypt the next
"""

import base64
import contextlib
import hashlib
import io
import itertools
import json
import random
import struct
import sys
import time
import zlib
from collections import Counter, defaultdict
from functools import lru_cache
from math import prod

import numpy as np
from ortools.sat.python import cp_model as cp

sys.setrecursionlimit(10000)
SOLVERS = {}


def puzzle(name):
    def deco(f):
        SOLVERS[name] = f
        return f

    return deco


# ===== Stage 1: RIFF container =====
def riff_chunks(data):
    assert data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    out, o = {}, 12
    while o + 8 <= len(data):
        tag, size = data[o : o + 4], struct.unpack("<I", data[o + 4 : o + 8])[0]
        out[tag.decode("latin1").strip()] = data[o + 8 : o + 8 + size]
        o += 8 + size + (size & 1)
    return out


# ===== Stage 2: hidden DTMF transmission =====
DTMF = np.array([697, 770, 852, 941, 1209, 1336, 1477, 1633])
KEYS = ["123A", "456B", "789C", "*0#D"]
STRETCH = 600 / 615  # tones are 2.5% flat: 615-sample symbols instead of 600


def demod(x, a, b, n):
    """Split x[a:b] into n symbols, return the keys and a tone margin."""
    keys, margin, step = "", [], (b - a) / n
    for k in range(n):
        s = x[int(a + (k + 0.04) * step) : int(a + (k + 0.96) * step)]
        t = np.arange(len(s)) / 8000
        P = np.abs(np.exp(-2j * np.pi * np.outer(DTMF * STRETCH, t)) @ (s * np.hanning(len(s))))
        keys += KEYS[P[:4].argmax()][P[4:].argmax()]
        u, v = np.sort(P[:4]), np.sort(P[4:])
        margin.append(min(u[-1] / u[-2], v[-1] / v[-2]))
    return keys, float(np.median(margin))


def hamming74(b):
    b = b[:]
    s = (b[0] ^ b[2] ^ b[4] ^ b[6]) | (b[1] ^ b[2] ^ b[5] ^ b[6]) << 1 | (b[3] ^ b[4] ^ b[5] ^ b[6]) << 2
    if s:
        b[s - 1] ^= 1
    return b[2] << 3 | b[4] << 2 | b[5] << 1 | b[6]


def recover_dispatch(pcm):
    d = np.frombuffer(pcm, "<i2").reshape(-1, 2).astype(float)
    x = d[:, 0] - d[:, 1]  # the common-mode decoy cancels
    q = np.nonzero(x == 0)[0]
    gaps = np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1)
    gaps = [(int(g[0]), int(g[-1]) + 1) for g in gaps if len(g) > 100]
    bursts = [(gaps[i][1], gaps[i + 1][0]) for i in range(len(gaps) - 1)]
    pilot, _ = demod(x, *bursts[0], 16)
    assert len(set(pilot)) == 16
    hexmap = {c: i for i, c in enumerate(pilot)}
    print(f"[+] pilot {pilot} -> 0123456789ABCDEF")
    frags = defaultdict(list)
    for a, b in bursts[1:]:
        best = (-1,)
        for n in range(int((b - a) / 640), int((b - a) / 470) + 1):
            keys, m = demod(x, a, b, n)
            h = "".join("%X" % hexmap[c] for c in keys)
            best = max(best, (sum(i == j for i, j in zip(h, "DABCA1")), m, n, h))
        _, _, n, h = best
        size = int(h[6:9], 16)
        bits = [int(c) for c in bin(int("1" + h[9:], 16))[3:]]
        r = 2 * size  # codewords; bits are column-interleaved
        nib = [hamming74([bits[c * r + i] for c in range(7)]) for i in range(r)]
        pkt = bytes(nib[i] << 4 | nib[i + 1] for i in range(0, r, 2))
        ok = zlib.crc32(pkt[:-4]) == int.from_bytes(pkt[-4:], "big")
        print(f"    packet {pkt[2]}: {n} symbols, {(b-a)/n:.2f} samples each, crc {'ok' if ok else 'BAD'}")
        if ok:
            frags[pkt[2]].append(pkt[9 : 9 + pkt[8]])
            crc = int.from_bytes(pkt[4:8], "big")
    for combo in itertools.product(*(frags[k] for k in sorted(frags))):
        if zlib.crc32(b"".join(combo)) == crc:  # rejects the forged duplicates
            return zlib.decompress(b"".join(combo))
    raise SystemExit("stream CRC never matched")


# ===== Stage 3: archive =====
def archive_records(narc):
    nib = [c & 15 for c in narc[::2]]  # low nibble of each u16
    c = bytes(nib[i] << 4 | nib[i + 1] for i in range(0, len(nib) - 1, 2))
    out, o = [], 0
    while o + 4 <= len(c):
        n = struct.unpack_from("<I", c, o)[0]
        out.append(c[o + 4 : o + 4 + n])
        o += 4 + n
    return out


def open_record(blob, n, prev):
    """XOR with SHAKE256('NR' || u32be(n) || prev), inflate. None on a wrong key."""
    ks = hashlib.shake_256(b"NR" + struct.pack(">I", n) + prev).digest(len(blob))
    try:
        return zlib.decompress(bytes(a ^ b for a, b in zip(blob, ks)))
    except zlib.error:
        return None


def parse_puzzles(z):
    assert z[:4] == b"NRC4"
    out, o = [], 4
    while o < len(z):
        n = struct.unpack_from("<I", z, o)[0]
        out.append(json.loads(z[o + 4 : o + 4 + n]))
        o += 4 + n
    return out


# ===== Shared maths helpers =====
def sha(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


def gf2(rows, n):
    """rows: (mask,rhs) -> (sol, free)"""
    piv = {}
    for m, r in rows:
        for p, (pm, pr) in piv.items():
            if m >> p & 1:
                m ^= pm
                r ^= pr
        if not m:
            assert r == 0, "inconsistent"
            continue
        p = m.bit_length() - 1
        for q in piv:
            if piv[q][0] >> p & 1:
                piv[q] = (piv[q][0] ^ m, piv[q][1] ^ r)
        piv[p] = (m, r)
    return {p: v[1] for p, v in piv.items()}, [i for i in range(n) if i not in piv]


def modsolve(A, b, p):
    A = [[x % p for x in r] + [y % p] for r, y in zip(A, b)]
    n = len(A[0]) - 1
    r = 0
    pc = []
    for c in range(n):
        k = next((i for i in range(r, len(A)) if A[i][c]), None)
        if k is None:
            continue
        A[r], A[k] = A[k], A[r]
        iv = pow(A[r][c], -1, p)
        A[r] = [x * iv % p for x in A[r]]
        for i in range(len(A)):
            if i != r and A[i][c]:
                f = A[i][c]
                A[i] = [(x - f * y) % p for x, y in zip(A[i], A[r])]
        pc.append(c)
        r += 1
    assert all(not row[-1] for row in A[r:]), "inconsistent"
    assert len(pc) == n, ("free", n - len(pc))
    return [A[i][-1] for i in range(n)]


def cover(rows, ncol, limit=2, prim=None):
    """rows: list of (name, set cols). exact cover via dict-DLX"""
    prim = range(ncol) if prim is None else prim
    Y = {i: list(r) for i, r in enumerate(rows)}
    X = {c: set() for r in rows for c in r}
    for c in prim:
        X.setdefault(c, set())
    P = set(prim)
    for i, r in Y.items():
        for c in r:
            X[c].add(i)
    sols = []

    def sel(r):
        cols = []
        for j in Y[r]:
            for i in X[j]:
                for k in Y[i]:
                    if k != j:
                        X[k].remove(i)
            cols.append(X.pop(j))
        return cols

    def des(r, cols):
        for j in reversed(Y[r]):
            X[j] = cols.pop()
            for i in X[j]:
                for k in Y[i]:
                    if k != j:
                        X[k].add(i)

    def go(s):
        act = [c for c in X if c in P]
        if not act:
            sols.append(s[:])
            return len(sols) >= limit
        c = min(act, key=lambda c: len(X[c]))
        for r in list(X[c]):
            s.append(r)
            cols = sel(r)
            if go(s):
                return True
            des(r, cols)
            s.pop()
        return False

    go([])
    return sols


def polypair(E, d, mb, p, seed=1):
    """E: list of (x,(u,v)); recover two degree-d polys, bad idx"""
    rn = random.Random(seed)
    ev = lambda c, x: sum(a * pow(x, i, p) for i, a in enumerate(c)) % p
    while 1:
        s = rn.sample(E, d + 1)
        S = modsolve([[pow(e[0], i, p) for i in range(d + 1)] for e in s], [sum(e[1]) for e in s], p)
        bad = [i for i, e in enumerate(E) if ev(S, e[0]) != sum(e[1]) % p]
        if len(bad) <= mb:
            break
    G = [e for i, e in enumerate(E) if i not in bad]
    Q = modsolve([[pow(e[0], i, p) for i in range(2 * d + 1)] for e in G], [e[1][0] * e[1][1] for e in G], p)
    D = [0] * (2 * d + 1)
    for i, a in enumerate(S):
        for j, z in enumerate(S):
            D[i + j] += a * z
    D = [(a - 4 * z) % p for a, z in zip(D, Q)]
    W = [0] * (d + 1)
    W[d] = next(r for r in range(p) if r * r % p == D[2 * d])
    iv = pow(2 * W[d], -1, p)
    for k in range(d - 1, -1, -1):
        W[k] = (D[d + k] - sum(W[i] * W[d + k - i] for i in range(k + 1, d))) * iv % p
    i2 = pow(2, -1, p)
    P1 = [(a + z) * i2 % p for a, z in zip(S, W)]
    P2 = [(a - z) * i2 % p for a, z in zip(S, W)]
    assert all(sorted((ev(P1, x), ev(P2, x))) == sorted(v) for x, v in G)
    return sorted((P1, P2)), bad


def mirrors(j):
    b = j["observations"][0]["json"]
    m = j["observations"][1]["json"]
    lo, hi = b["prime_interval"]
    T = b["register_tests"]
    p = min(
        (sum((x * y + z - r) % q != 0 for x, y, z, r in T), q)
        for q in range(lo, hi + 1)
        if all(q % d for d in range(2, 260))
    )[1]
    best = (0,)
    for (x, y), (u, v) in itertools.combinations(b["tag_calibration"], 2):
        g = (y - v) * pow(x - u, -1, p) % p
        h = (y - g * x) % p
        best = max(best, (sum((g * s + h - t) % p == 0 for s, t in b["tag_calibration"]), g, h))
    _, g, h = best
    E = [((r["tag"] - h) * pow(g, -1, p) % p, r["pair"]) for r in m["rows"]]
    P, bad = polypair(E, m["degree"], m["corrupted_pairs"], p)
    return f"{p},{g},{h}|" + "|".join(",".join(map(str, v)) for v in P + [sorted(E[i][0] for i in bad)])


# ===== Puzzle solvers (one per puzzle type) =====
@puzzle("Unwritten Parities")
def solve_unwritten_parities(j):
    o = j["observations"][0]["json"]
    rows = [(1 << int(k), v) for k, v in o["known"].items()] + [
        (sum(1 << c for c in p["cells"]), p["parity"]) for p in o["parities"]
    ]
    s, f = gf2(rows, 169)
    print(f)
    a1 = "".join(str(s[i]) for i in range(169))
    print(zlib.crc32(a1.encode()) == o["checksum"])
    return [a1]


@puzzle("Carry Cipher")
def solve_carry_cipher(j):
    o = j["observations"][0]["json"]
    p = 257
    A = []
    B_ = []
    for xs, ys in o["probes"]:
        sc, k = 1, 0
        for x, y in zip(xs, ys):
            A.append([x, 1, sc])
            B_.append(y - k)
            k = (3 * k + 5 * x + y) % p
            sc = sc * 3 % p
    a, b, S = modsolve(A, B_, p)
    t = []
    for y in o["target"]:
        x = (y - b - S) * pow(a, -1, p) % p
        t.append(x)
        S = (3 * S + 5 * x + y) % p
    a2 = bytes(t).decode()
    print(a2, sha(a2) == o["answer_sha256"])
    return [a2]


@puzzle("Cold Constellation: Twin Plates")
def solve_cold_constellation_twin_plates(j):
    sys.setrecursionlimit(10000)
    o = j["observations"]
    cat = o[0]["json"]["stars"]
    pl = o[1]["json"]
    C = {s[0]: complex(s[1], s[2]) for s in cat}
    ids = list(C)
    Z = np.array([C[i] for i in ids])
    cand = pl["possible_fiducial_ids"]
    cz = np.array([C[i] for i in cand])
    fz = np.array([complex(*f) for f in pl["fiducials"]])
    dz = np.array([complex(*f) for f in pl["detected_stars"]])
    lo, hi = pl["scale_bounds"]
    T = pl["matching_tolerance"]
    best = []
    for refl in (0, 1):
        c = cz.conj() if refl else cz
        ZZ = Z.conj() if refl else Z
        for i in range(60):
            for j in range(60):
                if i == j:
                    continue
                a = (fz[1] - fz[0]) / (c[j] - c[i])
                if not lo - 0.02 <= abs(a) <= hi + 0.02:
                    continue
                b = fz[0] - a * c[i]
                D = abs(fz[:, None] - (a * c + b)[None])
                m = D.argmin(1)
                if D.min(1).max() > 40 or len(set(m)) < 5:
                    continue
                for _ in range(1):  # refine w/ fiducials then all
                    A = np.stack([c[m], np.ones(5)], 1)
                    a, b = np.linalg.lstsq(A, fz, rcond=None)[0]
                r0 = abs(a * c[m] + b - fz).max()
                if r0 > 4.5:
                    continue
                for _ in range(6):
                    E = abs(dz[:, None] - (a * ZZ + b)[None])
                    k = E.argmin(1)
                    ok = E.min(1) <= T
                    X = np.concatenate([c[m], ZZ[k[ok]]])
                    Y = np.concatenate([fz, dz[ok]])
                    a, b = np.linalg.lstsq(np.stack([X, np.ones(len(X))], 1), Y, rcond=None)[0]
                E = abs(dz[:, None] - (a * ZZ + b)[None])
                k = E.argmin(1)
                ok = E.min(1) <= T
                best.append(
                    (
                        int(ok.sum()),
                        float(abs(a * c[m] + b - fz).max()),
                        abs(a),
                        refl,
                        sorted(cand[q] for q in m),
                        sorted(set(ids[q] for q in k[ok])),
                    )
                )
    best.sort(key=lambda z: -z[0])
    seen = []
    for z in best:
        if z[4] not in seen:
            seen.append(z[4])
            print(z[:5], len(z[5]))
    z = best[0]
    a1 = ",".join(z[5]) + "|" + ",".join(z[4])
    assert len(z[5]) == 42
    return [a1]


@puzzle("Circular Bloom: Repeated Islands")
def solve_circular_bloom_repeated_islands(j):
    br = j["observations"][0]["json"]["bridges"]
    o = j["observations"][1]["json"]
    k = 17
    n = o["length"]
    anc = o["anchor"]
    tr = str.maketrans("ACGT", "TGCA")
    rc = lambda s: s.translate(tr)[::-1]
    can = lambda s: min(s, rc(s))
    cnt = Counter(can(r) for r in o["reads"])
    mu = {s: round(v / 6) for s, v in cnt.items() if round(v / 6)}
    print(sum(mu.values()), n, Counter(mu.values()))
    sols = []
    rem = dict(mu)

    def ok(seq):
        D = seq + seq
        for b in br:
            d = b["start_distance"]
            h = 0
            for l, r in ((b["left"], b["right"]), (rc(b["right"]), rc(b["left"]))):
                for i in range(n):
                    if D[i : i + k] == l and (D + seq)[i + d : i + d + k] == r:
                        h = 1
            if not h:
                return False
        return True

    def walk(seq):
        und = []
        while True:
            if len(seq) - k + 1 == n:
                # closure: last k-1 must equal first k-1
                if seq[-(k - 1) :] != seq[: k - 1]:
                    pass
                break
            if len(seq) >= n + k - 1:
                break
            op = [c for c in "ACGT" if rem.get(can(seq[-(k - 1) :] + c), 0) > 0]
            if len(op) != 1:
                break
            seq += op[0]
            q = can(seq[-k:])
            rem[q] -= 1
            und.append(q)
        if len(seq) - k + 1 == n:
            if seq[n:] == seq[: k - 1]:
                sols.append(seq[:n])
        else:
            if len(op) > 1:
                for c in op:
                    q = can(seq[-(k - 1) :] + c)
                    rem[q] -= 1
                    walk(seq + c)
                    rem[q] += 1
        for q in und:
            rem[q] += 1

    rem[can(anc)] -= 1
    walk(anc)
    sols = set(sols)
    g = [s for s in sols if ok(s)]
    print(len(sols), len(g))
    assert len(g) == 1
    return [g[0]]


@puzzle("Broken Telegraph: Lost Codebook")
def solve_broken_telegraph_lost_codebook(j):
    o = j["observations"][0]["json"]
    t = [int(c) for c in o["transmitted_bits"]]
    N = len(t)
    L = o["lanes"]
    order = [i for l in range(L) for i in range(l, N, L)]  # transmitted pos -> original pos
    miss = sorted(k for k, v in o["partial_lengths"].items() if v is None)
    res = []

    def bursts(w):
        return [(s, l) for l in o["burst_lengths"] for s in range(w[0], w[1] - l + 1)]

    B1, B2 = [bursts(w) for w in o["burst_windows"]]
    for pm in set(itertools.permutations(o["erased_length_multiset"])):
        le = dict(o["partial_lengths"])
        le.update(zip(miss, pm))
        code = 0
        pr = None
        cb = {}
        for l, c in sorted((l, c) for c, l in le.items()):
            if pr is not None:
                code = (code + 1) << (l - pr)
            pr = l
            cb[(l, code)] = c
        for b1 in B1:
            for b2 in B2:
                u = t[:]
                for s, l in (b1, b2):
                    for i in range(s, s + l):
                        u[i] ^= 1
                v = [0] * N
                for i, p in enumerate(order):
                    v[p] = u[i]
                out = []
                a = l = 0
                for b in v:
                    a = a << 1 | b
                    l += 1
                    if (l, a) in cb:
                        out.append(cb[(l, a)])
                        a = l = 0
                    elif l > 8:
                        break
                if (
                    l == 0
                    and len(out) == o["plaintext_length"]
                    and zlib.crc32("".join(out).encode()) == o["crc32"]
                ):
                    res.append(
                        "".join(out)
                        + "|"
                        + ",".join("%d:%d" % x for x in (b1, b2))
                        + "|"
                        + ",".join(f"{c}:{le[c]}" for c in miss)
                    )
    print(res)
    return [res[0]]


@puzzle("Nonlinear Parity")
def solve_nonlinear_parity(j):
    o = j["observations"][0]["json"]
    ex = o["examples"]
    mons = [()] + [(i,) for i in range(8)] + list(itertools.combinations(range(8), 2))
    ev = lambda x: sum(1 << m for m, q in enumerate(mons) if all(x >> i & 1 for i in q))
    V = [ev(x) for x in range(256)]
    F = []
    random.seed(1)
    for bit in range(8):
        best = (999,)
        for _ in range(3000):
            try:
                s, f = gf2([(V[x], y >> bit & 1) for x, y in random.sample(ex, 45)], 37)
            except AssertionError:
                continue
            if f:
                continue
            c = sum(v << p for p, v in s.items())
            e = sum((bin(V[x] & c).count("1") & 1) != (y >> bit & 1) for x, y in ex)
            if e < best[0]:
                best = (e, c)
            if e < len(ex) * 0.1:
                break
        F.append(best[1])
        print(bit, best[0], len(ex))
    S = [sum((bin(V[x] & F[b]).count("1") & 1) << b for b in range(8)) for x in range(256)]
    print(len(set(S)))
    m = bytes(S.index(c) for c in o["ciphertext"])
    print(m, zlib.crc32(m) == o["crc32"])
    if zlib.crc32(m) == o["crc32"]:
        return [m.decode() + "|" + bytes(S).hex()]


@puzzle("Two Half-Rounds")
def solve_two_half_rounds(j):
    o = j["observations"][0]["json"]
    F = {}
    G = {}
    for x, y in o["probes"]:
        L, R, l, r = x >> 4, x & 15, y >> 4, y & 15
        assert F.setdefault(R, L ^ l) == L ^ l and G.setdefault(l, R ^ r) == R ^ r
    m = []
    for y in o["target"]:
        l, r = y >> 4, y & 15
        R = r ^ G[l]
        m.append((l ^ F[R]) << 4 | R)
    a1 = bytes(m).decode()
    print(a1, sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Sheared Codebook")
def solve_sheared_codebook(j):
    c = j["observations"][0]["json"]
    k = j["observations"][1]["json"]

    def enc(n):
        d = [n >> 3 & 1, n >> 2 & 1, n >> 1 & 1, n & 1]
        return [d[0] ^ d[1] ^ d[3], d[0] ^ d[2] ^ d[3], d[0], d[1] ^ d[2] ^ d[3], d[1], d[2], d[3]]

    perm = []
    pol = []
    T = k["training"]
    for j in range(7):
        b = max(((sum((enc(n)[i] ^ p) == w[j] for n, w in T), i, p) for i in range(7) for p in (0, 1)))
        perm.append(b[1])
        pol.append(b[2])
        print(b, len(T))
    assert sorted(perm) == list(range(7))
    W = c["word_count"]
    tg = {x["tag"]: x["actual_plane"] for x in k["plane_tags"]}
    pl = {tg[t]: c["bits"][i * W : (i + 1) * W] for i, t in enumerate(c["planes"])}
    nb = []
    for w in range(W):
        v = [0] * 7
        for j in range(7):
            v[perm[j]] = int(pl[j][w]) ^ pol[j]
        nb.append(min(range(16), key=lambda n: sum(a != b for a, b in zip(enc(n), v))))
    by = bytes(nb[i] << 4 | nb[i + 1] for i in range(0, W, 2))
    ok = zlib.crc32(by[:-4]) == int.from_bytes(by[-4:], "big")
    print(by, ok)
    if ok:
        return [by[:-4].decode() + "|" + ",".join(map(str, perm)) + "|" + "".join(map(str, pol))]


@puzzle("Residue Chronicle")
def solve_residue_chronicle(j):
    c = j["observations"][0]["json"]
    k = j["observations"][1]["json"]
    cap = {r["channel"]: r["captured"] for r in c["records"]}
    R = []
    for ch in k["channels"]:
        p = ch["modulus"]
        best = (0,)
        for (x, y), (u, v) in itertools.combinations(ch["test_vectors"], 2):
            if (x - u) % p == 0:
                continue
            g = (y - v) * pow(x - u, -1, p) % p
            b = (y - g * x) % p
            n = sum((g * s + b) % p == t for s, t in ch["test_vectors"])
            best = max(best, (n, g, b))
        if best[0] != len(ch["test_vectors"]) - 2:
            print(best, len(ch["test_vectors"]))
        R.append((ch["channel"], p, (cap[ch["channel"]] - best[2]) * pow(best[1], -1, p) % p))
    print(len(R))
    random.seed(1)
    a1 = None

    def crt(rs):
        M = 1
        x = 0
        for _, p, r in rs:
            x += M * ((r - x) * pow(M, -1, p) % p)
            M *= p
        return x, M

    need = next(n for n in range(1, len(R) + 1) if prod(r[1] for r in R[:n]) > 2**150)
    print(need)
    for _ in range(2000000):
        x, M = crt(random.sample(R, need))
        if x >> 150:
            continue
        bad = [c for c, p, r in R if x % p != r]
        if len(bad) == 5:
            print(x, bad, sha(x.to_bytes(19, "big")) == c_sha if (c_sha := c["sha256"]) else 0)
            a1 = f"{x}|" + ",".join(sorted(bad))
            break
    return [a1]


@puzzle("Polyform Foundry")
def solve_polyform_foundry(j):
    o = j["observations"][0]["json"]
    w, h = o["width"], o["height"]
    H = {tuple(t) for t in o["holes"]}
    cells = [(x, y) for y in range(h) for x in range(w) if (x, y) not in H]
    ix = {c: i for i, c in enumerate(cells)}
    ps = sorted(o["pieces"])
    rows = []
    nm = []
    for pi, n in enumerate(ps):
        S = set()
        for f in range(8):
            q = [tuple(t) for t in o["pieces"][n]]
            if f & 4:
                q = [(-x, y) for x, y in q]
            for _ in range(f & 3):
                q = [(-y, x) for x, y in q]
            an = tuple(o["anchors"][n])
            for z in q:
                T = frozenset((x + an[0] - z[0], y + an[1] - z[1]) for x, y in q)
                if all(t in ix for t in T):
                    S.add(T)
        for T in S:
            rows.append([ix[t] for t in T] + [len(cells) + pi])
            nm.append((n, T))
    s = cover(rows, len(cells) + len(ps))
    print(len(s))
    a2 = "|".join(
        n + ":" + ",".join(f"{x}.{y}" for x, y in sorted(T, key=lambda t: (t[1], t[0])))
        for n, T in sorted(nm[r] for r in s[0])
    )
    if len(s) == 1:
        return [a2]


@puzzle("Unglossed Register")
def solve_unglossed_register(j):
    o = j["observations"][0]["json"]
    l = j["observations"][1]["json"]
    sy = o["symbols"]
    EX = []
    for e in o["examples"]:
        g, s = e["gloss"], e["encoded"]
        S = []
        for a in (2, 3, 4):
            for b in (2, 3, 4):
                if 2 <= len(s) - a - b <= 4:
                    S.append((s[:a], s[a : a + b], s[a + b :]))
        EX.append((g, S))

    def prop(D):
        ch = True
        while ch:
            ch = False
            for g, S in EX:
                T = [
                    t
                    for t in S
                    if all(t[i] in D[g[i]] for i in range(3))
                    and all(t[i] == t[j] for i in range(3) for j in range(i) if g[i] == g[j])
                    and all(
                        g[i] == g[j] or not t[i].startswith(t[j]) and not t[j].startswith(t[i])
                        for i in range(3)
                        for j in range(i)
                    )
                ]
                for i in range(3):
                    n = {t[i] for t in T}
                    if not n:
                        return None
                    if n < D[g[i]]:
                        D[g[i]] = n
                        ch = True
                    elif n != D[g[i]]:
                        D[g[i]] &= n
                        ch = True
            for c in D:
                if len(D[c]) == 1:
                    w = next(iter(D[c]))
                    for d in D:
                        if d != c:
                            n = {x for x in D[d] if not x.startswith(w) and not w.startswith(x)}
                            if len(n) < len(D[d]):
                                D[d] = n
                                ch = True
                            if not n:
                                return None
        return D

    D = {}
    for g, S in EX:
        for i in range(3):
            n = {t[i] for t in S}
            D[g[i]] = D.get(g[i], n) & n
    sols = []

    def go(D):
        D = prop(D)
        if D is None or len(sols) > 5:
            return
        u = [c for c in D if len(D[c]) > 1]
        if not u:
            sols.append({c: next(iter(v)) for c, v in D.items()})
            return
        c = min(u, key=lambda c: len(D[c]))
        for w in D[c]:
            E = {k: set(v) for k, v in D.items()}
            E[c] = {w}
            go(E)

    go(D)
    print(len(sols), len(D))
    a1 = None
    for d in sols:
        inv = {v: k for k, v in d.items()}
        m = ""
        c = ""
        for ch in l["encoded"]:
            c += ch
            if c in inv:
                m += inv[c]
                c = ""
        if not c and len(m) == l["symbol_count"] and zlib.crc32(m.encode()) == l["crc32"]:
            a1 = m + "|" + ",".join(d[c] for c in sy)
            print(a1)
    return [a1]


@puzzle("Trellis Echo")
def solve_trellis_echo(j):
    c = j["observations"][0]["json"]
    k = j["observations"][1]["json"]["training"]
    par = lambda x: bin(x).count("1") & 1
    ms = []
    for ch in range(3):
        sc = []
        for m in range(1, 32):
            n = t = 0
            for e in k:
                h = 0
                for i, b in enumerate(e["input"]):
                    x = h << 1 | int(b)
                    h = x & 15
                    n += par(x & m) == int(e["output"][3 * i + ch])
                    t += 1
            sc += [(n, m, 0), (t - n, m, 1)]
        sc.sort(reverse=True)
        print(sc[:2], t)
        ms.append(sc[0])
    enc = [int(x) for x in c["encoded"]]
    T = len(enc) // 3
    cost = {0: (0, ())}
    back = []
    for i in range(T):
        nc = {}
        bk = {}
        for h, (v, _) in cost.items():
            for b in (0, 1):
                x = h << 1 | b
                w = v + sum((par(x & m) ^ p) != enc[3 * i + j] for j, (_, m, p) in enumerate(ms))
                if x & 15 not in nc or w < nc[x & 15][0]:
                    nc[x & 15] = (w, ())
                    bk[x & 15] = (h, b)
        cost = nc
        back.append(bk)
    h = 0
    bits = []
    print("errs", cost[0][0])
    for bk in back[::-1]:
        h, b = bk[h]
        bits.append(b)
    bits = bits[::-1][:-4]
    by = int("".join(map(str, bits)), 2).to_bytes(len(bits) // 8, "big")
    ok = zlib.crc32(by[:-4]) == int.from_bytes(by[-4:], "big")
    print(by, ok)
    if ok:
        return [
            by[:-4].decode() + "|" + ",".join(str(m[1]) for m in ms) + "|" + "".join(str(m[2]) for m in ms)
        ]


@puzzle("Reordered Alphabet")
def solve_reordered_alphabet(j):
    o = j["observations"][0]["json"]
    r = j["observations"][1]["json"]
    cn = o["canonical_alphabet"]
    mp = {}
    for e in o["examples"]:
        s = base64.b32encode(bytes.fromhex(e["raw"])).decode().rstrip("=")
        for a, b in zip(e["encoded"], s):
            assert mp.setdefault(a, b) == b
    print(len(mp), r.keys() if isinstance(r, dict) else "")
    g = {}
    for x in r:
        if zlib.crc32(x["content"].encode()) == x["crc32"]:
            g.setdefault(x["order"], set()).add(x["content"])
    print({k: len(v) for k, v in g.items()})
    s = "".join(mp[c] for k in sorted(g) for c in next(iter(g[k])))
    d = base64.b32decode(s + "=" * (-len(s) % 8))
    print(len(d), sha(d) == o["archive_sha256"])
    a1 = d[256:304].decode()
    print(a1)
    return [a1]


@puzzle("Serpentine Film")
def solve_serpentine_film(j):
    o = j["observations"][0]["json"]
    sols = []
    for rv in (0, 1):
        for mode in range(3):
            F = []
            for y, px, m in sorted(o["rows"]):
                k = m ^ 17
                p = [v ^ k for v in px]
                if y % 2:
                    p = p[::-1]
                F += p
            try:
                t = "".join(o["alphabet"][F[i]] for i in o["indices"])
            except IndexError:
                continue
            if sha(t) == o["answer_sha256"]:
                sols.append(t)
    print(sols[:1])
    return [sols[0]]


@puzzle("Triangular Function")
def solve_triangular_function(j):
    o = j["observations"][0]["json"]
    w = o["width"]
    pr = o["probes"]
    N = len(pr)
    col = lambda k, b: sum((p[k] >> b & 1) << i for i, p in enumerate(pr))
    X = [col(0, b) for b in range(w)]
    Y = [col(1, b) for b in range(w)]
    one = (1 << N) - 1
    fn = []
    for i in range(w):
        B = []

        def red(v, t):
            for p, bv, bt in B:
                if v >> p & 1:
                    v ^= bv
                    t ^= bt
            return v, t

        for v, t in [(one, 1 << w)] + [(X[j], 1 << j) for j in range(i)]:
            v, t = red(v, t)
            assert v
            B.append((v.bit_length() - 1, v, t))
        ry, ty = red(Y[i] ^ X[i], 0)
        c = []
        if i < 2:
            assert ry == 0
            c = [(ty, None)]
        else:
            for a, b in itertools.combinations(range(i), 2):
                rv, tv = red(X[a] & X[b], 0)
                if rv == ry:
                    c.append((ty ^ tv, (a, b)))
        assert len(c) == 1, (i, len(c))
        fn.append(c[0])
    out = b""
    for y in o["target"]:
        x = 0
        for i, (t, p) in enumerate(fn):
            v = (y >> i & 1) ^ (t >> w & 1) ^ (bin(t & x & ((1 << w) - 1)).count("1") & 1)
            if p:
                v ^= (x >> p[0] & 1) & (x >> p[1] & 1)
            x |= v << i
        out += x.to_bytes(3, "little")
    a1 = out[:-1].decode()
    print(a1, sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Column Cipher")
def solve_column_cipher(j):
    o = j["observations"][0]["json"]
    B = 7

    def cons(pairs):
        f = {}
        g = {}
        for a, b in pairs:
            if f.setdefault(a, b) != b or g.setdefault(b, a) != a:
                return None
        return f

    pq = lambda p, q: [(a[i + p], b[i + q]) for a, b in o["probes"] for i in range(0, len(a), B)]
    opt = [[q for q in range(B) if cons(pq(p, q))] for p in range(B)]
    print(opt)
    for pm in itertools.product(*opt):
        if len(set(pm)) < B:
            continue
        f = cons([z for p, q in enumerate(pm) for z in pq(p, q)])
        if not f:
            continue
        inv = {v: k for k, v in f.items()}
        t = ""
        for i in range(0, len(o["target"]), B):
            t += "".join(inv.get(o["target"][i + q], "?") for q in pm)
        t = t[: o["length"]]
        print(t, sha(t) == o["answer_sha256"])
        if sha(t) == o["answer_sha256"]:
            return [t]
            break


@puzzle("Serial Operators")
def solve_serial_operators(j):
    o = j["observations"][0]["json"]
    p = o["p"]
    g = {}
    for l, x, y in o["probes"]:
        g.setdefault(l, []).append((x, y))
    f = {}
    for l, v in g.items():
        (x, y), (u, w) = v[:2]
        a = (y - w) * pow(x - u, -1, p) % p
        b = (y - a * x) % p
        assert all((a * s + b) % p == t for s, t in v)
        f[l] = (a, b)
    v = o["terminal"]
    for c in o["program"][::-1]:
        a, b = f[c]
        v = (v - b) * pow(a, -1, p) % p
    print(v, sha(str(v)) == o["answer_sha256"])
    return [str(v)]


@puzzle("Sequence Alignment")
def solve_sequence_alignment(j):
    q = j["observations"][0]["json"]
    A, B = q["first"], q["second"]
    S, D, I = q["substitution"], q["deletion"], q["insertion"]
    n, m = len(A), len(B)
    C = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n, -1, -1):
        for j in range(m, -1, -1):
            if i == n and j == m:
                continue
            c = []
            if i < n:
                c.append(D[A[i]] + C[i + 1][j])
            if j < m:
                c.append(I[B[j]] + C[i][j + 1])
            if i < n and j < m:
                c.append(S[A[i]][B[j]] + C[i + 1][j + 1])
            C[i][j] = min(c)
    i = j = 0
    s = ""
    while i < n or j < m:
        if i < n and C[i][j] == D[A[i]] + C[i + 1][j]:
            s += "D"
            i += 1
        elif j < m and C[i][j] == I[B[j]] + C[i][j + 1]:
            s += "I"
            j += 1
        else:
            s += "M"
            i += 1
            j += 1
    return [f"{C[0][0]}|{s}"]


@puzzle("Fractional Press")
def solve_fractional_press(j):
    o = j["observations"][0]["json"]
    w = o["weights"]
    W = sum(w)
    n = int(o["tag_hex"], 16)
    d = 1 << o["denominator_power"]
    m = ""
    for _ in range(o["length"]):
        q = n * W
        k = q // d
        a = 0
        for i, x in enumerate(w):
            if k < a + x:
                break
            a += x
        m += o["alphabet"][i]
        n = q - a * d
        d *= w[i]
    print(m, zlib.crc32(m.encode()) == o["crc32"])
    return [m]


@puzzle("Affine Transport")
def solve_affine_transport(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["card.json"]["json"]
    D = base64.b64decode(ob["capture.bin"]["base64"])
    s, a, b = max(
        (sum((a * x + b) % 256 == y for x, y in c["calibration"]), a, b)
        for a in range(1, 256, 2)
        for b in range(256)
    )
    print(s, len(c["calibration"]))
    p = c["initial_feedback"]
    out = []
    iv = pow(a, -1, 256)
    for y in D:
        out.append(((y - b) * iv % 256) ^ p)
        p = y
    out = bytes(out)
    print(sha(out) == c["archive_sha256"], out[256:304])
    if sha(out) == c["archive_sha256"]:
        return [out[256:304].decode()]


@puzzle("Mixed Radix")
def solve_mixed_radix(j):
    o = j["observations"][0]["json"]
    bs = o["bases"]

    def dig(n):
        r = []
        for b in bs:
            r.append(n % b)
            n //= b
        return r

    n = len(bs)
    opt = [[p for p in range(n) if all(dig(x)[p] == v[q] for x, v in o["probes"])] for q in range(n)]
    print(opt)
    v = 0
    D = [0] * n
    for q, p in enumerate(opt):
        D[p[0]] = o["target"][q]
    for b, d in zip(bs[::-1], D[::-1]):
        v = v * b + d
    print(v, sha(str(v)) == o["answer_sha256"])
    return [str(v)]


@puzzle("Sable Grammar: Fractured Dialects")
def solve_sable_grammar_fractured_dialects(j):
    q = j["observations"][0]["json"]
    E = q["examples"]
    print(
        Counter(w[:2] for e in E for w in e["utterance"].split()).most_common(4),
        Counter(w[-2:] for e in E for w in e["utterance"].split()).most_common(8),
    )

    def parse(u):
        r = {}
        for w in u.split():
            if w[:2] in ("qu", "za") and w[-2:] in ("il", "or"):
                r[w[:2]] = (w[2:-2], w[-2:])
            else:
                r["v"] = (w[:-2], w[-2:])
        assert len(r) == 3, u
        return r

    lx = defaultdict(Counter)
    role = Counter()
    num = defaultdict(Counter)
    tn = defaultdict(Counter)
    vb = defaultdict(Counter)
    # subject = prefix whose number suffix matches
    for S, O in (("qu", "za"), ("za", "qu")):
        for m in ({"il": "one", "or": "many"}, {"il": "many", "or": "one"}):
            role[(S, O, m["il"])] = sum(
                m[parse(e["utterance"])[S][1]] == e["gloss"][1]
                and m[parse(e["utterance"])[O][1]] == e["gloss"][4]
                for e in E
            )
    print(role, len(E))
    (S, O, one), _ = role.most_common(1)[0]
    M = {"il": one, "or": "many" if one == "one" else "one"}
    for e in E:
        p = parse(e["utterance"])
        g = e["gloss"]
        for k, a in ((S, g[0]), (O, g[3])):
            if a != "?":
                lx[p[k]][a] += 1
        if g[2] != "?":
            vb[p["v"][0]][g[2]] += 1
        if g[5] != "?":
            tn[p["v"][1]][g[5]] += 1
    print([(k, dict(v)) for k, v in {**lx, **vb, **tn}.items() if len(v) > 1], len(lx), dict(vb), dict(tn))
    top = lambda c: c.most_common(1)[0][0]
    r = []
    for u in q["queries"]:
        p = parse(u)
        r.append(
            "-".join(
                [
                    top(lx[p[S]]) if p[S] in lx else "??" + str(p[S]),
                    M[p[S][1]],
                    top(vb[p["v"][0]]),
                    top(lx[p[O]]) if p[O] in lx else "??" + str(p[O]),
                    M[p[O][1]],
                    top(tn[p["v"][1]]),
                ]
            )
        )
    a2 = "|".join(r).lower()
    print(a2)
    if "??" not in a2:
        return [a2]


@puzzle("Projection Calc")
def solve_projection_calc(j):
    o = j["observations"][0]["json"]
    W, H = o["width"], o["height"]

    def solve(ban=None):
        m = cp.CpModel()
        x = [m.NewIntVar(0, o["max_cell"], "") for _ in range(W * H)]
        for r in range(H):
            m.Add(sum(x[r * W : r * W + W]) == o["row_totals"][r])
        for c in range(W):
            m.Add(sum(x[c::W]) == o["column_totals"][c])
        f = []
        for e in o["measurements"]:
            b = m.NewBoolVar("")
            f.append(b)
            m.Add(sum(a * v for a, v in zip(e["mask"], x) if a) == e["reading"]).OnlyEnforceIf(b.Not())
        m.Add(sum(f) <= o["faults"])
        if ban:
            ds = []
            for v, b in zip(x, ban):
                d = m.NewBoolVar("")
                m.Add(v != b).OnlyEnforceIf(d)
                ds.append(d)
            m.AddBoolOr(ds)
        s = cp.CpSolver()
        s.parameters.num_workers = 2
        s.parameters.max_time_in_seconds = 250
        st = s.Solve(m)
        print(s.StatusName(st), s.WallTime())
        return [s.Value(v) for v in x] if st in (cp.OPTIMAL, cp.FEASIBLE) else None

    g = solve()
    bad = sorted(
        e["id"] for e in o["measurements"] if sum(a * b for a, b in zip(e["mask"], g)) != e["reading"]
    )
    print(len(o["measurements"]), bad)
    a1 = "".join(map(str, g)) + "|" + ",".join(bad)
    return [a1]


@puzzle("Weighted Syntax")
def solve_weighted_syntax(j):
    q = j["observations"][0]["json"]
    T = q["terminals"]
    R = q["rules"]

    def cky(leaf):
        @lru_cache(None)
        def f(i, j, A):
            b = None
            if j == i + 1:
                return (q["leaf_costs"][A][T[i]], f"{A}({leaf(i)})")
            for P, l, r, c in R:
                if P != A:
                    continue
                for k in range(i + 1, j):
                    a = f(i, k, l)
                    d = f(k, j, r)
                    if a and d:
                        z = (a[0] + d[0] + c, f"{A}({a[1]},{d[1]})")
                        if b is None or z < b:
                            b = z
            return b

        z = f(0, len(T), q["root"])
        return f"{z[0]}|{z[1]}"

    return [cky(lambda i: T[i]), cky(lambda i: i)]


@puzzle("State Echo")
def solve_state_echo(j):
    ob = {x["name"]: x for x in j["observations"]}
    o = ob["compound-traces.json"]["json"]
    r = ob["recording.json"]["json"]
    ST = o["states"]
    IN = o["input_symbols"]
    out = {}
    for t in o["traces"]:
        k = (t["start"], t["inputs"][0])
        assert out.setdefault(k, t["outputs"][0]) == t["outputs"][0]
    print(len(out), len(o["traces"]), Counter(len(t["inputs"]) for t in o["traces"]))
    D = {(s, i): set(ST) for s in ST for i in IN}
    ch = True
    while ch:
        ch = False
        for t in o["traces"]:
            n = len(t["inputs"])
            F = [{t["start"]}]
            for k, i in enumerate(t["inputs"]):
                nx = set()
                for s in F[k]:
                    for z in D[s, i]:
                        if k + 1 == n:
                            if z == t["end"]:
                                nx.add(z)
                        elif k + 1 == 1 or out.get((z, t["inputs"][k + 1])) == t["outputs"][k + 1]:
                            nx.add(z)
                F.append(nx)
            assert F[-1]
            B = {t["end"]}
            for k in range(n - 1, -1, -1):
                i = t["inputs"][k]
                p = {s for s in F[k] if D[s, i] & B}
                if len(F[k]) == 1 or len(p) == 1:
                    s = next(iter(p))
                    d = D[s, i] & B
                    if d != D[s, i]:
                        D[s, i] = d
                        ch = True
                        assert d
                B = p
    print(Counter(len(v) for v in D.values()))
    if any(len(v) > 1 for v in D.values()):
        vote = defaultdict(Counter)
        for t in o["traces"]:
            if len(t["inputs"]) > 1:
                for z in D[t["start"], t["inputs"][0]]:
                    vote[t["start"], t["inputs"][0]][z] += out[z, t["inputs"][1]] == t["outputs"][1]
        for k, v in D.items():
            if len(v) > 1:
                print(k, v, vote[k])
            if len(v) > 1:
                D[k] = {vote[k].most_common(1)[0][0]}
    bad = 0
    for t in o["traces"]:
        s = t["start"]
        for k, (i, v) in enumerate(zip(t["inputs"], t["outputs"])):
            bad += out[s, i] != v
            assert out[s, i] == v or k == 1
            s = next(iter(D[s, i]))
        assert s == t["end"]
    print("wrong 2nd", bad)
    s = r["initial"]
    m = ""
    for v in r["encoded"]:
        i = [c for c in IN if out[s, c] == v]
        assert len(i) == 1
        m += i[0]
        s = next(iter(D[s, i[0]]))
    print(s == r["terminal"], zlib.crc32(m.encode()) == r["crc32"])
    tb = [f"{s},{i},{out[s,i]},{next(iter(D[s,i]))}" for s in ST for i in IN]
    return [m + "|" + sha("\n".join(tb))]


@puzzle("Lane Permutation")
def solve_lane_permutation(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["card.json"]["json"]
    L = [base64.b64decode(ob[f"lanes/{i}.bin"]["base64"]) for i in range(8)]
    W = [[0] * 8 for _ in L[0]]
    for j in range(8):
        n, p, m_ = (
            max(
                (
                    Counter(
                        bytes.fromhex(a)[p] ^ bytes.fromhex(b)[j] for a, b in c["calibration"]
                    ).most_common(1)[0][::-1]
                    + (p,)
                )[::1]
                for p in range(8)
            )
            if 0
            else max(
                (lambda z: (z[1], p, z[0]))(
                    Counter(
                        bytes.fromhex(a)[p] ^ bytes.fromhex(b)[j] for a, b in c["calibration"]
                    ).most_common(1)[0]
                )
                for p in range(8)
            )
        )
        for w, v in zip(W, L[j]):
            w[p] = v ^ m_
    d = bytes(x for w in W for x in w)[: c["size"]]
    print(sha(d) == c["archive_sha256"], d[256:304])
    return [d[256:304].decode()]


@puzzle("Stripe Morgue")
def solve_stripe_morgue(j):
    G = {}
    p = 257
    for x in j["observations"]:
        if x["name"].startswith("shards/"):
            b = base64.b64decode(x["base64"])
            G.setdefault(b[:10], []).append(
                (
                    x["name"][7:-4],
                    b[10],
                    [int.from_bytes(b[11 + 2 * i : 13 + 2 * i], "big") for i in range(20)],
                )
            )

    def interp(xs, ys):
        return modsolve([[pow(x, k, p) for k in range(8)] for x in xs], ys, p)

    bad = []
    ch = {}
    for g, S in G.items():
        for c in itertools.combinations(S, 8):
            f = interp([s[1] for s in c], [s[2][0] for s in c])
            good = [s for s in S if sum(a * pow(s[1], k, p) for k, a in enumerate(f)) % p == s[2][0]]
            if len(good) >= len(S) - 2:
                break
        else:
            raise Exception
        bad += [s[0] for s in S if s not in good]
        co = [interp([s[1] for s in good], [s[2][j] for s in good]) for j in range(20)]
        fr = bytes(co[j][k] for k in range(8) for j in range(20))
        L = fr[1]
        assert zlib.crc32(fr[: 2 + L]) == int.from_bytes(fr[2 + L : 6 + L], "big"), fr
        ch[fr[0]] = fr[2 : 2 + L].decode()
    print(sorted(ch), len(bad))
    a1 = "".join(ch[k] for k in sorted(ch)) + "|" + ",".join(sorted(bad))
    return [a1]


@puzzle("Projective Alphabet")
def solve_projective_alphabet(j):
    o = j["observations"][0]["json"]
    p = o["p"]
    P = o["probes"]
    inf = 257

    def ap(M, x):
        a, b, c, d = M
        if x == inf:
            n, e = a, c
        else:
            n, e = (a * x + b) % p, (c * x + d) % p
        return inf if e == 0 else n * pow(e, -1, p) % p

    def fit(t):
        # a x + b - y(c x + d)=0
        A = [[x, 1, -y * x, -y] for x, y in t]
        for fx in (3, 2):
            try:
                s = modsolve([r[:fx] + r[fx + 1 :] for r in A], [-r[fx] for r in A], p)
                s.insert(fx, 1)
                return s
            except AssertionError:
                pass

    fin = [t for t in P if inf not in t]
    for t in itertools.combinations(fin, 3):
        M = fit(t)
        if M and (M[0] * M[3] - M[1] * M[2]) % p and sum(ap(M, x) == y for x, y in P) >= len(P) - 9:
            break
    inv = {ap(M, x): x for x in range(258)}
    m = bytes(inv[y] for y in o["target"]).decode()
    print(m, sha(m) == o["answer_sha256"])
    return [m]


@puzzle("Phase Mesh")
def solve_phase_mesh(j):
    o = j["observations"][0]["json"]
    p = o["modulus"]
    R = o["readings"]
    ad = {n: [] for n in o["nodes"]}
    for e in R:
        ad[e["b"]].append((e["a"], e["delta"]))
        ad[e["a"]].append((e["b"], -e["delta"]))
    a0, v0 = o["anchor"]
    ph = {a0: v0}
    for b, d in ad[a0]:
        ph[b] = (v0 - d) % p  # from anchor's view: phase[b]=phase[a]+delta -> d=-delta
    for _ in range(12):
        ph = {
            n: (v0 if n == a0 else Counter((ph[m] + d) % p for m, d in ad[n]).most_common(1)[0][0])
            for n in ad
        }
    bad = sorted(e["id"] for e in R if (ph[e["b"]] - ph[e["a"]] - e["delta"]) % p)
    print(len(bad), o["faults"])
    a1 = ",".join(str(ph[n]) for n in o["nodes"]) + "|" + ",".join(bad)
    return [a1]


@puzzle("Textile Codec")
def solve_textile_codec(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["archive-card.json"]["json"]
    k = ob["codec-calibration.json"]["json"]
    T0 = [None] * len(k["possible_characters"])
    for w in k["witnesses"]:
        T0[w["index"]] = Counter(w["observations"]).most_common(1)[0][0]
    assert sorted(T0) == k["possible_characters"]
    V = {}
    for n, x in ob.items():
        if not n.startswith("weaves"):
            continue
        b = base64.b64decode(x["base64"])
        crc = int.from_bytes(b[:4], "big")
        size = int.from_bytes(b[4:6], "big")
        pv = b[6]
        r = b[7:]
        if len(r) % 2 or 0 in r[::2] or sum(r[::2]) != size or max(r[1::2]) >= len(T0):
            continue
        T = T0[:]
        L = []
        for q, i in zip(r[::2], r[1::2]):
            for _ in range(q):
                ch = T.pop(i)
                T.insert(0, ch)
                L.append(ch)
        od = sorted(range(size), key=lambda i: (L[i], i))
        for s in range(size):
            t = []
            j = s
            for _ in range(size):
                j = od[j]
                t.append(L[j])
            t = bytes(t)
            if zlib.crc32(t) == crc:
                V.setdefault(t[:2], set()).add((t, pv, crc))
                break
    print({k: len(v) for k, v in sorted(V.items())})
    sol = []

    def go(i, ch):
        if i == c["parts"]:
            if ch[-1][2] == c["terminal_crc32"]:
                sol.append(ch)
            return
        for z in V.get(b"%02d" % i, ()):
            if not ch or z[1] == ch[-1][2] & 255:
                go(i + 1, ch + [z])

    go(0, [])
    print(len(sol))
    for s in sol:
        m = b"".join(t[0][3:] for t in s)
        full = b"".join(t[0] for t in s)
        print(m[:60], sha(m) == c["archive_sha256"], sha(full) == c["archive_sha256"])
        if c["archive_sha256"] in (sha(m), sha(full)):
            return [m.decode()]
            break


@puzzle("Resonance Kernel")
def solve_resonance_kernel(j):
    o = j["observations"][0]["json"]
    r = j["observations"][1]["json"]
    A = np.array([t[0] + [1] for t in o["trials"]], float)
    y = np.array([t[1] for t in o["trials"]], float)
    y0 = y - A[:, 0]
    B = A[:, 1:]
    rng = np.random.default_rng(1)
    n = len(y)
    print(n)
    while 1:
        i = rng.choice(n, 11, replace=False)
        s = np.round(np.linalg.lstsq(B[i], y0[i], rcond=None)[0])
        if (B @ s == y0).sum() >= n - o["faults"]:
            break
    k = [1] + [int(v) for v in s[:8]]
    b = int(s[8])
    print(k, b)
    S = r["samples"]
    a1 = None
    for z in range(len(S)):
        h = r["history_oldest_first"][:]
        m = []
        for v in S[z:] + S[:z]:
            c = v - b - sum(k[j] * h[-j] for j in range(1, 9))
            if not 0 < c < 128:
                break
            h.append(c)
            m.append(c)
        else:
            if zlib.crc32(bytes(m)) == r["message_crc32"]:
                a1 = bytes(m).decode() + "|" + ",".join(map(str, k + [b]))
                print(a1)
    return [a1]


@puzzle("Anonymous Scans")
def solve_anonymous_scans(j):
    q = j["observations"][0]["json"]
    G = q["global"]
    out = []
    for sc in sorted(q["scans"], key=lambda s: s["id"]):
        best = []
        for pm in itertools.permutations(range(3)):
            for sg in itertools.product((1, -1), repeat=3):
                C = Counter()
                for p in sc["points"]:
                    w = [sg[i] * p[pm[i]] for i in range(3)]
                    for g in G:
                        C[tuple(g[i] - w[i] for i in range(3))] += 1
                t, c = C.most_common(1)[0]
                best.append((c, pm, sg, t))
        best.sort(reverse=True)
        print(sc["id"], best[0], best[1][0])
        _, pm, sg, t = best[0]
        out.append(sc["id"] + ":" + ",".join(map(str, pm + sg + t)))
    return [";".join(out)]


@puzzle("Calibration Film")
def solve_calibration_film(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["card.json"]["json"]
    b = base64.b64decode(ob["film.ppm"]["base64"])
    w, h = c["width"], c["height"]
    px = np.frombuffer(b[-w * h * 3 :], np.uint8).reshape(h, w, 3)[:, :, 0].astype(int)
    pr = [(sorted(q["samples"])[1], q["nibble"]) for q in c["calibration"]]
    nb = []
    for r in range(h):
        row = np.roll(px[r], c["row_left_shifts"][r])
        nb += [min(pr, key=lambda t: abs(t[0] - v))[1] for v in row]
    d = bytes(nb[i] << 4 | nb[i + 1] for i in range(0, len(nb) - 1, 2))[: c["size"]]
    print(sha(d) == c["archive_sha256"])
    a1 = d[256:304].decode()
    return [a1]


@puzzle("Quiet Carrier: Overlapping Frames")
def solve_quiet_carrier_overlapping_frames(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["receiver.json"]["json"]
    x = np.frombuffer(base64.b64decode(ob["capture.i16"]["base64"]), "<i2").astype(float)
    pl = np.frombuffer(base64.b64decode(ob["pilot.i16"]["base64"]), "<i2")
    print({k: v for k, v in c.items() if k != "chip_candidates"}, len(x))
    e = np.nonzero(np.diff(np.sign(pl)))[0] + 1
    ln = np.diff(np.concatenate([[0], e, [len(pl)]]))
    print(ln[:60])
    base = int(ln.min())
    ext = [int(i) + 1 for i in np.nonzero(ln > base)[0]]
    P = ext[0]
    print(base, ext[:5])
    nb = 16 + c["payload_bytes"] * 14
    nc = nb * 31
    L = np.array([base + ((i + 1) % P == 0) for i in range(nc)])
    E = np.concatenate([[0], np.cumsum(L)])
    sy = np.array([1 if s == "1" else -1 for s in c["sync"]])
    print(E[-1])
    cs = np.concatenate([[0], np.cumsum(x)])
    R = []
    for st in range(c["start_interval"][0], c["start_interval"][1] + 1):
        if st + E[-1] > len(x):
            break
        chip = (cs[st + E[1:]] - cs[st + E[:-1]]).reshape(nb, 31)
        for ci, code in enumerate(c["chip_candidates"]):
            v = chip @ np.array(code)
            R.append((abs(v[:16] @ sy) / 16, np.abs(v).mean(), st, ci, v * np.sign(v[:16] @ sy)))
    R.sort(key=lambda z: -z[0])
    a2 = None
    for s, m, st, ci, v in R[:12]:
        bits = (v[16:] > 0).astype(int)
        n = c["payload_bytes"] * 2
        o = []
        for i in range(n):
            q = [int(bits[k * n + i]) for k in range(7)]
            z = (
                (q[0] ^ q[2] ^ q[4] ^ q[6])
                | (q[1] ^ q[2] ^ q[5] ^ q[6]) << 1
                | (q[3] ^ q[4] ^ q[5] ^ q[6]) << 2
            )
            if z:
                q[z - 1] ^= 1
            o.append(q[2] << 3 | q[4] << 2 | q[5] << 1 | q[6])
        by = bytes(o[i] << 4 | o[i + 1] for i in range(0, n, 2))
        ok = zlib.crc32(by[:-4]) == int.from_bytes(by[-4:], "big")
        print(round(s), round(m), st, ci, by, ok)
        if ok and not a2:
            a2 = by[:-4].decode()
    if a2:
        return [a2]


@puzzle("Rational Refraction")
def solve_rational_refraction(j):
    o = j["observations"][0]["json"]
    p = o["prime"]
    R = o["rows"]
    dn, dd = o["numerator_degree"], o["denominator_degree"]
    random.seed(2)
    print(len(R))
    ev = lambda c, x: sum(a * pow(x, i, p) for i, a in enumerate(c)) % p
    while 1:
        s = random.sample(R, dn + dd + 1)
        try:
            v = modsolve(
                [
                    [pow(x, i, p) for i in range(dn + 1)] + [-y * pow(x, i, p) for i in range(dd)]
                    for x, y in s
                ],
                [y * pow(x, dd, p) for x, y in s],
                p,
            )
        except AssertionError:
            continue
        N, D = v[: dn + 1], v[dn + 1 :] + [1]
        bad = [x for x, y in R if (ev(N, x) - y * ev(D, x)) % p]
        if len(bad) <= o["faults"]:
            break
    a1 = ",".join(map(str, N)) + "|" + ",".join(map(str, D)) + "|" + ",".join(map(str, sorted(bad)))
    print(a1)
    return [a1]


@puzzle("Circular Multiplication")
def solve_circular_multiplication(j):
    o = j["observations"][0]["json"]
    p = 257
    n = 17
    C = Counter()
    for x, y in o["probes"]:
        try:
            C[tuple(modsolve([[x[(i - j) % n] for j in range(n)] for i in range(n)], y, p))] += 1
        except AssertionError:
            pass
    print(C.most_common(2))
    k = C.most_common(1)[0][0]
    m = (
        b"".join(
            bytes(modsolve([[k[(i - j) % n] for j in range(n)] for i in range(n)], t, p)) for t in o["target"]
        )
        .rstrip(b"\0")
        .decode()
    )
    print(m, sha(m) == o["answer_sha256"])
    return [m]


@puzzle("Differential Stream")
def solve_differential_stream(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["card.json"]["json"]
    V = {}
    for n, x in ob.items():
        if not n.startswith("blocks"):
            continue
        b = base64.b64decode(x["base64"])
        s = int.from_bytes(b[:2], "big")
        pc = int.from_bytes(b[2:6], "big")
        L = int.from_bytes(b[6:8], "big")
        cr = int.from_bytes(b[8:12], "big")
        d = b[12:]
        if len(d) != L:
            continue
        k = (pc ^ s * 41) & 255
        p = 0
        o = bytearray()
        for v in d:
            p ^= v ^ k
            o.append(p)
        if zlib.crc32(o) == cr:
            V.setdefault((s, pc), set()).add((cr, bytes(o)))
    print({k: len(v) for k, v in V.items()})
    sol = []

    def go(s, pc, a):
        if pc == c["terminal_crc"] and sha(a) == c["archive_sha256"]:
            sol.append(a)
        for cr, d in V.get((s, pc), ()):
            go(s + 1, cr, a + d)

    for s0 in (0, 1):
        go(s0, 0, b"")
    a1 = sol[0][256:304].decode()
    print(a1)
    return [a1]


@puzzle("Glass Orchard: False Plates")
def solve_glass_orchard_false_plates(j):
    def bmp(b):
        off = int.from_bytes(b[10:14], "little")
        w = int.from_bytes(b[18:22], "little")
        h = int.from_bytes(b[22:26], "little", signed=True)
        st = (w * 3 + 3) // 4 * 4
        a = (
            np.frombuffer(b[off : off + st * abs(h)], np.uint8)
            .reshape(abs(h), st)[:, : w * 3]
            .reshape(abs(h), w, 3)
        )
        return a[::-1] if h > 0 else a

    ob = {x["name"]: x for x in j["observations"]}
    c = ob["plate-card.json"]["json"]
    F = {}
    for i in range(4):
        E, R = [
            bmp(base64.b64decode(ob[f"plate-{i}-{t}.bmp"]["base64"])).astype(int)
            for t in ("exposed", "reference")
        ]
        h, w, _ = R.shape
        P = [[(int(x), int(y)) for y, x in np.argwhere((R == np.array(f)).all(2))] for f in c["fiducial_bgr"]]
        print(i, [len(q) for q in P])
        B = set(P[2])
        for a in P[0]:
            for b in P[1]:
                u = (b[0] - a[0], b[1] - a[1])
                if u == (0, 0) or u[0] * u[1]:
                    continue
                for v in ((-u[1], u[0]), (u[1], -u[0])):
                    if (a[0] + v[0], a[1] + v[1]) not in B:
                        continue
                    q = lambda x, y: (a[0] + x * u[0] + y * v[0], a[1] + x * u[1] + y * v[1])
                    X, Y = q(15, 15)
                    if not (0 <= X < w and 0 <= Y < h):
                        continue
                    for o in range(3):
                        bt = []
                        for y in range(1, 16):
                            for x in range(1, 16):
                                X, Y = q(x, y)
                                k = (x + 2 * y + o) % 3
                                bt.append((E[Y, X, k] ^ R[Y, X, k]) & 1)
                        by = int("".join(map(str, bt[:208])), 2).to_bytes(26, "big")
                        if zlib.crc32(by[:22]) == int.from_bytes(by[22:], "big"):
                            print(i, a, u, o, by)
                            F.setdefault(by[0], set()).add(by[2:22])
    for t in itertools.product(*[F[k] for k in range(3)]):
        m = b"".join(t)
        if zlib.crc32(m) == c["combined_crc32"]:
            return [m.decode()]
            break


@puzzle("Ivory Mosaic: Missing Runs")
def solve_ivory_mosaic_missing_runs(j):
    o = j["observations"][0]["json"]
    n = o["size"]
    m = cp.CpModel()
    x = [[m.NewBoolVar("") for _ in range(n)] for _ in range(n)]

    def line(v, c):
        T = [(0, 0, 0)]
        st = 0
        nx = 1
        fin = []
        rs = c["runs"]
        for i, r in enumerate(rs):
            e = nx
            nx += 1
            T.append((st, 1, e))
            if r is None:
                T.append((e, 1, e))
            else:
                for _ in range(r - 1):
                    T.append((e, 1, nx))
                    e = nx
                    nx += 1
            g = nx
            nx += 1
            T += [(e, 0, g), (g, 0, g)]
            st = g
            last = [e, g]
        m.AddAutomaton(v, 0, last if rs else [0], T)
        m.Add(sum(v) == c["total"])

    for i in range(n):
        line(x[i], o["rows"][i])
        line([x[r][i] for r in range(n)], o["columns"][i])
    h = n // 2
    for k, (a, b) in enumerate(((0, 0), (0, h), (h, 0), (h, h))):
        m.Add(sum(x[a + i][b + j] for i in range(h) for j in range(h)) == o["quadrants"][k])
    m.Add(sum(x[i][i] for i in range(n)) == o["diagonals"][0])
    m.Add(sum(x[i][n - 1 - i] for i in range(n)) == o["diagonals"][1])
    s = cp.CpSolver()
    s.parameters.num_workers = 2
    print(s.StatusName(s.Solve(m)))
    f = [v for r in x for v in r]
    g = [s.Value(v) for v in f]
    m.AddBoolOr([v.Not() if b else v for v, b in zip(f, g)])
    print("second", s.StatusName(s.Solve(m)))
    return ["".join(map(str, g))]


@puzzle("Integer Lifts")
def solve_integer_lifts(j):
    q = j["observations"][0]["json"]
    t = [int(v) for v in q["terminal"]]
    for i, j, c in q["operations"][::-1]:
        t[i] -= c * t[j] ** 2
    a2 = ",".join(map(str, t))
    print(a2, sha(a2) == q["answer_sha256"])
    return [a2]


@puzzle("Overlapping Export")
def solve_overlapping_export(j):
    o = j["observations"][0]["json"]
    c = {}
    for s, k, f in o["records"]:
        for i, v in enumerate(f):
            q = (s + (i + k) % 16) % 101
            assert c.setdefault(q, v) == v
    a1 = ",".join(str(c[i]) for i in o["indices"])
    print(sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Reversible Loom")
def solve_reversible_loom(j):
    q = j["observations"][0]["json"]
    w = q["width"]
    M = (1 << w) - 1
    bi = lambda v: [v >> i & 1 for i in range(w)]
    un = lambda b: sum(x << i for i, x in enumerate(b))

    def F(b, R):
        return [R >> (4 * b[i - 1] + 2 * b[i] + b[(i + 1) % w]) & 1 for i in range(w)]

    def run(A, B, R, n):
        for _ in range(n):
            A, B = B, [x ^ y for x, y in zip(A, F(B, R))]
        return A, B

    fd = []
    rot = lambda b, r: b[r:] + b[:r]
    for R in range(256):
        rs = set(range(w))
        for e in q["calibration"]:
            A, B = run(*map(bi, e["initial"]), R, e["steps"])
            X, Y = map(bi, e["exported"])
            rs = {r for r in rs if rot(A, r) == X and rot(B, r) == Y}
            if not rs:
                break
        for r in rs:
            fd.append((R, r))
    print(fd)
    R, r = fd[0]
    A, B = [rot(bi(v), (w - r) % w) for v in q["exported_terminal"]]
    for _ in range(q["main_steps"]):
        A, B = [x ^ y for x, y in zip(B, F(A, R))], A
    return [f"{R},{k},{un(A)},{un(B)}" for k in (r, w - r)]


@puzzle("Frozen Recurrence")
def solve_frozen_recurrence(j):
    o = j["observations"][0]["json"]
    p = o["modulus"]
    n = o["order"]
    T = o["traces"]
    random.seed(1)
    print(len(T))

    def ext(c, s, k):
        s = s[:]
        for _ in range(k):
            s.append(sum(a * s[-1 - i] for i, a in enumerate(c)) % p)
        return s[n:]

    while 1:
        S = random.sample(T, n)
        try:
            c = modsolve([t[:n][::-1] for t in S], [t[n] for t in S], p)
        except AssertionError:
            continue
        if all(sum(a != b for a, b in zip(ext(c, t[:n], len(t) - n), t[n:])) == 1 for t in T):
            break
    a1 = ",".join(map(str, c)) + "|" + ",".join(map(str, ext(c, o["terminal_seed"], o["forecast_count"])))
    return [a1]


@puzzle("State Bus")
def solve_state_bus(j):
    q = j["observations"][0]["json"]
    D = {(s, y): (x, t) for s, x, y, t in q["probes"]}
    s = 0
    a2 = ""
    for y in q["target"]:
        x, s = D[s, y]
        a2 += str(x)
    print(sha(a2) == q["answer_sha256"])
    return [a2]


@puzzle("Binary Lattice")
def solve_binary_lattice(j):
    random.seed(1)
    o = j["observations"][0]["json"]
    w = o["width"]
    T = o["traces"]
    print(len(T))
    rows = []
    for b in range(w):
        while 1:
            try:
                s, f = gf2([(x | 1 << w, y >> b & 1) for x, y in random.sample(T, w + 1)], w + 1)
            except AssertionError:
                continue
            if f:
                continue
            m = sum(v << i for i, v in s.items())
            e = sum((bin(m & (x | 1 << w)).count("1") & 1) != (y >> b & 1) for x, y in T)
            if e <= o["max_faults_per_output_bit"]:
                rows.append(m)
                break
    inv = []
    for y in o["capture"]:
        s, f = gf2([(m & ((1 << w) - 1), (y >> b & 1) ^ (m >> w)) for b, m in enumerate(rows)], w)
        assert not f
        inv.append("%05x" % sum(v << i for i, v in s.items()))
    return [",".join(inv)]


@puzzle("Composite Register")
def solve_composite_register(j):
    q = j["observations"][0]["json"]
    p = q["p"]
    P = q["probes"]
    n = 6
    print(len(P))
    M = []
    for j in range(n):
        while 1:
            S = random.sample(P, n + 1)
            try:
                c = modsolve([a + [1] for a, b in S], [b[j] for a, b in S], p)
            except AssertionError:
                continue
            if sum((sum(u * v for u, v in zip(c, a + [1])) - b[j]) % p != 0 for a, b in P) <= 5:
                M.append(c)
                break
    m = (
        b"".join(
            bytes(modsolve([c[:n] for c in M], [v - c[n] for v, c in zip(t, M)], p)) for t in q["target"]
        )
        .rstrip(b"\0")
        .decode()
    )
    print(m, sha(m) == q["answer_sha256"])
    return [m]


@puzzle("Feedback Alphabet")
def solve_feedback_alphabet(j):
    o = j["observations"][0]["json"]
    p = 251
    P = o["probes"]
    z0 = Counter((c[0] - m[0]) % p for m, c in P).most_common(1)[0][0]
    best = []
    for a in range(p):
        D = (
            np.array([(np.array(c[1:]) - np.array(m[1:]) - a * np.array(c[:-1])) % p for m, c in P])
            if len({len(m) for m, c in P}) == 1
            else 1 / 0
        )
        for per in range(5, 11):
            k = []
            e = 0
            for j in range(per):
                v = D[:, [i - 1 for i in range(1, D.shape[1] + 1) if i % per == j]].ravel()
                cc = np.bincount(v, minlength=p)
                k.append(int(cc.argmax()))
                e += len(v) - cc.max()
            best.append((int(e), per, a, k))
    best.sort()
    print(best[:3])
    for e, per, a, k in best[:3]:
        t = o["target"]
        m = [(t[0] - z0) % p] + [(t[i] - k[i % per] - a * t[i - 1]) % p for i in range(1, len(t))]
        if sha(bytes(m)) == o["answer_sha256"]:
            a1 = bytes(m).decode()
            print(a1)
    return [a1]


@puzzle("Ghost Instrument: Coupled Sensors")
def solve_ghost_instrument_coupled_sensors(j):
    ob = {x["name"]: x["json"] for x in j["observations"]}
    c = ob["calibration.json"]
    A = ob["instrument-a.json"]
    Bq = ob["instrument-b.json"]
    pm = [
        max(range(8), key=lambda i: sum(q["canonical"][i] == q["sensor_b"][j] for q in c["feature_pairs"]))
        for j in range(8)
    ]
    print(
        pm,
        [
            sum(all(q["canonical"][pm[j]] == q["sensor_b"][j] for j in range(8)) for q in c["feature_pairs"]),
            len(c["feature_pairs"]),
        ],
    )
    Q = c["quantum"]
    gb = []
    for g in c["gain_options"]:
        for b in range(c["bias_bounds"][0], c["bias_bounds"][1] + 1):
            e = sum((g * r["level"] + b) // Q * Q != r["reading"] for r in c["gain_calibration"])
            if e <= c["gain_faults"]:
                gb.append((e, g, b))
    print(gb)
    X = np.array([[1] + r["features"] for r in A["rows"]], float)
    y = np.array([r["reading"] for r in A["rows"]], float)
    n = len(y)
    print(n, A["bad_count"], len(Bq["rows"]), Bq["bad_count"])
    rng = np.random.default_rng(0)
    found = {}
    for _ in range(60):
        I = np.argsort(rng.random((20000, n)), 1)[:, :9]
        M = X[I]
        s = np.linalg.solve(M + 0, y[I][:, :, None])[:, :, 0]
        r = np.round(s)
        ok = (abs(s - r) < 1e-3).all(1) & (abs(r) <= 27).all(1)
        for v in np.unique(r[ok], axis=0):
            found[tuple(int(t) for t in v)] = int((X @ v != y).sum())
    print(sorted(found.items(), key=lambda t: t[1])[:4])
    can = []
    XB = []
    for r in Bq["rows"]:
        f = [0] * 8
        for j in range(8):
            f[pm[j]] = r["features"][j]
        XB.append([1] + f)
    XB = np.array(XB)
    yB = np.array([r["reading"] for r in Bq["rows"]])
    for v, e in found.items():
        if e != A["bad_count"]:
            continue
        for _, g, b in gb:
            w = (g * (XB @ np.array(v)) + b) // Q * Q != yB
            print(v, g, b, int(w.sum()))
            if w.sum() == Bq["bad_count"]:
                can.append((v, g, b, w))
    opts = []
    for v, g, b, w in can:
        bad = [A["rows"][i]["id"] for i in np.nonzero(X @ np.array(v, float) != y)[0]] + [
            Bq["rows"][i]["id"] for i in np.nonzero(w)[0]
        ]
        opts.append(
            ",".join(map(str, v)) + "|" + ",".join(map(str, pm)) + f"|{g},{b}|" + ",".join(sorted(bad))
        )
    return opts


@puzzle("Transposed Bitplanes")
def solve_transposed_bitplanes(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["card.json"]["json"]
    S = c["samples"]
    mp = []
    for j in range(8):
        mp.append(
            max((sum((a >> i & 1) ^ p == (b >> j & 1) for a, b in S), i, p) for i in range(8) for p in (0, 1))
        )
    print(mp, len(S))
    n = c["size"]
    pl = []
    for j in range(8):
        b = base64.b64decode(ob[f"planes/{j}.rle"]["base64"])
        s = []
        for i in range(0, len(b), 5):
            s += [b[i]] * int.from_bytes(b[i + 1 : i + 5], "little")
        pl.append(s)
    for od in (range(8), range(7, -1, -1)):
        d = [0] * n
        for t, j in enumerate(od):
            for k in range(n):
                d[k] |= (pl[t][k] ^ mp[j][2]) << mp[j][1]
        if sha(bytes(d)) == c["archive_sha256"]:
            a1 = bytes(d)[256:304].decode()
            print(a1)
    return [a1]


@puzzle("Exponent Ledger")
def solve_exponent_ledger(j):
    q = j["observations"][0]["json"]
    p = q["p"]
    dl = {}
    v = 1
    for i in range(p - 1):
        dl[v] = i
        v = v * 3 % p
    ex = [dl[y] for b, y in q["calibration"]]
    m = "".join(chr(pow(y, pow(ex[i % 8], -1, p - 1), p)) for i, y in enumerate(q["target"]))
    print(m, sha(m) == q["answer_sha256"])
    return [m]


@puzzle("Archive of Echoes: Broken Directory")
def solve_archive_of_echoes_broken_directory(j):
    sys.setrecursionlimit(5000)
    ob = j["observations"]
    c = next(x["json"] for x in ob if "json" in x)
    V = set()
    for x in ob:
        if "base64" not in x:
            continue
        b = base64.b64decode(x["base64"])
        for rv in "AB":
            if rv == "A":
                pt, od, L, cr = struct.unpack("<BBHI", b[:8])
            else:
                cr, od, pt, L = struct.unpack(">IBBH", b[:8])
            d = b[8:]
            if L != len(d) or L % 2:
                continue
            k = (pt ^ (od * 29)) & 255
            d = bytes(v ^ k for v in d)
            n, v = (d[::2], d[1::2]) if rv == "A" else (d[1::2], d[::2])
            if 0 in n:
                continue
            e = [z for q, z in zip(n, v) for _ in range(q)]
            p = 0
            o = bytearray()
            for z in e:
                p ^= z
                o.append(p)
            if zlib.crc32(o) == cr:
                V.add((od, pt, cr, bytes(o)))
    print(len(V), len(ob))
    ix = defaultdict(list)
    for v in V:
        ix[v[0], v[1]].append(v)
    N = c["blocks"]

    @lru_cache(None)
    def cnt(i, cr):
        if i == N:
            return int(cr == c["terminal_crc32"])
        return sum(cnt(i + 1, v[2]) for v in ix[i % 8, cr & 255])

    print("paths", cnt(0, 0))
    a1 = None

    def go(i, cr, h, a):
        nonlocal a1
        if a1:
            return
        if i == N:
            if h.hexdigest() == c["archive_sha256"]:
                a1 = b"".join(a).decode()
            return
        for v in ix[i % 8, cr & 255]:
            if cnt(i + 1, v[2]):
                g = h.copy()
                g.update(v[3])
                go(i + 1, v[2], g, a + [v[3]])

    go(0, 0, hashlib.sha256(), [])
    print(a1[:80] if a1 else None)
    return [a1]


@puzzle("Phantom Choir: Detuned Pilot")
def solve_phantom_choir_detuned_pilot(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["receiver-card.json"]["json"]

    def wav(n):
        b = base64.b64decode(ob[n]["base64"])
        i = b.find(b"data")
        d = np.frombuffer(b[i + 8 :], "<i2").reshape(-1, 2).astype(float)
        return d[:, 0] - d[:, 1]

    p = wav("pilot.wav")
    q = np.nonzero(abs(p) > 0)[0]
    g = np.split(q, np.nonzero(np.diff(q) > 20)[0] + 1)
    print([(int(a[0]), int(a[-1] - a[0] + 1)) for a in g])
    ln = [int(a[-1] - a[0] + 1) for a in g if len(a) > 300]
    x = wav("receiver.wav")
    al = c["alphabet"]
    print(len(x), ln)
    f = [round(ln[i] / c["nominal_pilot_samples"][i], 3) for i in range(2)]
    print(f)
    fac = np.mean(f)
    du = [c["nominal_pilot_samples"][i] * fac for i in range(2)]
    lo = np.array(c["low_nominal_hz"]) / fac
    hi = np.array(c["high_nominal_hz"]) / fac
    t = np.arange(len(x) + 1) / 8000
    C = np.array(
        [
            np.concatenate([[0], np.cumsum(x * np.exp(-2j * np.pi * w * t[:-1]))])
            for w in np.concatenate([lo, hi])
        ]
    )
    res = []
    for f0 in (0, 1):
        E = np.concatenate([[0], np.cumsum([du[(f0 + i) % 2] for i in range(61)])])
        for st in range(c["start_interval"][0], c["start_interval"][1] + 1, 4):
            e = np.round(st + E).astype(int)
            if e[-1] > len(x) + 3:
                continue
            e = np.minimum(e, len(x))
            P = abs(C[:, e[1:]] - C[:, e[:-1]])
            r = P[:4].argmax(0)
            k = P[4:].argmax(0)
            s = "".join(al[a * 8 + b] for a, b in zip(r, k))
            v = 0
            for z in s[54:]:
                v = v * 32 + al.index(z)
            res.append(
                (
                    float(P[:4].max(0).sum() + P[4:].max(0).sum()),
                    st,
                    f0,
                    s,
                    s[:6] == c["sync"],
                    v == zlib.crc32(s[6:54].encode()),
                )
            )
    res.sort(reverse=True)
    print(res[:3])
    g = [r for r in res if r[4] and r[5]]
    if g:
        return [g[0][3][6:54]]


@puzzle("Congruence Matrix")
def solve_congruence_matrix(j):
    random.seed(1)
    o = j["observations"][0]["json"]
    X = [0] * 5
    M = 1
    for t in o["tables"]:
        p = t["p"]
        S = set()
        for r in itertools.combinations(t["rows"], 5):
            try:
                v = modsolve([a[:5] for a in r], [a[5] for a in r], p)
            except AssertionError:
                continue
            if sum((sum(a * b for a, b in zip(v, q)) - q[5]) % p != 0 for q in t["rows"]) == 3:
                S.add(tuple(v))
                break
        v = S.pop()
        X = [x + M * ((r - x) * pow(M, -1, p) % p) for x, r in zip(X, v)]
        M *= p
    a1 = ",".join(map(str, X))
    print(a1, sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Field of Mirrors")
def solve_field_of_mirrors(j):
    def isp(n):
        return n > 1 and all(n % d for d in range(2, int(n**0.5) + 1))

    b = j["observations"][0]["json"]
    m = j["observations"][1]["json"]
    lo, hi = b["prime_interval"]
    T = b["register_tests"]
    c = [(sum((x * y + z - r) % q != 0 for x, y, z, r in T), q) for q in range(lo, hi + 1) if isp(q)]
    c.sort()
    print(c[:2])
    p = c[0][1]
    cal = b["tag_calibration"]
    best = (0,)
    for (x, y), (u, v) in itertools.combinations(cal, 2):
        g = (y - v) * pow(x - u, -1, p) % p
        h = (y - g * x) % p
        best = max(best, (sum((g * s + h - t) % p == 0 for s, t in cal), g, h))
    print(best, len(cal))
    _, g, h = best
    opts = []
    d = m["degree"]
    ev = lambda c, x: sum(a * pow(x, i, p) for i, a in enumerate(c)) % p

    def tsq(a):
        return next(r for r in range(p) if r * r % p == a % p)

    for mode in (0, 1):
        R = [((r["tag"] - h) * pow(g, -1, p) % p, r["tag"], r["pair"]) for r in m["rows"]]
        E = [(r[mode], sum(r[2]) % p, r[2][0] * r[2][1] % p, r[0]) for r in R]
        while 1:
            s = random.sample(E, d + 1)
            S = modsolve([[pow(e[0], i, p) for i in range(d + 1)] for e in s], [e[1] for e in s], p)
            bad = [e for e in E if ev(S, e[0]) != e[1]]
            if len(bad) <= m["corrupted_pairs"]:
                break
        G = [e for e in E if e not in bad]
        Q = modsolve([[pow(e[0], i, p) for i in range(2 * d + 1)] for e in G], [e[2] for e in G], p)
        D = [0] * (2 * d + 1)
        for i, a in enumerate(S):
            for j, z in enumerate(S):
                D[i + j] += a * z
        D = [(a - 4 * z) % p for a, z in zip(D, Q)]
        W = [0] * (d + 1)
        W[d] = tsq(D[2 * d])
        iv = pow(2 * W[d], -1, p)
        for k in range(d - 1, -1, -1):
            W[k] = (D[d + k] - sum(W[i] * W[d + k - i] for i in range(k + 1, d))) * iv % p
        i2 = pow(2, -1, p)
        P1 = [(a + z) * i2 % p for a, z in zip(S, W)]
        P2 = [(a - z) * i2 % p for a, z in zip(S, W)]
        print(
            len(E),
            len(bad),
            all(
                sorted((ev(P1, r[mode]), ev(P2, r[mode]))) == sorted(r[2])
                for r, e in zip(R, E)
                if e not in bad
            ),
        )
        P1, P2 = sorted((P1, P2))
        opts.append(
            f"{p},{g},{h}|" + "|".join(",".join(map(str, v)) for v in (P1, P2, sorted(e[3] for e in bad)))
        )
    return opts


@puzzle("Split Codeword")
def solve_split_codeword(j):
    random.seed(1)
    o = j["observations"][0]["json"]
    p = o["p"]
    T = o["observations"]
    while 1:
        s = random.sample(T, 9)
        c = modsolve(
            [[pow(x, i, p) for i in range(9)] for x, y in s], [y - pow(x, 9, p) for x, y in s], p
        ) + [1]
        ev = lambda x: sum(a * pow(x, i, p) for i, a in enumerate(c)) % p
        if sum(ev(x) != y for x, y in T) <= 5:
            break
    a1 = ",".join(str(x) for x in range(p) if ev(x) == 0)
    print(a1, sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Mosaic of Salt: Damaged Tesserae")
def solve_mosaic_of_salt_damaged_tesserae(j):
    ob = j["observations"]
    c = next(x["json"] for x in ob if "json" in x)
    n = c["size"]
    ids = []
    im = []
    for x in ob:
        if "base64" in x:
            b = base64.b64decode(x["base64"])
            ids.append(x["name"][6:-4])
            im.append(np.frombuffer(b[-24 * 24 * 3 :], np.uint8).reshape(24, 24, 3).astype(int))
    N = len(ids)
    E = np.zeros((N, 4, 4, 22, 3), int)
    for i in range(N):
        for k in range(4):
            r = np.rot90(im[i], -k)
            E[i, k] = [r[0, 1:-1], r[1:-1, -1], r[-1, 1:-1], r[1:-1, 0]]  # T R B L
    dk = (E <= 6).all((3, 4))
    print(N, dk[:, 0].sum(1).tolist())
    F = E.reshape(N * 4, 4, -1)
    D = dk.reshape(N * 4, 4)
    H = abs(F[:, None, 1] - F[None, :, 3]).sum(2) <= c["threshold"]
    Vt = abs(F[:, None, 2] - F[None, :, 0]).sum(2) <= c["threshold"]
    print(H.sum(), Vt.sum())
    sol = []
    anc = ids.index(c["anchor"])
    cur = []
    us = set()

    def go(q):
        if q == n * n:
            sol.append(cur[:])
            return
        r, cc = divmod(q, n)
        need = np.array([r == 0, cc == n - 1, r == n - 1, cc == 0])
        ok = (D == need).all(1)
        if cc:
            ok = ok & H[cur[-1]]
        if r:
            ok = ok & Vt[cur[q - n]]
        for t in np.nonzero(ok)[0]:
            i = int(t) // 4
            if i in us or (q == 0 and i != anc):
                continue
            us.add(i)
            cur.append(int(t))
            go(q + 1)
            cur.pop()
            us.discard(i)
            if len(sol) > 1:
                return

    go(0)
    print(len(sol))
    return [",".join(f"{ids[t//4]}:{t%4}" for t in sol[0])]


@puzzle("Feedback Cell")
def solve_feedback_cell(j):
    random.seed(1)
    o = j["observations"][0]["json"]
    p = o["p"]
    T = o["probes"]
    best = (0,)
    for q in itertools.combinations(T, 2):
        try:
            a, b = modsolve([[r[0], r[1]] for r in q], [r[2] for r in q], p)
        except AssertionError:
            continue
        best = max(best, (sum((a * r[0] + b * r[1] - r[2]) % p == 0 for r in T), a, b))
    print(best, len(T))
    _, a, b = best
    s = o["terminal"]
    for u in o["inputs"][::-1]:
        s = (s - b * u) * pow(a, -1, p) % p
    print(s, sha(str(s)) == o["answer_sha256"])
    return [str(s)]


@puzzle("Numbered Shares")
def solve_numbered_shares(j):
    q = j["observations"][0]["json"]
    p = q["p"]
    D = {((x * x + 17 * x + 9) % p, (x**3 + 3 * x) % p): x for x in range(1, 101)}
    S = [(D[u, v], y) for u, v, y in q["shares"]]
    print(len(S))
    while 1:
        z = random.sample(S, 12)
        c = modsolve([[pow(x, i, p) for i in range(12)] for x, _ in z], [y for _, y in z], p)
        if sum(sum(k * pow(x, i, p) for i, k in enumerate(c)) % p != y for x, y in S) <= 9:
            break
    a2 = ",".join(map(str, c))
    print(sha(a2) == q["answer_sha256"])
    return [a2]


@puzzle("Black Pendulum: Phantom Clock")
def solve_black_pendulum_phantom_clock(j):
    o = j["observations"][0]["json"]
    I = o["impulses"]
    n = len(I)
    R = o["readings"]
    N = len(R)
    print(n, N)
    dl, dh = o["divisors"]
    fv = np.arange(o["final_velocity_bounds"][0], o["final_velocity_bounds"][1] + 1)
    dd = np.arange(dl, dh + 1)
    V, D = [a.ravel() for a in np.meshgrid(fv, dd)]
    FV = V.copy()
    v = V.copy()
    x = np.full(len(v), o["final_position"])
    X = np.zeros((n + 1, len(v)), np.int64)
    np.seterr(all="ignore")
    for t in range(n - 1, -1, -1):
        X[t] = x
        px = x - v
        v = v - I[t] + px // D
        x = px
        bigm = abs(x) > 10**12
        x = np.where(bigm, 10**12, x)
        v = np.where(bigm, 0, v)
    (a, b), (c, d) = o["initial_x_bounds"], o["initial_v_bounds"]
    ok = (x >= a) & (x <= b) & (v >= c) & (v <= d)
    print(ok.sum())
    opts = []
    for q in np.nonzero(ok)[0]:
        for base in (0, 1):
            for k in range(-5, 6):
                ix = [r["tick"] + k - base for r in R]
                for g in o["gain_options"]:
                    z = [r["sensor"] - g * int(X[i, q]) if 0 <= i < n else None for i, r in zip(ix, R)]
                    w = [u for u in z if u is not None]
                    if not w:
                        continue
                    bi = max(set(w), key=w.count)
                    if w.count(bi) >= N - 6 and -3 <= k <= 3:
                        bad = sorted(r["tick"] for r, u in zip(R, z) if u != bi)
                        opts.append(f"{x[q]},{v[q]},{D[q]},{FV[q]},{k},{g},{bi}|" + ",".join(map(str, bad)))
                        print(base, opts[-1])
    return opts


@puzzle("Postfix Scriptorium")
def solve_postfix_scriptorium(j):
    q = j["observations"][0]["json"]
    M = 255
    O = {
        "ADD": lambda a, b: a + b & M,
        "SUB": lambda a, b: a - b & M,
        "MUL": lambda a, b: a * b & M,
        "XOR": lambda a, b: a ^ b,
        "ROL": lambda a, b: (a << (b & 7) | a >> (8 - (b & 7))) & M,
        "MIX": lambda a, b: 3 * a + 5 * b & M,
    }

    def run(e, m):
        s = []
        for t in e:
            if isinstance(t, int):
                s.append(t)
            else:
                b = s.pop()
                a = s.pop()
                s.append(O[m[t]](a, b))
        return s[0]

    for pm in itertools.permutations(O):
        m = dict(zip(q["operators"], pm))
        if sum(run(e["expression"], m) != e["result"] for e in q["calibration"]) <= 5:
            t = bytes(run(e, m) for e in q["program"])
            print(m, t, zlib.crc32(t) == q["crc32"])
            a2 = t.decode() + "|" + ",".join(f"{k}:{m[k]}" for k in sorted(m))
    return [a2]


@puzzle("Prism Matrix")
def solve_prism_matrix(j):
    random.seed(1)
    c = j["observations"][0]["json"]
    q = j["observations"][1]["json"]
    p = c["modulus"]
    pm = Counter(
        tuple(e["canonical"].index(v) if v in e["canonical"] else -1 for v in e["exported"])
        for e in c["channel_labels"]
    ).most_common(2)
    print(pm)
    pm = pm[0][0]

    def can(e):
        r = [0] * 6
        for j, v in enumerate(e):
            r[pm[j]] = v
        return r

    S = [(s["id"], s["stimulus"], can(s["exported"])) for s in c["samples"]]
    print(len(S))
    while 1:
        z = random.sample(S, 7)
        try:
            M = [modsolve([a + [1] for _, a, _ in z], [b[j] for *_, b in z], p) for j in range(6)]
        except AssertionError:
            continue
        bad = [i for i, a, b in S if [sum(u * v for u, v in zip(m, a + [1])) % p for m in M] != b]
        if len(bad) <= c["sample_faults"]:
            break
    f = q["initial_feedback"]
    t = ""
    for e in q["blocks"]:
        y = can(e)
        x = modsolve([m[:6] for m in M], [v - m[6] for v, m in zip(y, M)], p)
        t += "".join(q["alphabet"][(u - w) % p] for u, w in zip(x, f))
        f = y
    print(t, zlib.crc32(t.encode()) == q["crc32"], bad)
    return [t + "|" + ",".join(sorted(bad))]


@puzzle("Erased Stripes")
def solve_erased_stripes(j):
    ob = j["observations"]
    k = next(x["json"] for x in ob if "json" in x)
    B = k["block_bytes"]
    st = {}
    for x in ob:
        if "base64" in x:
            b = base64.b64decode(x["base64"])
            assert zlib.crc32(b[:-4]) == int.from_bytes(b[-4:], "big")
            st.setdefault(int.from_bytes(b[:2], "big"), {})[b[2]] = b[3:-4]
    d = b""
    for s in sorted(st):
        L = st[s]
        ms = [i for i in range(7) if i not in L]
        for i in ms:
            v = bytes(B)
            for w in L.values():
                v = bytes(a ^ b for a, b in zip(v, w))
            L[i] = v
        d += b"".join(L[i] for i in range(6))
    d = d[: k["size"]]
    print(sha(d) == k["archive_sha256"])
    return [d[256:304].decode()]


@puzzle("Scarred Inscription")
def solve_scarred_inscription(j):
    o = j["observations"][0]["json"]
    al = o["alphabet"]
    L = o["original_length"]

    def ed(a, b):
        d = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            pr = d
            d = [i]
            for j, y in enumerate(b, 1):
                d.append(min(pr[j] + 1, d[-1] + 1, pr[j - 1] + (x != y)))
        return d[-1]

    out = {}
    for r in o["records"]:
        sol = set()
        for c in sorted(r["copies"], key=len, reverse=True):
            if len(c) > L:
                B = {c[:i] + c[i + 1 :] for i in range(len(c))}
            else:
                B = {c[:i] + a + c[i:] for i in range(len(c) + 1) for a in al}
            for b in B:
                for i in range(L):
                    p = zlib.crc32(b[:i].encode())
                    s = b[i + 1 :].encode()
                    for a in al:
                        if zlib.crc32(s, zlib.crc32(a.encode(), p)) == r["crc32"]:
                            z = b[:i] + a + b[i + 1 :]
                            if all(ed(z, k) <= 2 for k in r["copies"]):
                                sol.add(z)
            if sol:
                break
        assert len(sol) == 1, (r["index"], sol)
        out[r["index"]] = sol.pop()
    a1 = "".join(out[k] for k in sorted(out))
    print(a1)
    return [a1]


@puzzle("Interaction Ghost")
def solve_interaction_ghost(j):
    q = j["observations"][0]["json"]
    F = np.array([r["features"] for r in q["rows"]], float)
    y = np.array([r["output"] for r in q["rows"]], float)
    n = len(y)
    print(n)
    rng = np.random.default_rng(1)
    sols = set()
    for i, j in itertools.combinations(range(6), 2):
        X = np.column_stack([np.ones(n), F, F[:, i] * F[:, j]])
        I = np.argsort(rng.random((3000, n)), 1)[:, :8]
        dt = np.linalg.det(X[I])
        I = I[abs(dt) > 1e-6]
        s = np.linalg.solve(X[I], y[I][:, :, None])[:, :, 0]
        r = np.round(s)
        ok = (abs(r) <= q["bound"]).all(1) & (abs(s - r) < 1e-3).all(1)
        for v in np.unique(r[ok], axis=0):
            bad = X @ v != y
            if bad.sum() <= q["corrupt_rows"] and v[-1]:
                sols.add(
                    f"{i},{j}|"
                    + ",".join(str(int(t)) for t in v)
                    + "|"
                    + ",".join(sorted(q["rows"][k]["id"] for k in np.nonzero(bad)[0]))
                )
    print(sols)
    return list(sols)


@puzzle("Residue Mirror")
def solve_residue_mirror(j):
    o = j["observations"][0]["json"]
    opt = []
    for p, s, q, a, b, t, c in o["rows"]:
        opt.append(
            (
                p,
                [
                    v
                    for v in range(p)
                    if (v * v - s * v + q) % p == 0
                    and (a * v * v + b * v - t) % p == 0
                    and (v**3 + 3 * v + 5 - c) % p == 0
                ],
            )
        )
    print([len(v) for _, v in opt])
    for z in itertools.product(*[v for _, v in opt]):
        x = 0
        M = 1
        for (p, _), r in zip(opt, z):
            x += M * ((r - x) * pow(M, -1, p) % p)
            M *= p
        if sha(str(x)) == o["answer_sha256"]:
            a1 = str(x)
            print(a1)
            break
    return [a1]


@puzzle("Spectrum Card")
def solve_spectrum_card(j):
    ob = {x["name"]: x for x in j["observations"]}
    c = ob["terminal-card.json"]["json"]
    al = c["alphabet"]

    def wav(n):
        b = base64.b64decode(ob[n]["base64"])
        i = b.find(b"data")
        return np.frombuffer(b[i + 8 :], "<i2").astype(float)

    tr = wav("training.wav")
    x = wav("recording.wav")
    D = len(tr) / 32
    fac = D / c["nominal_training_samples"]
    print(D, fac, len(x))
    N = np.array(c["nominal_frequency_candidates"])
    W = N / fac
    E = np.exp(-2j * np.pi * np.outer(W, np.arange(1000)) / 8000)
    bk = {}
    for i, s in enumerate(c["training_symbols"]):
        g = tr[int(i * D) : int((i + 1) * D)]
        P = abs(E[:, : len(g)] @ (g * np.hanning(len(g))))
        k = np.sort(np.argsort(-P)[:2])
        bk[s] = (int(N[k[0]]), int(N[k[1]]))
        so = np.sort(P)[::-1]
        if so[1] < 2 * so[2]:
            print("weak", s, so[:4])
    print(len(set(bk.values())))
    ci = {f: i for i, f in enumerate(N.tolist())}
    PA = np.array([[ci[f] for f in bk[s]] for s in al])
    C = np.array(
        [np.concatenate([[0], np.cumsum(x * np.exp(-2j * np.pi * w * np.arange(len(x)) / 8000))]) for w in W]
    )
    res = []
    for d in c["actual_duration_delta_candidates"]:
        for du in ((D, D + d), (D + d, D), (D - d, D), (D, D - d)):
            L = np.concatenate([[0], np.cumsum([du[i % 2] for i in range(77)])])
            for st in range(0, 601, 5):
                e = np.round(st + L).astype(int)
                if e[-1] > len(x) + 5:
                    continue
                e = np.minimum(e, len(x))
                P = abs(C[:, e[1:]] - C[:, e[:-1]])
                S = P[PA[:, 0]] + P[PA[:, 1]]
                k = S.argmax(0)
                s = "".join(al[i] for i in k)
                v = 0
                for z in s[70:]:
                    v = v * 32 + al.index(z)
                res.append(
                    (float(S.max(0).sum()), st, du, s, s[:6] == c["sync"], v == zlib.crc32(s[6:70].encode()))
                )
    res.sort(reverse=True)
    print(res[:2])
    g = [r for r in res if r[4] and r[5]]
    if g:
        return [g[0][3][6:70] + "|" + ",".join("%d/%d" % bk[s] for s in al)]


@puzzle("Rotated Bit Bus")
def solve_rotated_bit_bus(j):
    o = j["observations"][0]["json"]
    P = o["probes"]
    n = len(P)
    c = [lambda k, b: 0]
    mp = []
    for j in range(32):
        mp.append(
            max(
                (sum((x >> i & 1) ^ p == (y >> j & 1) for x, y in P), i, p) for i in range(32) for p in (0, 1)
            )
        )
    print(min(m[0] for m in mp), n, len({m[1] for m in mp}))
    b = b""
    for y in o["target"]:
        b += sum(((y >> j & 1) ^ p) << i for j, (_, i, p) in enumerate(mp)).to_bytes(4, "little")
    a1 = b.rstrip(b"\0").decode()
    print(a1, sha(a1) == o["answer_sha256"])
    return [a1]


@puzzle("Cipher Cages")
def solve_cipher_cages(j):
    q = j["observations"][0]["json"]
    N = q["size"]
    m = cp.CpModel()
    x = [m.NewIntVar(1, N, "") for _ in range(N * N)]
    for i in range(N):
        m.AddAllDifferent(x[i * N : i * N + N])
        m.AddAllDifferent(x[i::N])
    for g in q["cages"]:
        m.Add(sum(x[k] for k in g["cells"]) == g["sum"])
    for k, v in q["givens"]:
        m.Add(x[k] == v)
    s = cp.CpSolver()
    print(s.StatusName(s.Solve(m)))
    return ["".join(str(s.Value(v)) for v in x)]


@puzzle("Network Projection")
def solve_network_projection(j):
    o = j["observations"][0]["json"]
    n = len(o["nodes"])
    pm = Counter(
        tuple(a.index(v) if v in a else -1 for v in b) for a, b in o["label_calibration"]
    ).most_common(2)
    print(pm[0][1], pm[1][1], len(o["label_calibration"]))
    pm = pm[0][0]
    X = np.array([t["probe"] for t in o["probe_tests"]], float)
    Y = np.array([t["measured"] for t in o["probe_tests"]], float)
    m = len(X)
    print(m)
    rng = np.random.default_rng(1)
    A = np.zeros((n, n), int)
    for j in range(n):
        while 1:
            I = np.argsort(rng.random((2000, m)), 1)[:, :n]
            s = np.linalg.solve(X[I], Y[I, j][:, :, None])[:, :, 0]
            r = np.round(s)
            g = r[((r == 0) | (r == 1)).all(1) & (abs(s - r) < 1e-3).all(1)]
            g = [v for v in g if (X @ v != Y[:, j]).sum() <= o["max_corrupt_per_channel"]]
            if g:
                A[pm[j]] = g[0]
                break
    print("sym", (A == A.T).all(), A.trace())
    N = o["nodes"]
    a1 = (
        ",".join(f"{N[i]}>{N[j]}" for i in range(n) for j in range(i + 1, n) if A[i, j])
        + "|"
        + ",".join(map(str, pm))
    )
    return [a1]


@puzzle("Relative Datum")
def solve_relative_datum(j):
    ob = {x["name"]: x["json"] for x in j["observations"]}
    c = ob["relative-control.json"]
    b = ob["beacon-ranges.json"]
    TT = {"F0": (np.eye(3, dtype=int), np.zeros(3, int))}
    pr = {}
    for t in c["ties"]:
        pr.setdefault((t["a"], t["b"]), []).append(t)
    print({k: len(v) for k, v in pr.items()})
    ap = lambda f, v: TT[f][0] @ np.array(v) + TT[f][1]
    while len(TT) < len(c["frames"]):
        for (a, z), ts in pr.items():
            if (a in TT) == (z in TT):
                continue
            k, u, ku, kk = (a, z, "a_local", "b_local") if a in TT else (z, a, "b_local", "a_local")
            bs = (0,)
            for q in itertools.permutations(range(3)):
                for sg in itertools.product((1, -1), repeat=3):
                    for sc in c["scales"]:
                        M = np.zeros((3, 3), int)
                        for i in range(3):
                            M[i, q[i]] = sg[i] * sc
                        t, w = Counter(
                            tuple((ap(k, e[ku]) - M @ np.array(e[kk])).tolist()) for e in ts
                        ).most_common(1)[0]
                        if w > bs[0]:
                            bs = (w, M, np.array(t))
            print(k, u, bs[0])
            TT[u] = bs[1:]
    badc = sorted(t["id"] for t in c["ties"] if (ap(t["a"], t["a_local"]) != ap(t["b"], t["b_local"])).any())
    print(len(badc), len(pr) * 3)
    S = b["stations"]
    P = np.array([ap(s["frame"], s["local"]) for s in S], float)
    R = np.array([s["squared_range"] for s in S], float)
    f = Counter()
    I = np.array(list(itertools.combinations(range(len(S)), 4)))
    A_ = 2 * (P[I[:, 1:]] - P[I[:, :1]])
    sq = (P**2).sum(1) - R
    B = sq[I[:, 1:]] - sq[I[:, :1]]
    ok = abs(np.linalg.det(A_)) > 1
    s = np.linalg.solve(A_[ok], B[ok][:, :, None])[:, :, 0]
    r = np.round(s)
    r = r[(abs(s - r) < 1e-3).all(1)]
    u, ct = np.unique(r, axis=0, return_counts=True)
    res = []
    for v in u[np.argsort(-ct)[:50]]:
        res.append((int((((P - v) ** 2).sum(1) == R).sum()), v.tolist()))
    res.sort(reverse=True)
    print(res[:4])
    opts = []
    for k, v in res:
        if k >= 17 and all(b["bounds"][0] <= t <= b["bounds"][1] for t in v):
            bad = sorted(S[i]["id"] for i in np.nonzero(((P - np.array(v)) ** 2).sum(1) != R)[0])
            opts.append(",".join(str(int(t)) for t in v) + "|" + ",".join(badc) + "|" + ",".join(bad))
    return opts


@puzzle("Parity Cathedral: Twin Choirs")
def solve_parity_cathedral_twin_choirs(j):
    o = j["observations"][0]["json"]
    E = [(r["x"], r["unordered_pair"]) for r in o["rows"] if r["unordered_pair"]]
    P, b = polypair(E, o["degree_each"], o["bad_pairs"], o["modulus"])
    print(len(E), len(b))
    a1 = "|".join(",".join(map(str, v)) for v in P + [sorted(E[i][0] for i in b)])
    return [a1]


@puzzle("Adjacent Powers")
def solve_adjacent_powers(j):
    q = j["observations"][0]["json"]
    inv = {c: b for a, b, c in q["probes"]}
    a2 = ",".join(str(inv[t]) for t in q["target"])
    print(sha(a2) == q["answer_sha256"])
    return [a2]


@puzzle("Latent Channel")
def solve_latent_channel(j):
    o = j["observations"][0]["json"]
    T, E, O = o["transition_cost"], o["emission_cost"], o["observations"]
    n = len(T)
    N = len(O)
    B = [[0] * n for _ in range(N + 1)]
    B[N] = [10**9] * n
    B[N][o["terminal"]] = 0
    # B[i][s]: cost of positions i..N-1 given state at i-1 is s ; final state must be terminal
    for i in range(N - 1, -1, -1):
        for s in range(n):
            B[i][s] = min(T[s][t] + E[t][O[i]] + B[i + 1][t] for t in range(n))
    s = o["start"]
    path = ""
    for i in range(N):
        t = next(t for t in range(n) if T[s][t] + E[t][O[i]] + B[i + 1][t] == B[i][s])
        path += o["states"][t]
        s = t
    return [f"{B[0][o['start']]}|{path}"]


# ===== Driver =====
def main():
    verbose = "-v" in sys.argv
    paths = [a for a in sys.argv[1:] if a != "-v"]
    if len(paths) != 1:
        raise SystemExit(__doc__)
    ch = riff_chunks(open(paths[0], "rb").read())
    print("[+] chunks:", {k: len(v) for k, v in ch.items()})
    key = recover_dispatch(ch["data"])
    print("[+] dispatch:", key.decode())
    recs = archive_records(ch["nARC"])
    print(f"[+] archive: {len(recs)} records")
    z = open_record(recs[0], 1, key)
    for n in range(1, len(recs)):
        puzzles, cands, t = parse_puzzles(z), [], time.time()
        for j in puzzles:
            log = io.StringIO()
            with contextlib.redirect_stdout(sys.stdout if verbose else log):
                cands.append(SOLVERS[j["record"]](j))
            assert cands[-1], f"no answer for {j['record']}"
        # a few specs are ambiguous, so solvers may return several candidates;
        # the zlib stream of the next record tells which one is right
        for combo in itertools.product(*cands):
            z = open_record(recs[n], n + 1, "\n".join(combo).encode())
            if z is not None:
                break
        else:
            raise SystemExit(f"record {n}: no candidate opens record {n + 1}")
        print(f"[{n:2d}/60] {time.time()-t:6.1f}s  " + " + ".join(j["record"] for j in puzzles), flush=True)
    print("[+] FLAG:", z.decode())


if __name__ == "__main__":
    main()
