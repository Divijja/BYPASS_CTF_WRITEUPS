#!/usr/bin/env python3
"""The Last Witness - full solve.   Usage: python solve.py The_Last_Witness.zip"""
import bisect, csv, hashlib, io, itertools, struct, sys, zipfile

Z = zipfile.ZipFile(sys.argv[1])


# ---------------------------------------------------------------- 1. ROM
def descramble():
    raw = Z.read('reader.bin')
    probes = [(int(r['address_hex'], 16), int(r['byte_hex'], 16))
              for r in csv.DictReader(io.StringIO(Z.read('code-probe.csv').decode()))]
    A = {0: 3, 2: 0, 4: 4, 5: 11, 6: 6, 8: 5, 9: 9, 10: 12, 11: 7}   # continuity.csv
    D = {1: 2, 6: 5}
    ua = [i for i in range(15) if i not in A]
    ra = [i for i in range(15) if i not in A.values()]
    ud = [i for i in range(8) if i not in D]
    rd = [i for i in range(8) if i not in D.values()]
    phys = lambda m, a: sum(((a >> i) & 1) << m[i] for i in range(15))
    found = []
    for p in itertools.permutations(ra):
        m = {**A, **dict(zip(ua, p))}
        pairs = [(raw[phys(m, a)], b) for a, b in probes]
        if not all((v >> D[i]) & 1 == (b >> i) & 1 for i in D for v, b in pairs):
            continue
        cand = [[j for j in rd if all((v >> j) & 1 == (b >> i) & 1 for v, b in pairs)] for i in ud]
        for q in itertools.product(*cand):
            if len(set(q)) == len(q):
                found.append((m, {**D, **dict(zip(ud, q))}))
    assert len({tuple(sorted(d.items())) for _, d in found}) == 1   # data lines are unique
    # A12-A14 stay ambiguous on the probes. The code settles it: the recorder's
    # slot table (0x16A0) must start with 06, the commit offset the reader polls,
    # and the reader's frame tables (0x2000) must give a consistent system.
    m, d = next((m, d) for m, d in found if (m[12], m[13], m[14]) == (13, 10, 14))
    rom = bytes(sum(((raw[phys(m, a)] >> d[i]) & 1) << i for i in range(8)) for a in range(32768))
    assert rom[:3] == b'\x02\x01\x00' and rom[0x16a0] == 0x06
    return rom


# ---------------------------------------------------------------- 2. captures
def load_vcd(name):
    ids, ev, t = {}, {}, 0
    for line in Z.read(name).decode().split('\n'):
        line = line.strip()
        if line.startswith('$var'):
            x = line.split()
            ids[x[3]] = x[4]
            ev[x[4]] = []
        elif line.startswith('#'):
            t = int(line[1:])
        elif line[:1] in ('0', '1') and line[1:] in ids:
            ev[ids[line[1:]]].append((t, int(line[0])))
    return ev


def invert(e):
    return [(t, v ^ 1) for t, v in e]


def i2c(scl, sda):
    events = sorted([(t, 0, v) for t, v in scl] + [(t, 1, v) for t, v in sda])
    c = d = 1
    bits, out = None, []
    for _, line, v in events:
        if line == 0:
            if v and not c and bits is not None:
                bits.append(d)
            c = v
        else:
            if c and v != d:                        # START or STOP
                if v:
                    bits = None
                else:
                    bits = []
                    out.append([])
            d = v
        if bits is not None and len(bits) == 9:     # 8 data bits + ACK
            out[-1].append(int(''.join(map(str, bits[:8])), 2))
            bits.clear()
    return out


def uart(e):
    """9-bit UART. The bit period drifts, so re-estimate it from every edge."""
    ts, vs = [t for t, _ in e], [v for _, v in e]
    first = sorted(ts[k + 1] - ts[k] for k in range(1, 40))[:8]
    period = sum(first) / len(first)
    out, i = [], 1
    while i < len(e):
        if vs[i] != 0:
            i += 1
            continue
        start, bits, j, p = ts[i], [], i, period
        while len(bits) < 11:
            dur = ts[j + 1] - ts[j] if j + 1 < len(e) else 10 ** 9
            n = max(1, int(dur / p + .5))
            if len(bits) + n >= 11:
                bits += [vs[j]] * (11 - len(bits))
                break
            bits += [vs[j]] * n
            p = .8 * p + .2 * dur / n
            j += 1
        if bits[0] == 0 and bits[10] == 1:
            out.append((sum(bits[1 + k] << k for k in range(8)), bits[9]))
            period = p
        i = j + 1
    return out


def crc16(data):
    r = 0xffff
    for x in data:
        r ^= x << 8
        for _ in range(8):
            r = ((r << 1) ^ (0x1021 if r & 0x8000 else 0)) & 0xffff
    return r


def capture(name, scl, sda, tx):
    ev = load_vcd(name)
    data = ev[sda]
    if data[0][1] == 0:                 # this probe is inverted (idle must be high)
        data = invert(data)
    transfers = i2c(ev[scl], data)
    matrix = [t[1] for t in transfers if t[0] == 0x43]      # 8 key-matrix reads
    frames = []
    for byte, ninth in uart(invert(ev[tx])):                # LINE_TX is inverted
        if ninth:
            frames.append([byte])       # 9th bit set = sync byte 0xB7
        elif frames:
            frames[-1].append(byte)
    good = [bytes(f[1:14]) for f in frames
            if len(f) == 16 and f[0] == 0xb7 and crc16(f[1:14]) == f[14] | f[15] << 8]
    print(f'{name}: matrix {bytes(matrix).hex()}, {len(good)} CRC-valid frames')
    return matrix, good


# ---------------------------------------------------------------- 3. linear system
class GF2:
    def __init__(self):
        self.piv = {}

    def reduce(self, mask, val):
        while mask:
            h = mask.bit_length() - 1
            if h not in self.piv:
                break
            m, v = self.piv[h]
            mask ^= m
            val ^= v
        return mask, val

    def add_all(self, equations):
        """Add a group of equations only if the whole group is consistent."""
        saved = dict(self.piv)
        for mask, val in equations:
            mask, val = self.reduce(mask, val)
            if mask:
                self.piv[mask.bit_length() - 1] = (mask, val)
            elif val:
                self.piv = saved
                return False
        return True


def bit(addr, b):
    return 1 << (addr * 8 + b)


ROM = descramble()
word = lambda p: ROM[p] | ROM[p + 1] << 8
PAIRS = [(word(0x2200 + 4 * k) - 0x3000, word(0x2202 + 4 * k) - 0x3000) for k in range(6)]


def frame_equations(mode, matrix, f):
    dead = [word(0x2240 + 6 * mode + 2 * k) - 0x3000 for k in range(3)]

    def cell(a):                                    # routine at 0x0B00
        if a in dead:
            return [0] * 8
        for x, y in PAIRS:
            if a in (x, y):                         # x XOR rl(y)
                return [bit(x, b) ^ bit(y, (b - 1) % 8) for b in range(8)]
        return [bit(a, b) for b in range(8)]

    idx, p, out = f[1], 0x2000 + 0x90 * mode, []
    for k in range(8):
        eq = [0] * 8
        for _ in range(3):
            mul, add, i, j, off, rot = ROM[p:p + 6]
            p += 6
            m = matrix[j]
            x = (((m << 4 | m >> 4) & 255) + (((mul * idx + add) & 255) ^ matrix[i])) & 127
            c = cell(x * 8 + off)
            eq = [eq[b] ^ c[(b - rot - idx) % 8] for b in range(8)]
        out += [(eq[b], (f[3 + k] >> b) & 1) for b in range(8)]
    return out


caps = [capture('scope-1.vcd', scl='ch1', sda='ch2', tx='ch0'),     # mode 0
        capture('scope-2.vcd', scl='ch2', sda='ch0', tx='ch1')]     # mode 1

system, clashes = GF2(), []
for mode, (matrix, good) in enumerate(caps):
    by_index = {}
    for f in good:
        if f[0] == (0x73, 0xb6)[mode]:
            by_index.setdefault(f[1], []).append(f)
    for copies in by_index.values():
        if len(copies) == 1:        # unambiguous frames first: must all agree
            assert system.add_all(frame_equations(mode, matrix, copies[0]))
        else:
            clashes.append((mode, matrix, copies))
for mode, matrix, copies in clashes:            # then keep the copy that fits
    fits = [system.add_all(frame_equations(mode, matrix, f)) for f in copies]
    assert sum(fits) == 1
print(f'{len(clashes)} duplicated frame numbers resolved, rank {len(system.piv)}/8192')

# ---------------------------------------------------------------- 4. record format
OFF = list(ROM[0x16a0:0x16b0])          # OFF[0] = commit marker, OFF[k] = byte 30h+k
header = [f for f in caps[0][1] if f[0] == 0x4a][0]
committed = [header[3 + s // 8] >> (7 - s % 8) & 1 for s in range(64)]
inv29 = pow(29, -1, 64)


def known(addr, value, bits=8):
    assert system.add_all([(bit(addr, b), value >> b & 1) for b in range(bits)])


for s in range(64):
    if committed[s]:
        seq6 = (s - 19) * inv29 & 63            # slot = (29*seq + 19) mod 64
        known(16 * s + OFF[0], 0x5c)
        known(16 * s + OFF[1], seq6, 6)
        known(16 * s + OFF[3], (seq6 & 7) or 0x80)


def solved(addr, rl_partner=None):
    """Value of one byte (or of x ^ rl(y)), or None if not determined."""
    value = 0
    for b in range(8):
        mask = bit(addr, b)
        if rl_partner is not None:
            mask ^= bit(rl_partner, (b - 1) % 8)
        mask, v = system.reduce(mask, 0)
        if mask:
            return None
        value |= v << b
    return value


ram = [solved(a) for a in range(1024)]

# ---------------------------------------------------------------- 5. decrypt
SBOX = ROM[0x1700:0x1800]
ISBOX = {v: i for i, v in enumerate(SBOX)}
rl = lambda x: (x << 1 | x >> 7) & 255


def crc8(data):
    r = 0xa5
    for x in data:
        r ^= x
        for _ in range(8):
            r = ((r << 1) ^ 7 if r & 0x80 else r << 1) & 0xff
    return r


def record(slot, mem):
    return {0x30 + k: mem[16 * slot + OFF[k]] for k in range(1, 16)}


def decrypt(r, prev):
    out = []
    for ch in range(4):
        tweak, lo, hi = 0x11 * ch, r[0x34 + 2 * ch], r[0x35 + 2 * ch]
        dlo = (ISBOX[lo] - r[0x31] - tweak) & 255
        carry = (((dlo + r[0x31]) & 255) + tweak) >> 8
        dhi = ((ISBOX[hi] - tweak - carry) & 255) ^ lo ^ r[0x32]
        out.append((prev[ch] + (dhi << 8 | dlo)) & 0xffff)
    return out


def crc_ok(r, samples):                 # the CRC covers the PLAINTEXT samples
    data = [r[0x31], r[0x32], r[0x33]]
    for v in samples:
        data += [v & 255, v >> 8]
    return crc8(data + [r[0x3c], r[0x3d], r[0x3f]]) == r[0x3e]


latest = {}
for s in range(64):
    r = record(s, ram)
    if committed[s] and r[0x3f] == 0:                   # latest generation
        latest[r[0x31] | r[0x32] << 8] = (s, r)
groups = sorted({q & ~7 for q in latest if all((q & ~7) + i in latest for i in range(8))},
                key=lambda g: (g - 0x8000) & 0xffff)    # chronological across the wrap
print('complete groups:', [f'{g:04X}' for g in groups])

candidates = {}     # sequence -> [(memory, samples, record)]
for g in groups:
    prev = [0] * 4                                      # delta chain restarts per group
    for q in range(g, g + 8):
        slot, r = latest[q]
        if None not in r.values():
            prev = decrypt(r, prev)
            assert crc_ok(r, prev), f'CRC fail at {q:04X}'
            continue
        assert q == g + 7                               # only ever the last record
        pairs = [(x, y, solved(x, y)) for x, y in PAIRS if x // 16 == slot]
        candidates[q] = []
        for values in itertools.product(range(256), repeat=len(pairs)):
            mem = list(ram)
            for (x, y, c), v in zip(pairs, values):
                mem[y], mem[x] = v, c ^ rl(v)
            trial = record(slot, mem)
            samples = decrypt(trial, prev)
            if crc_ok(trial, samples):
                candidates[q].append((mem, samples, trial))
        print(f'record {q:04X}: {len(candidates[q])} candidates pass CRC-8')


# ---------------------------------------------------------------- 6. header check value
def add16(k, i, j, carry):
    low = k[i] + k[j] + carry
    high = k[i + 1] + k[j + 1] + (low >> 8)
    return low & 255, high & 255, high >> 8


def check_value(k):                                     # routine at 0x0C00
    out = []
    for first, second in (((0, 6), (2, 4)), ((4, 10), (6, 8)), ((8, 2), (10, 0))):
        lo, hi, c1 = add16(k, *first, 0)
        out.append(rl(hi) ^ lo)
        lo, hi, c2 = add16(k, *second, c1)
        out.append((((lo ^ hi) & 15) + (c2 << 5) + (c1 << 4)) & 255)
    return bytes(out)


target = [f for f in caps[0][1] if f[0] == 0xd2][0][3:9]
cells = [word(0x2200 + 2 * k) - 0x3000 for k in range(12)]
order = sorted(candidates, key=lambda q: (q - 0x8000) & 0xffff)    # FFFF, 0007, 000F
owner = {next(a for a in cells if a // 16 == latest[q][0]) // 16: n for n, q in enumerate(order)}


def read_cells(choice):
    return [choice[owner[a // 16]][0][a] if owner[a // 16] < len(choice) else 0 for a in cells]


# the first two check bytes depend only on the first two records
partial = [(a, b) for a in candidates[order[0]] for b in candidates[order[1]]
           if check_value(read_cells((a, b)))[:2] == target[:2]]
solutions = [(a, b, c) for a, b in partial for c in candidates[order[2]]
             if check_value(read_cells((a, b, c))) == target]
assert len(solutions) == 1
recovered = dict(zip(order, solutions[0]))

# ---------------------------------------------------------------- 7. flag
stream = b''
for g in groups:
    prev = [0] * 4
    for q in range(g, g + 8):
        if q in recovered:
            _, prev, r = recovered[q]
        else:
            r = latest[q][1]
            prev = decrypt(r, prev)
        t1 = r[0x3c] | r[0x3d] << 8
        stream += struct.pack('<6H', q, *prev, t1)
print(f'{len(stream)} bytes')
print('BYPASS_CTF{%s}' % hashlib.sha256(stream).hexdigest())
