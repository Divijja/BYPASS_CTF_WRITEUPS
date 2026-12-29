#!/usr/bin/env python3
"""Mercy's Last Resonance - full chain from the WAV file to the flag.

Usage:  python3 solve.py Mercys_Last_Resonance.wav
Needs:  numpy, scipy, fpylll (see requirements.txt).
"""
import hashlib, hmac, itertools, json, struct, sys, zlib
from fractions import Fraction
from functools import lru_cache

import numpy as np
from scipy.io import wavfile
from fpylll import IntegerMatrix, LLL, BKZ

import warnings
warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)

FS = 24000
N = 8192


def ser(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def open_envelope(material, env):
    key = hashlib.sha256(ser(material)).digest()
    ct = bytes.fromhex(env["ciphertext_hex"])
    stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest()
                      for i in range(len(ct) // 32 + 1))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    assert hashlib.sha256(pt).hexdigest() == env["plaintext_sha256"], "wrong envelope material"
    return pt


def solve_mod(matrix, rhs, p):
    """Gauss-Jordan over F_p; free variables are set to zero."""
    M = [row + [b] for row, b in zip(matrix, rhs)]
    cols, pivots, k = len(M[0]) - 1, [], 0
    for c in range(cols):
        i = next((i for i in range(k, len(M)) if M[i][c] % p), None)
        if i is None:
            continue
        M[k], M[i] = M[i], M[k]
        inv = pow(M[k][c], -1, p)
        M[k] = [a * inv % p for a in M[k]]
        for j in range(len(M)):
            if j != k and M[j][c]:
                f = M[j][c]
                M[j] = [(a - f * b) % p for a, b in zip(M[j], M[k])]
        pivots.append(c)
        k += 1
    sol = [0] * cols
    for i, c in enumerate(pivots):
        sol[c] = M[i][cols]
    return sol


# ---------------------------------------------------------------- stage 1
def berlekamp_welch(ys, k=24, max_errors=4, p=257):
    for e in range(max_errors, -1, -1):
        A = [[pow(x, j, p) for j in range(k + e)] + [-y * pow(x, j, p) % p for j in range(e)]
             for x, y in enumerate(ys, 1)]
        b = [y * pow(x, e, p) % p for x, y in enumerate(ys, 1)]
        s = solve_mod(A, b, p)
        rem, E, q = s[:k + e], s[k + e:] + [1], [0] * k
        for d in range(k - 1, -1, -1):
            q[d] = rem[d + e]
            for j in range(e + 1):
                rem[d + j] = (rem[d + j] - q[d] * E[j]) % p
        bad = sum(sum(c * pow(x, j, p) for j, c in enumerate(q)) % p != y for x, y in enumerate(ys, 1))
        if not any(rem) and bad <= max_errors:
            return q
    raise ValueError("page cannot be repaired")


def decode_pages(iq, reg):
    n = np.arange(reg["symbol_frames"])
    templates = []
    for s in range(257):
        a, b = divmod(s, 17)
        dphi = 2 * np.pi * (700 + 320 * a + 250 * b * n / 96) / FS
        templates.append(np.exp(1j * np.r_[0, np.cumsum(dphi[:-1])]))
    T = np.array(templates)

    z = iq[:reg["capture_offset_frames"], 0] + 1j * iq[:reg["capture_offset_frames"], 1]
    pages = {}
    for block in z.reshape(reg["page_count"], reg["symbols_per_page"], reg["symbol_frames"]):
        # a whole page may be conjugated by the quadrature wiring: keep the better fit
        corr = max((np.abs(block @ t.conj().T) for t in (T, T.conj())), key=lambda c: c.max(1).sum())
        sym = [int(v) for v in corr.argmax(1)]
        assert sym[0] == reg["pilot"]
        pages[sym[1] + 257 * sym[2]] = berlekamp_welch(sym[3:])
    stream = bytes(v for i in range(reg["page_count"]) for v in pages[i])
    return json.loads(zlib.decompress(stream[:reg["compressed_bytes"]]))


# ---------------------------------------------------------------- stage 2a
def separate_sources(passes, acq):
    sync = np.array(acq["sync_iq"])
    found = {}
    for raw in passes:
        best = None
        for axis, s1, s2 in itertools.product((0, 1), (1, -1), (1, -1)):
            w = np.stack([s1 * raw[:, axis], s2 * raw[:, 1 - axis]], 1)
            for lag in range(32):
                score = (w[lag:lag + 11] == sync).all(1).sum()
                if best is None or score > best[0]:
                    best = (score, lag, w)
        score, lag, w = best
        a0, a1 = w[lag + 11], w[lag + 12]
        b, r = round((a0[0] - 1000) / 73), round((-a0[1] - 700) / 41)
        assert score >= 9 and tuple(a0) == (1000 + 73 * b, -700 - 41 * r)
        assert tuple(a1) == (-1200 - 13 * r, 400 + 31 * b)
        erased = (np.abs(raw[lag:lag + 8325]) == 32767).all(1)
        found[b, r] = (w[lag:lag + 8325], erased)
    assert len(found) == 240

    sources = []
    for b in range(24):
        W = np.stack([found[b, r][0] for r in range(10)])
        erased = np.stack([found[b, r][1][133:] for r in range(10)])
        Z = W[..., 0] + 1j * W[..., 1]

        M = np.zeros((3, 10, 8), complex)
        for r, s in itertools.product(range(10), range(8)):
            start = 13 + 15 * s
            reps = [Z[r, start + 5 * k:start + 5 * k + 5] for k in range(3)]
            good = next(x for x, y in itertools.combinations(reps, 2) if np.array_equal(x, y))
            M[:, r, s] = good[:3] / 2500

        Y, S, cache = Z[:, 133:], np.zeros((N, 8), complex), {}
        for n in range(N):
            live = ~erased[:, n]
            v = Y[live, n].copy()
            for t in (1, 2):
                if n >= t:
                    v -= M[t][live] @ S[n - t]
            key = live.tobytes()
            if key not in cache:
                assert np.linalg.matrix_rank(M[0][live]) == 8
                cache[key] = np.linalg.pinv(M[0][live])
            est = cache[key] @ v
            S[n] = np.round(est.real) + 1j * np.round(est.imag)  # sources are exact integers
            assert np.abs(M[0][live] @ S[n] - v).max() < 1e-6
        sources.append(S)
        print(f"  bank {b:2d} separated exactly")
    return sources


# ---------------------------------------------------------------- stage 2b
def fit(S, clock, rho, degree):
    ok = (np.abs(S[1:]) > 0) & (np.abs(S[:-1]) > 0)
    f = np.angle(S[1:][ok] * np.conj(S[:-1][ok])) * FS / (2 * np.pi)
    w = np.minimum(np.abs(S[1:][ok]), np.abs(S[:-1][ok]))
    x = np.arange(N - 1)[ok] / N
    u = x + clock * x * (1 - x) / 16
    V = np.vander(u, degree + 1, increasing=True) / (1 + rho * u / 4)[:, None]
    c = np.linalg.lstsq(V * w[:, None], f * w, rcond=None)[0]
    return c, np.sqrt(np.mean(((V @ c - f) * w) ** 2))


def fit_banks(sources):
    laws = []
    for b, S in enumerate(sources):
        mode, degree, rhos = (("Q", 2, [0]) if b < 8 else ("C", 3, [0]) if b < 16 else ("R", 3, [1, 2, 3]))
        _, clock, rho = min((sum(fit(S[:, s], c, r, degree)[1] for s in range(8)), c, r)
                            for c, r in itertools.product(range(-3, 4), rhos))
        coeffs = np.array([fit(S[:, s], clock, rho, degree)[0] for s in range(8)])
        lattice = np.array([1, 16, 256, 4096][:degree + 1])
        q = coeffs / lattice
        assert np.abs(q - np.round(q)).max() < 0.1, "coefficients are off the lattice"
        laws.append((mode, rho, [[int(v) for v in row] for row in np.round(q) * lattice]))
    return laws


def expand(roots, g, lead):
    c = [g]
    for r in roots:
        n = [0] * (len(c) + 1)
        for i, v in enumerate(c):
            n[i] -= r * v
            n[i + 1] += lead * v
        c = n
    return c


def area_ticks(roots, g):
    c = expand(roots, g, 1)
    F = lambda x: sum(Fraction(v * x ** (i + 1), i + 1) for i, v in enumerate(c))
    a = 12 * sum(abs(F(hi) - F(lo)) for lo, hi in zip(roots, roots[1:]))
    assert a.denominator == 1
    return int(a)


def build_edges(laws):
    edges = []
    for b, (mode, rho, coeffs) in enumerate(laws):
        if mode == "Q":
            table = [((a, z), g, g - 3) for a in range(1, 5) for z in range(12, 16) for g in range(3, 10)]
        else:
            table = [((a, m, z), g, m - 5) for a in range(1, 5) for m in range(5, 12)
                     for z in range(12, 16) for g in range(1, 4)]
        lookup = {tuple(expand(rs, g, 16)): (rs, g, tag) for rs, g, tag in table}
        bank = []
        for x, y in itertools.combinations(coeffs, 2):
            diff = [p - q for p, q in zip(x, y)]
            hit = lookup.get(tuple(diff)) or lookup.get(tuple(-v for v in diff))
            if hit:
                rs, g, tag = hit
                lo, hi = sorted([x, y])
                bank.append([b, mode, rho, lo, hi, rs[0] - 1, rs[-1] - 12, tag, g, area_ticks(rs, g)])
        assert len(bank) == 4
        edges.append(bank)
    return edges


def find_route(edges, route):
    """Meet in the middle over the 4**24 possible edge selections."""
    m1, m2 = (c["modulus"] for c in route["checks"])
    v1, v2 = (c["value"] for c in route["checks"])

    def weight(e):
        return e[9], (e[0] + 1) * (e[9] + 19 * e[7] + 7 * e[8] + 11 * e[5] + 13 * e[6])

    def step(states, b, backwards):
        new = {}
        for (node, x, y), paths in states.items():
            for e in edges[b]:
                src, dst = (e[6], e[5]) if backwards else (e[5], e[6])
                if src != node:
                    continue
                a, c = weight(e)
                new.setdefault((dst, (x + a) % m1, (y + c) % m2), []).extend(
                    [[e] + p if backwards else p + [e] for p in paths])
        return new

    head = {(route["start"], 0, 0): [[]]}
    tail = {(route["finish"], 0, 0): [[]]}
    for b in range(12):
        head = step(head, b, False)
    for b in range(23, 11, -1):
        tail = step(tail, b, True)
    found = [p + q for (n, x, y), ps in head.items()
             for q in tail.get((n, (v1 - x) % m1, (v2 - y) % m2), []) for p in ps]
    assert len(found) == 1, f"{len(found)} routes"
    return found[0]


# ---------------------------------------------------------------- stage 3
def solve_audit(laws, audit):
    vecs = [sorted(law[2]) for law in laws]
    ops = {"sum": lambda x, y: x + y, "difference": lambda x, y: x - y,
           "product": lambda x, y: x * y, "sum_twice": lambda x, y: x + 2 * y}

    def project(c, x, m):
        d = len(c) - 1
        return sum(v * x ** k * 16 ** (d - k) for k, v in enumerate(c)) % m

    by_right = {}
    for r in audit["rows"]:
        assert 1 <= r["right_bank"] - r["left_bank"] <= 2  # banded, so exact DP works
        by_right.setdefault(r["right_bank"], []).append(r)

    def cost(b, window):  # window: choices for banks b-2, b-1, b
        total = 0
        for r in by_right.get(b, []):
            i, k, m = window[r["left_bank"] - b + 2], window[2], r["modulus"]
            value = ops[r["operation"]](project(vecs[r["left_bank"]][i], r["left_point"], m),
                                        project(vecs[b][k], r["right_point"], m)) % m
            total += r["weight"] * (value != r["observed"])
        return total

    @lru_cache(None)
    def best(b, p2, p1):
        if b == 24:
            return 0, ()
        options = []
        for k in range(8):
            rest, tail = best(b + 1, p1, k)
            options.append((rest + cost(b, (p2, p1, k)), (k,) + tail))
        return min(options)

    total, choice = best(0, 0, 0)
    assert total == int(audit["minimum_weighted_disagreement"])
    return [vecs[b][k] for b, k in enumerate(choice)]


# ---------------------------------------------------------------- stage 4
def solve_polarity(edges, ledger):
    entries = [e for b in range(24) for e in sorted(edges[b])[:3 if b < 8 else 2]]
    w = [int.from_bytes(hashlib.sha256(ser(e)).digest()[:24], "big") for e in entries]
    target, n, K = int(ledger["checksum_decimal"]), len(entries), 1 << 40
    M = [[0] * (n + 2) for _ in range(n + 1)]
    for i in range(n):
        M[i][i], M[i][n + 1] = 2, K * w[i]
    M[n] = [-1] * n + [1, -K * target]
    B = IntegerMatrix.from_matrix(M)
    LLL.reduction(B)

    def find():
        for row in B:
            v = list(row)
            if v[n + 1] == 0 and abs(v[n]) == 1 and all(abs(a) == 1 for a in v[:n]):
                bits = [(a * v[n] + 1) // 2 for a in v[:n]]
                if sum(x * y for x, y in zip(bits, w)) == target:
                    return bits

    bits = find()
    for block in (10, 20, 30):
        if bits:
            break
        BKZ.reduction(B, BKZ.Param(block))
        bits = find()
    assert bits, "lattice reduction failed"
    return [e[:3] + ([e[4], e[3]] if bit else [e[3], e[4]]) + e[5:] for e, bit in zip(entries, bits)]


def main(path):
    data = open(path, "rb").read()
    pos = data.index(b"MRCY")
    size = struct.unpack("<I", data[pos + 4:pos + 8])[0]
    register = json.loads(data[pos + 8:pos + 8 + size])["register"]
    rate, iq = wavfile.read(path)
    iq = iq.astype(np.int64)
    assert rate == FS

    print("[1] demodulating and repairing 980 pages")
    archive = decode_pages(iq, register)

    print("[2] separating sources and fitting frequency laws")
    passes = iq[register["capture_offset_frames"]:].reshape(240, 8369, 2)
    laws = fit_banks(separate_sources(passes, archive["acquisition"]))
    edges = build_edges(laws)
    audit = json.loads(open_envelope(find_route(edges, archive["route"]), archive["sealed_audit"]))

    print("[3] solving the cross-bank phase audit")
    chosen = solve_audit(laws, audit)
    terminal = []
    for b, v in enumerate(chosen):
        e, = [e for e in edges[b] if v in (e[3], e[4])]
        terminal.append([b, e[1], e[2], v, e[4] if e[3] == v else e[3]] + e[5:])
    ledger = json.loads(open_envelope(terminal, audit["sealed_polarity_ledger"]))

    print("[4] solving the 56-bit polarity ledger with LLL")
    material = solve_polarity(edges, ledger)
    print("\nFLAG:", open_envelope(material, ledger["final_envelope"]).decode())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
