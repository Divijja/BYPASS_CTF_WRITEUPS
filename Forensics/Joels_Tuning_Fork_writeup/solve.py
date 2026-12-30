#!/usr/bin/env python3
"""Joel's Tuning Fork solver.   Usage: python solve.py Joels_Tuning_Fork.wav

Audio -> 48-byte token -> 19 chained, encrypted notebook pages -> flag.
Each pN() solves page N; its answer is the key to page N+1.
"""
import base64, collections, hashlib, hmac, io, itertools, json, random, struct, sys, wave, zlib
import numpy as np


# ---------------------------------------------------------------- helpers
def evidence(page):
    """Evidence items by file name (the parsed JSON for .json items)."""
    return {e['name']: e.get('json', e) for e in page['evidence']}


def first(page):
    return page['evidence'][0]['json']


def sha_ok(data, digest):
    return hashlib.sha256(data).hexdigest() == digest


def solve_mod(M, B, p=257):
    """Gaussian elimination mod p: return X with M X = B, or None if singular."""
    n = len(M[0])
    A = [list(m) + list(b) for m, b in zip(M, B)]
    for c in range(n):
        piv = next((i for i in range(c, len(A)) if A[i][c] % p), None)
        if piv is None:
            return None
        A[c], A[piv] = A[piv], A[c]
        inv = pow(A[c][c], -1, p)
        A[c] = [v * inv % p for v in A[c]]
        for i in range(len(A)):
            if i != c and A[i][c]:
                f = A[i][c]
                A[i] = [(u - f * v) % p for u, v in zip(A[i], A[c])]
    return [row[n:] for row in A[:n]]


def hamming_nibble(c):
    """Correct one error in a Hamming(7,4) word and return its data nibble."""
    c = list(c)
    s = 0
    for i, b in enumerate(c):
        if b:
            s ^= i + 1
    if s:
        c[s - 1] ^= 1
    return c[2] * 8 + c[4] * 4 + c[5] * 2 + c[6]


# ---------------------------------------------------------------- stage 0: audio -> token
def audio_token(y, meta):
    def S(t, f): return np.sin(2 * np.pi * f * t)
    def C(t, f): return np.cos(2 * np.pi * f * t)

    def template(mode, k, t):
        if mode == 'two-tone':
            return (S(t, 3 + k // 4) + C(t, 8 + k % 4)) / 2
        if mode == 'phase':
            return np.cos(2 * np.pi * 5 * t + np.pi * k / 8)
        if mode == 'chirp':
            return np.sin(2 * np.pi * (2 * t + (k + 2) * t * t / 2))
        if mode == 'position':
            return np.where(np.floor(16 * t) == k, 1, -0.15)
        if mode == 'amplitude':
            return (k - 7.5) / 8 * S(t, 4)
        return sum((1 if k >> i & 1 else -1) * S(t, i + 2) for i in range(4)) / 4

    out = b''
    for br in meta['bursts']:
        z = y[br['frame_start']:br['frame_start'] + br['frame_count']]
        # inverse of the echo filter y[t] = 4x[t] - x[t-2] + 2x[t-4]
        x = np.zeros(len(z))
        for n in range(len(z)):
            x[n] = (z[n] + (x[n-2] if n >= 2 else 0) - 2 * (x[n-4] if n >= 4 else 0)) / 4
        N = br['symbol_samples']
        T = np.array([1200 * template(br['mode'], k, np.arange(N) / N) for k in range(16)])
        ks = [int(((T - x[i*N:(i+1)*N]) ** 2).mean(1).argmin()) for i in range(len(x) // N)]
        # undo the affine label map k = (a*v + b) % 16 using the three known labels
        a, b = next((a, b) for a in range(1, 16, 2) for b in range(16)
                    if [(a * v + b) % 16 for v in br['known_prefix']] == ks[:3])
        v = [pow(a, -1, 16) * (k - b) % 16 for k in ks[3:]]
        out += bytes(v[i] << 4 | v[i+1] for i in range(0, len(v), 2))
    return out.hex()


def open_page(notebook, n, previous_answer):
    page = notebook['pages'][n-1]
    key = hashlib.sha256(previous_answer.encode() + bytes.fromhex(notebook['salt'])).digest()
    body = base64.b64decode(page['body'])
    stream = b''
    counter = 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack('>HI', n, counter), 'sha256').digest()
        counter += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    assert sha_ok(plain, page['sha256']), 'wrong key for page %d' % n
    return plain


# ---------------------------------------------------------------- pages 1-18
def p1(page):
    """Spread spectrum: 3 samples/chip (+1 every 19th chip), despread, Hamming, CRC32."""
    E = evidence(page)
    R = E['receiver.json']
    x = np.frombuffer(base64.b64decode(E['capture.i16']['base64']), '<i2').astype(float)
    sync = [int(c) * 2 - 1 for c in R['sync']]
    nbits = 16 + 504
    L = np.array([3 + ((i + 1) % 19 == 0) for i in range(nbits * 31)])
    idx = np.repeat(np.arange(len(L)), L)
    for code in R['chip_candidates']:
        s = np.outer(sync, code).ravel()
        t = s[idx[:int(L[:len(s)].sum())]]
        cor = [x[o:o+len(t)] @ t / len(t) for o in range(513)]
        o = int(np.argmax(np.abs(cor)))
        chips = np.array(code)[np.arange(len(L)) % 31]
        w = x[o:o+len(idx)]
        w = np.pad(w, (0, len(idx) - len(w)))
        soft = np.bincount(idx, w * chips[idx] * np.sign(cor[o])).reshape(nbits, 31).sum(1)
        words = (soft > 0).astype(int)[16:].reshape(7, 72).T      # deinterleave
        nib = [hamming_nibble(r) for r in words]
        d = bytes(nib[i] * 16 + nib[i+1] for i in range(0, 72, 2))
        if zlib.crc32(d[:32]).to_bytes(4, 'big') == d[32:]:
            return d[:32].decode()


def p2(page):
    """FIR filter: RANSAC kernel and bias, try every rotation, invert, CRC."""
    E = evidence(page)
    trials = E['impulse-calibration.json']['trials']
    A = np.array([t[0][1:] + [1] for t in trials], float)
    b = np.array([t[1] - t[0][0] for t in trials], float)
    while True:
        s = random.sample(range(len(trials)), 9)
        try:
            x = np.linalg.solve(A[s], b[s])
        except np.linalg.LinAlgError:
            continue
        r = np.round(x)
        if np.abs(x - r).max() < 1e-6 and (np.abs(A @ r - b) < .5).sum() >= len(trials) - 9:
            break
    h = [1] + [int(v) for v in r[:8]]
    bias = int(r[8])
    R = E['shuffled-ring.json']
    for rot in range(len(R['samples'])):
        m = list(R['history_oldest_first'])
        for v in R['samples'][rot:] + R['samples'][:rot]:
            m.append(v - bias - sum(h[i] * m[-i] for i in range(1, 9)))
            if not 0 <= m[-1] < 128:
                break
        else:
            msg = bytes(m[8:])
            if zlib.crc32(msg) == R['message_crc32']:
                return msg.decode() + '|' + ','.join(map(str, h + [bias]))


def p3(page):
    """Dual tone: learn clock factor and tone pairs, search timing, check CRC."""
    E = evidence(page)
    C = E['terminal-card.json']

    def read(name):
        w = wave.open(io.BytesIO(base64.b64decode(E[name]['base64'])))
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)

    train, rec = read('training.wav'), read('recording.wav')
    scale = len(train) / 32 / 640
    F = np.array(C['nominal_frequency_candidates'])
    L = len(train) // 32
    basis = np.exp(-2j * np.pi * np.outer(F / scale, np.arange(L)) / 8000)
    book = {}
    for i, c in enumerate(C['training_symbols']):
        a = np.abs(basis @ train[i*L:(i+1)*L])
        book[c] = sorted(np.argsort(a)[-2:].tolist())
    chars = list(book)
    idx = np.array([book[c] for c in chars])
    n = np.arange(len(rec))
    P = np.array([np.concatenate([[0], np.cumsum(rec * np.exp(-2j * np.pi * f / scale * n / 8000))])
                  for f in F])

    def power(a, b):
        return np.abs(P[:, b] - P[:, a]) ** 2 / (b - a)

    def layout(start, delta, mode, phase):
        pair = {'a': (L, L + delta), 'b': (L - delta//2, L + delta - delta//2), 'c': (L - delta, L)}[mode]
        return start + np.concatenate([[0], np.cumsum([pair[(i + phase) % 2] for i in range(77)])])

    best = None
    for delta, mode, phase, start in itertools.product(
            C['actual_duration_delta_candidates'], 'abc', (0, 1), range(0, 601, 4)):
        e = layout(start, delta, mode, phase)
        if e[-1] > len(rec):
            continue
        score = sum(np.sort(power(e[i], e[i+1]))[-2:].sum() for i in range(77))
        if best is None or score > best[0]:
            best = (score, e)
    e = best[1]
    out = ''.join(chars[np.sqrt(power(e[i], e[i+1]))[idx].sum(1).argmax()] for i in range(77))
    crc = 0
    for c in out[70:]:
        crc = crc * 32 + C['alphabet'].index(c)
    assert zlib.crc32(out[6:70].encode()) == crc
    pairs = ','.join('%d/%d' % (F[book[c][0]], F[book[c][1]]) for c in C['alphabet'])
    return out[6:70] + '|' + pairs


def p4(page):
    """Recover bit permutation and polarity by majority vote, then Hamming decode."""
    E = evidence(page)
    cap, cal = E['capture.json'], E['codebook-calibration.json']

    def encode(n):
        c = [0] * 7
        c[2], c[4], c[5], c[6] = [n >> s & 1 for s in (3, 2, 1, 0)]
        for p in (1, 2, 4):
            c[p-1] = sum(c[i-1] for i in range(1, 8) if i & p and i != p) % 2
        return c

    perm, pol = [], []
    for j in range(7):
        _, i, p = min((sum(encode(n)[i] ^ p != o[j] for n, o in cal['training']), i, p)
                      for i in range(7) for p in (0, 1))
        perm.append(i)
        pol.append(p)
    tags = {t['tag']: t['actual_plane'] for t in cal['plane_tags']}
    W = cap['word_count']
    words = [[0] * 7 for _ in range(W)]
    for k, t in enumerate(cap['planes']):
        for i in range(W):
            words[i][tags[t]] = int(cap['bits'][k*W + i])
    nib = []
    for o in words:
        c = [0] * 7
        for q in range(7):
            c[perm[q]] = o[q] ^ pol[q]
        nib.append(hamming_nibble(c))
    d = bytes(nib[i] * 16 + nib[i+1] for i in range(0, W, 2))
    assert zlib.crc32(d[:-4]).to_bytes(4, 'big') == d[-4:]
    return d[:-4].decode() + '|' + ','.join(map(str, perm)) + '|' + ''.join(map(str, pol))


def p5(page):
    """Affine model with one interaction: RANSAC over all 15 feature pairs."""
    R = first(page)['rows']
    N = len(R)
    X = np.array([r['features'] for r in R], float)
    y = np.array([r['output'] for r in R], float)
    for a, b in itertools.combinations(range(6), 2):
        A = np.column_stack([np.ones(N), X, X[:, a] * X[:, b]])
        for _ in range(3000):
            s = random.sample(range(N), 8)
            try:
                r = np.round(np.linalg.solve(A[s], y[s]))
            except np.linalg.LinAlgError:
                continue
            ok = np.abs(A @ r - y) < .5
            if ok.sum() >= N - 14 and np.abs(r).max() <= 15:
                bad = sorted(R[i]['id'] for i in np.flatnonzero(~ok))
                return '%d,%d|' % (a, b) + ','.join(str(int(v)) for v in r) + '|' + ','.join(bad)


def p6(page):
    """Convolutional code: fit masks and polarities, Viterbi decode."""
    E = evidence(page)
    cap, train = E['capture.json'], E['known-experiments.json']['training']
    parity = [bin(i).count('1') & 1 for i in range(32)]

    def states(bits):
        h = 0
        for b in bits:
            x = h << 1 | int(b)
            yield x
            h = x & 15

    X = [(list(states(t['input'])), t['output']) for t in train]
    masks, pols = [], []
    for c in range(3):
        _, m, p = min((sum(parity[x & m] ^ p != int(o[3*i+c]) for xs, o in X for i, x in enumerate(xs)), m, p)
                      for m in range(1, 32) for p in (0, 1))
        masks.append(m)
        pols.append(p)
    r = cap['encoded']
    cost = [0] + [10**9] * 15
    back = []
    for i in range(len(r) // 3):
        new, b = [10**9] * 16, [None] * 16
        for h in range(16):
            for bit in (0, 1):
                x = h << 1 | bit
                m = cost[h] + sum(parity[x & masks[c]] ^ pols[c] != int(r[3*i+c]) for c in range(3))
                if m < new[x & 15]:
                    new[x & 15], b[x & 15] = m, (h, bit)
        cost = new
        back.append(b)
    s, out = 0, []
    for b in back[::-1]:
        s, bit = b[s]
        out.append(bit)
    out = out[::-1][:-4]
    d = bytes(int(''.join(map(str, out[i:i+8])), 2) for i in range(0, len(out), 8))
    assert zlib.crc32(d[:-4]).to_bytes(4, 'big') == d[-4:]
    return d[:-4].decode() + '|' + ','.join(map(str, masks)) + '|' + ''.join(map(str, pols))


def p7(page):
    """Affine map over F257: RANSAC on probes, then invert."""
    E = first(page)
    P = E['probes']

    def apply(X, x):
        return [sum(v * X[i][k] for i, v in enumerate(list(x) + [1])) % 257 for k in range(6)]

    while True:
        s = random.sample(P, 7)
        X = solve_mod([x + [1] for x, _ in s], [y for _, y in s])
        if X and sum(apply(X, x) == y for x, y in P) >= len(P) - 5:
            break
    b = X[6]
    A = [[X[k][i] for k in range(6)] for i in range(6)]
    out = [r[0] for t in E['target'] for r in solve_mod(A, [[(t[i] - b[i]) % 257] for i in range(6)])]
    msg = bytes(out).rstrip(b'\0')
    assert sha_ok(msg, E['answer_sha256'])
    return msg.decode()


def p8(page):
    """Circular convolution over F257: solve for the kernel, then deconvolve."""
    E = first(page)
    P = E['probes']

    def circulant(x):
        return [[x[(i - k) % 17] for k in range(17)] for i in range(17)]

    for x, y in P:
        k = solve_mod(circulant(x), [[v] for v in y])
        if not k:
            continue
        k = [r[0] for r in k]
        if all([sum(a * b for a, b in zip(row, k)) % 257 for row in circulant(u)] == v for u, v in P):
            break
    out = [r[0] for t in E['target'] for r in solve_mod(circulant(k), [[v] for v in t])]
    msg = bytes(out).rstrip(b'\0')
    assert sha_ok(msg, E['answer_sha256'])
    return msg.decode()


def p9(page):
    """Substitution + 7-position permutation: try all 7! orders."""
    E = first(page)

    def score(q):
        counts = collections.defaultdict(collections.Counter)
        for x, y in E['probes']:
            for b in range(0, len(x), 7):
                for o in range(7):
                    counts[x[b+q[o]]][y[b+o]] += 1
        return sum(max(c.values()) for c in counts.values()), q, counts

    _, q, counts = max((score(q) for q in itertools.permutations(range(7))), key=lambda r: r[0])
    inverse = {c.most_common(1)[0][0]: k for k, c in counts.items()}
    t = E['target']
    out = ['?'] * len(t)
    for b in range(0, len(t), 7):
        for i in range(7):
            out[b+q[i]] = inverse.get(t[b+i], '?')
    msg = ''.join(out)[:32]
    assert sha_ok(msg.encode(), E['answer_sha256'])
    return msg


def p10(page):
    """Bit permutation + XOR mask: best source bit for every output bit."""
    E = first(page)
    source, mask = [], 0
    for o in range(32):
        _, i, m = min((sum((x >> i & 1) ^ m != (y >> o & 1) for x, y in E['probes']), i, m)
                      for i in range(32) for m in (0, 1))
        source.append(i)
        mask |= m << o
    out = b''
    for t in E['target']:
        x = 0
        for o, i in enumerate(source):
            x |= ((t ^ mask) >> o & 1) << i
        out += x.to_bytes(4, 'little')
    msg = out.rstrip(b'\0')
    assert sha_ok(msg, E['answer_sha256'])
    return msg.decode()


def p11(page):
    """Serial lanes: recover lane order and XOR masks from calibration."""
    E = evidence(page)
    C = E['card.json']
    cal = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in C['calibration']]
    lanes = [base64.b64decode(E['lanes/%d.bin' % i]['base64']) for i in range(8)]
    words = [[0] * 8 for _ in lanes[0]]
    for o in range(8):
        votes = [(collections.Counter(a[i] ^ b[o] for a, b in cal).most_common(1)[0], i) for i in range(8)]
        (mask, _), i = max(votes, key=lambda v: v[0][1])
        for r in range(len(words)):
            words[r][i] = lanes[o][r] ^ mask
    d = b''.join(map(bytes, words))[:C['size']]
    assert sha_ok(d, C['archive_sha256'])
    return d[256:304].decode()


def p12(page):
    """Base32 with permuted alphabet: learn it, keep CRC-valid records."""
    E = evidence(page)
    C = E['card.json']
    votes = collections.defaultdict(collections.Counter)
    for x in C['examples']:
        for a, b in zip(x['encoded'], base64.b32encode(bytes.fromhex(x['raw'])).decode().rstrip('=')):
            votes[a][b] += 1
    table = {a: c.most_common(1)[0][0] for a, c in votes.items()}
    records = {r['order']: r['content'] for r in E['records.json']
               if zlib.crc32(r['content'].encode()) == r['crc32']}
    s = ''.join(table[c] for k in sorted(records) for c in records[k])
    d = base64.b32decode(s + '=' * (-len(s) % 8))
    assert sha_ok(d, C['archive_sha256'])
    return d[256:304].decode()


def p13(page):
    """Phase increments: demodulate blocks, map increments to dibits via pilot."""
    E = first(page)

    def increments(x):
        z = np.array(x, float).reshape(-1, 48) @ np.exp(-2j * np.pi * 5 * np.arange(48) / 48)
        return np.round(np.diff(np.angle(z)) / (np.pi / 2)).astype(int) % 4

    votes = collections.defaultdict(collections.Counter)
    for d, c in zip(increments(E['pilot']), E['pilot_text'][1:]):
        votes[int(d)][int(c)] += 1
    table = {k: c.most_common(1)[0][0] for k, c in votes.items()}
    q = [table[int(d)] for d in increments(E['target'])]
    msg = bytes(q[i]*64 + q[i+1]*16 + q[i+2]*4 + q[i+3] for i in range(0, len(q), 4))
    assert sha_ok(msg, E['answer_sha256'])
    return msg.decode()


def p14(page):
    """Chirp slopes: matched filter against the 33 possible slopes."""
    E = first(page)
    pilot = np.array(E['pilot'], float)
    rec = np.array(E['recording'], float)
    N = len(pilot) // 32
    t = np.arange(N) / N
    T = np.array([np.exp(2j * np.pi * (14*t + s*t*t/2)) for s in range(-16, 17)])

    def slope(x):
        return int(np.abs(T.conj() @ x).argmax())

    table = {slope(pilot[i*N:(i+1)*N]): E['alphabet'][i] for i in range(32)}
    msg = ''.join(table[slope(rec[i*N:(i+1)*N])] for i in range(len(rec) // N))
    assert sha_ok(msg.encode(), E['answer_sha256'])
    return msg


def p15(page):
    """Block fragments: parse both layouts, keep CRC-valid, search the parent chain."""
    C = evidence(page)['directory-card.json']
    valid = collections.defaultdict(list)
    for e in page['evidence'][1:]:
        b = base64.b64decode(e['base64'])
        for rev in 'AB':
            if rev == 'A':
                parent, ordinal, length, crc = struct.unpack('<BBHI', b[:8])
            else:
                crc, ordinal, parent, length = struct.unpack('>IBBH', b[:8])
            if length != len(b) - 8 or length % 2:
                continue
            white = (parent ^ (ordinal * 29)) & 255
            payload = bytes(x ^ white for x in b[8:])
            runs = [(payload[i], payload[i+1]) if rev == 'A' else (payload[i+1], payload[i])
                    for i in range(0, length, 2)]
            if not all(count for count, _ in runs):
                continue
            prev, plain = 0, bytearray()
            for count, value in runs:
                for _ in range(count):
                    prev ^= value
                    plain.append(prev)
            if zlib.crc32(plain) == crc:
                valid[(parent, ordinal)].append((crc, bytes(plain)))

    def search(i, parent, chain):
        if i == C['blocks']:
            data = b''.join(c[1] for c in chain)
            good = chain[-1][0] == C['terminal_crc32'] and sha_ok(data, C['archive_sha256'])
            return data if good else None
        for block in valid[(parent, i % 8)]:
            found = search(i + 1, block[0] & 255, chain + [block])
            if found:
                return found

    return search(0, 0, []).decode()


def p16(page):
    """Huffman: brute force the missing code lengths and both error bursts."""
    E = first(page)
    bits = [int(c) for c in E['transmitted_bits']]
    cand = [[(s, l) for l in E['burst_lengths'] for s in range(a, b - l + 1)]
            for a, b in E['burst_windows']]
    missing = sorted(k for k, v in E['partial_lengths'].items() if v is None)
    position = [p for i in range(4) for p in range(i, len(bits), 4)]
    for perm in itertools.permutations(E['erased_length_multiset']):
        lengths = dict(E['partial_lengths'])
        lengths.update(zip(missing, perm))
        code, prev, table = 0, 0, {}
        for n, c in sorted((v, k) for k, v in lengths.items()):
            code <<= n - prev
            table[(n, code)] = c
            code += 1
            prev = n
        for a, b in itertools.product(*cand):
            t = bits[:]
            for s, l in (a, b):
                for k in range(s, s + l):
                    t[k] ^= 1
            stream = [0] * len(bits)
            for p, v in zip(position, t):
                stream[p] = v
            cur, n, out = 0, 0, []
            for v in stream:
                cur, n = cur * 2 + v, n + 1
                if (n, cur) in table:
                    out.append(table[(n, cur)])
                    cur, n = 0, 0
                elif n > 8:
                    break
            msg = ''.join(out)
            if n == 0 and len(msg) == E['plaintext_length'] and zlib.crc32(msg.encode()) == E['crc32']:
                return (msg + '|%d:%d,%d:%d|' % (a + b) +
                        ','.join('%s:%d' % (k, lengths[k]) for k in missing))


def p17(page):
    """Polynomial-coded stripes over F257: reject two corrupt shards per group."""
    groups = collections.defaultdict(list)
    for e in page['evidence'][1:]:
        b = base64.b64decode(e['base64'])
        shard = e['name'].split('/')[1].split('.')[0]
        groups[b[:10]].append((shard, b[10], list(struct.unpack('>20H', b[11:51]))))

    def evaluate(K, x):
        return [sum(K[d][c] * pow(x, d, 257) for d in range(8)) % 257 for c in range(20)]

    bad, chunks = [], {}
    for shards in groups.values():
        while True:
            s = random.sample(shards, 8)
            K = solve_mod([[pow(x, d, 257) for d in range(8)] for _, x, _ in s], [v for _, _, v in s])
            if not K:
                continue
            wrong = [i for i, x, v in shards if evaluate(K, x) != v]
            if len(wrong) <= 2:
                break
        frame = bytes(v for row in K for v in row)
        end = 2 + frame[1]
        assert zlib.crc32(frame[:end]).to_bytes(4, 'big') == frame[end:end+4]
        chunks[frame[0]] = frame[2:end]
        bad += wrong
    return b''.join(chunks[k] for k in sorted(chunks)).decode() + '|' + ','.join(sorted(bad))


def p18(page):
    """PPM film: undo row shifts, map red values to nibbles."""
    E = evidence(page)
    C = E['card.json']
    pixels = base64.b64decode(E['film.ppm']['base64']).split(b'\n', 3)[3]
    W = C['width']
    proto = {v: c['nibble'] for c in C['calibration'] for v in c['samples']}
    nib = []
    for r in range(C['height']):
        row = [pixels[3 * (r*W + i)] for i in range(W)]
        s = C['row_left_shifts'][r] % W
        nib += [proto[min(proto, key=lambda k: abs(k - v))] for v in row[-s:] + row[:-s]]
    d = bytes(nib[i] * 16 + nib[i+1] for i in range(0, len(nib), 2))[:C['size']]
    assert sha_ok(d, C['archive_sha256'])
    return d[256:304].decode()


# ---------------------------------------------------------------- main
def main(path):
    with open(path, 'rb') as f:
        raw = f.read()
    # RIFF chunks: 'data' holds the audio, 'qCFG' the notes and sealed notebook
    chunks, i = {}, 12
    while i + 8 <= len(raw):
        size = int.from_bytes(raw[i+4:i+8], 'little')
        chunks[raw[i:i+4]] = raw[i+8:i+8+size]
        i += 8 + size + (size & 1)
    meta = json.loads(chunks[b'qCFG'].rstrip(b'\0'))
    answer = audio_token(np.frombuffer(chunks[b'data'], '<i2').astype(float), meta)
    print('token  :', answer)

    solvers = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14, p15, p16, p17, p18]
    for n, solver in enumerate(solvers, 1):
        answer = solver(json.loads(open_page(meta['notebook'], n, answer)))
        print('page %2d: %s' % (n, answer if len(answer) <= 70 else answer[:70] + '...'), flush=True)
    print('\nFLAG:', open_page(meta['notebook'], 19, answer).decode())


if __name__ == '__main__':
    main(sys.argv[1])
