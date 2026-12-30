#!/usr/bin/env python3
"""The Ladder Tax - end-to-end solver.
Usage: python3 solve.py The_Ladder_Tax.png
Needs: numpy, pillow, cysignals, fpylll
"""
import sys, io, json, zlib, struct, hashlib, hmac, itertools, random
from collections import Counter
import numpy as np
from PIL import Image
from fpylll import IntegerMatrix, LLL

# ---------- 1. APNG parsing ----------
def chunk(t, b):
    return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))

def parse_apng(path):
    d = open(path, 'rb').read()
    i, frames = 8, []
    while i + 8 <= len(d):
        n = int.from_bytes(d[i:i+4], 'big'); t = d[i+4:i+8]; b = d[i+8:i+8+n]
        if t == b'fcTL':
            _, w, h, x, y, num = struct.unpack('>IIIIIH', b[:22])
            frames.append(dict(w=w, h=h, x=x, y=y, num=num, z=b''))
        elif t == b'IDAT': frames[-1]['z'] += b
        elif t == b'fdAT': frames[-1]['z'] += b[4:]
        i += 12 + n
    return frames

def pixels(f):
    ihdr = struct.pack('>IIBBBBB', f['w'], f['h'], 8, 2, 0, 0, 0)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', f['z']) + chunk(b'IEND', b'')
    return np.array(Image.open(io.BytesIO(png))).astype(int)

def stream_xor(material, ct):
    key = hashlib.sha256(material).digest()
    ks = b''.join(hmac.new(key, c.to_bytes(4, 'big'), hashlib.sha256).digest()
                  for c in range(len(ct) // 32 + 1))
    return bytes(a ^ b for a, b in zip(ct, ks))

def unseal(material, sealed):
    pt = stream_xor(material, bytes.fromhex(sealed['ciphertext']))
    assert hashlib.sha256(pt).hexdigest() == sealed['sha256'], 'bad key'
    return pt

frames = parse_apng(sys.argv[1])
base = pixels(frames[0])
def diff(f):  # red-channel displacement against the baseline frame
    return (pixels(f) - base[f['y']:f['y']+f['h'], f['x']:f['x']+f['w']])[..., 0]

wide = [f for f in frames[1:] if f['w'] == 576]
narrow = [f for f in frames[1:] if f['w'] == 72]
print(f'[+] frames: {len(frames)} ({len(wide)} exposures, {len(narrow)} rungs)')

# ---------- 2. exposures -> bit planes -> LDR0 / LDR1 ----------
X = np.stack([diff(f)[::2, ::2].ravel() for f in wide])
planes = []
for t in itertools.product([1, -1], repeat=7):
    s = np.array((1,) + t) @ X
    if np.all(np.abs(s) == 8):
        planes.append((s > 0).astype(np.uint8))
assert len(planes) == 8
for k, p in enumerate(planes):   # one of these is the readable instruction sheet
    Image.fromarray(p.reshape(88, 288) * 255).resize((1152, 352), 0).save(f'plane{k}.png')

shards = {}
for c in itertools.combinations(range(8), 4):
    x = np.bitwise_xor.reduce([planes[i] for i in c])
    for inv in (0, 1):
        b = np.packbits(x ^ inv).tobytes()
        if b[:4] in (b'LDR0', b'LDR1'):
            n = int.from_bytes(b[4:6], 'big'); s = b[6:6+n]
            if hashlib.sha256(s).digest() == b[6+n:38+n]:
                shards[b[:4]] = s
spec = json.loads(shards[b'LDR0'] + shards[b'LDR1'])
print('[+] LDR0 + LDR1 joined, SHA-256 of both shards OK')

# ---------- 3. rungs -> 43x43 projections ----------
copies = {}
for f in narrow:
    bits = (diff(f).reshape(44, 6, 12, 6).sum((1, 3)) > 0)
    rows = [int(''.join('1' if v else '0' for v in r), 2) for r in bits]
    a, b = divmod(rows[0], 64)
    bins = [None] * 43
    for j in range(43):
        bins[(a * j + b) % 43] = rows[j + 1]
    copies.setdefault(f['num'], []).append(bins)

cands = {l: list(zip(*c)) for l, c in copies.items()}
major = {l: [Counter(x).most_common(1)[0][0] for x in c] for l, c in cands.items()}
T = sum(major[1])
opts = {}
for l, c in cands.items():
    bad = [j for j, x in enumerate(c) if len(set(x)) == 3]
    opts[l] = []
    for choice in itertools.product(*[c[j] for j in bad]):
        v = list(major[l])
        for j, val in zip(bad, choice): v[j] = val
        if sum(v) == T: opts[l].append(v)
print(f'[+] {len(copies)} views, common total {T}')

# ---------- 4. anchors from PNG filter bytes ----------
def filters(f):
    raw = zlib.decompress(f['z'])
    return [raw[y * (3 * f['w'] + 1)] for y in range(f['h'])]

digits = filters(frames[0])
for f in sorted(wide, key=lambda f: f['num']):
    digits += filters(f)
b5 = lambda s: int(''.join(map(str, s)), 5)
anchors = {}
for k in range(b5(digits[:4])):
    cell, val = divmod(b5(digits[4+8*k:12+8*k]), 64)
    anchors[divmod(cell, 43)] = val
print(f'[+] {len(anchors)} anchor cells')

# ---------- 5. identify slopes by moments ----------
p = 43
mom = lambda v, k: sum(pow(j, k, p) * x for j, x in enumerate(v)) % p

def rref(rows, ncols, mod):
    r, piv = 0, []
    for c in range(ncols):
        q = next((i for i in range(r, len(rows)) if rows[i][c] % mod), None)
        if q is None: continue
        rows[r], rows[q] = rows[q], rows[r]
        inv = pow(rows[r][c], -1, mod)
        rows[r] = [a * inv % mod for a in rows[r]]
        for i in range(len(rows)):
            if i != r and rows[i][c] % mod:
                m = rows[i][c]
                rows[i] = [(a - m * b) % mod for a, b in zip(rows[i], rows[r])]
        piv.append(c); r += 1
    return piv

poly = {}
for k in range(1, 8):   # moment k of view s is a degree-k polynomial in s
    lead = mom(opts[44][0], k)
    A = [[pow(s, i, p) for i in range(k)] + [(mom(opts[s+1][0], k) - lead * pow(s, k, p)) % p]
         for s in range(k)]
    rref(A, k, p)
    cf = [row[-1] for row in A] + [lead]
    poly[k] = [sum(c * pow(s, i, p) for i, c in enumerate(cf)) % p for s in range(p)]

slope = {s: opts[s+1][0] for s in range(7)}
for l, o in opts.items():
    if l <= 7 or l == 44: continue
    hits = [(s, v) for v in o for s in range(7, 43)
            if all(mom(v, k) == poly[k][s] for k in range(1, 8))]
    assert len(hits) == 1
    slope[hits[0][0]] = hits[0][1]
missing = [s for s in range(43) if s not in slope]
print(f'[+] missing slopes: {missing}')

# ---------- 6. restore the four lost views, invert the Radon transform ----------
P = 2**31 - 1
n = 43 * len(missing)
eqs = []
for (y, x), val in anchors.items():
    row = [0] * (n + 1); rhs = 43 * val + T - opts[44][0][y]
    for s in range(43):
        v = (x + s * y) % 43
        if s in slope: rhs -= slope[s][v]
        else: row[missing.index(s) * 43 + v] += 1
    row[-1] = rhs % P; eqs.append(row)
for i in range(len(missing)):
    eqs.append([1 if i*43 <= c < (i+1)*43 else 0 for c in range(n)] + [T])
piv = rref(eqs, n, P)
assert len(piv) == n
for i, s in enumerate(missing):
    slope[s] = [eqs[i*43 + v][-1] for v in range(43)]

M = [[0] * 43 for _ in range(43)]
for y in range(43):
    for x in range(43):
        t = sum(slope[s][(x + s*y) % 43] for s in range(43)) - T + opts[44][0][y]
        assert t % 43 == 0
        M[y][x] = t // 43
        assert 0 <= M[y][x] < 64
assert all(M[y][x] == v for (y, x), v in anchors.items())
print('[+] 43x43 grid restored, all anchors match')

# ---------- 7. constrained route ----------
start = (0, 0, -1, 0, 0, 0, 0)   # r, c, dir, turns, right ladders, down ladders, stamp
best = {start: (0, None)}
layers = [[] for _ in range(85)]; layers[0] = [start]
for d in range(84):
    for st in layers[d]:
        r, c, dr, turns, nr, nd, sm = st
        cost, v = best[st][0], M[r][c]
        for nxt in (0, 1):
            t2 = turns + (dr >= 0 and dr != nxt)
            if t2 > 22: continue
            for step in (1, 3):
                lad = step == 3
                if lad and not v >> (4 + nxt) & 1: continue
                a, b = (r, c + step) if nxt == 0 else (r + step, c)
                if a > 42 or b > 42: continue
                x = nr + (lad and nxt == 0); y = nd + (lad and nxt == 1)
                if x > 4 or y > 6: continue
                w, q = M[a][b], (a + 1) * (b + 1)
                ns = (a, b, nxt, t2, x, y, (sm + (q ^ w) % 11) % 11)
                nc = cost + (w % 16 + 4*lad) * 10**8 + ((131*a + 197*b + 53*w) ^ q) % 997
                if ns not in best:
                    layers[d + step].append(ns); best[ns] = (nc, st)
                elif nc < best[ns][0]:
                    best[ns] = (nc, st)
st = min((s for s in layers[84] if s[3:] == (22, 4, 6, 5)), key=lambda s: best[s][0])
print('[+] route cost (primary, secondary):', divmod(best[st][0], 10**8))
path = []
while st:
    prev = best[st][1]
    path.append([st[0], st[1], int(prev is not None and abs(st[0]-prev[0]) + abs(st[1]-prev[1]) == 3)])
    st = prev
path.reverse()
compact = lambda o: json.dumps(o, separators=(',', ':')).encode()
reg = json.loads(unseal(compact(path), spec['sealed']))

# ---------- 8. hidden number problem with two outliers ----------
p61, obs = 2**61 - 1, reg['observed']
t = [[1 + int.from_bytes(hashlib.sha256(compact([i, path[i], j])).digest()[:8], 'big') % (p61 - 1)
      for j in range(6)] for i in range(1, 37)]

def attempt(S):
    m = len(S)
    G = [[t[i][j] for i in S] for j in range(6)]
    piv = rref(G, m, p61)
    target = [obs[i] * 2**37 + 2**36 for i in S]
    B = [g + [0] for g in G]
    B += [[p61 if c == k else 0 for c in range(m)] + [0] for k in range(m) if k not in piv]
    B.append(target + [2**36])
    A = IntegerMatrix.from_matrix(B); LLL.reduction(A)
    for row in A:
        v = list(row)
        if abs(v[-1]) != 2**36: continue
        sg = 1 if v[-1] > 0 else -1
        E = [t[i] + [(target[k] - sg * v[k]) % p61] for k, i in enumerate(S)]
        rref(E, 6, p61)
        z = [E[k][6] for k in range(6)]
        if sum((sum(a*b for a, b in zip(t[i], z)) % p61) >> 37 == obs[i] for i in range(36)) >= 34:
            return z

z = None
while z is None:
    z = attempt(random.sample(range(36), 22))
print('[+] z =', z)
print('[+] FLAG:', unseal(compact(z), reg['sealed']).decode())
