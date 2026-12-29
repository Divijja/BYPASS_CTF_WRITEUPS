import sys, json, struct, hashlib, hmac, zlib

M = 0xFFFF


def step(op, a, b, c, i, r, m, pc):
    """Execute one instruction on logical registers; returns next pc."""
    n = pc + 1
    if op == 'MOV': r[a] = r[b]
    elif op == 'ADD': r[a] = (r[b] + r[c]) & M
    elif op == 'SUB': r[a] = (r[b] - r[c]) & M
    elif op == 'XOR': r[a] = r[b] ^ r[c]
    elif op == 'AND': r[a] = r[b] & r[c]
    elif op == 'OR': r[a] = r[b] | r[c]
    elif op == 'ROL':
        s = (r[c] + i) % 16
        v = r[b]
        r[a] = ((v << s) | (v >> (16 - s))) & M
    elif op == 'MUL': r[a] = (r[b] * r[c]) & M
    elif op == 'LOADI': r[a] = i
    elif op == 'LOAD': r[a] = m[(r[b] + i) % 16]
    elif op == 'STORE': m[(r[b] + i) % 16] = r[a]
    elif op == 'SWAP': r[a], r[b] = r[b], r[a]
    elif op == 'JNZ':
        if r[a]: n = i
    elif op == 'CMPLT': r[a] = int(r[b] < r[c])
    elif op == 'ADC': r[a] = (r[b] + r[c] + (i & 1)) & M
    elif op == 'NOT': r[a] = r[b] ^ M
    return n


def solve(path, depth=1):
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[4:8])[0]
    j = json.loads(d[8:8 + n])
    base = 8 + n
    code = d[base:base + j['bytecode_length']]
    states = []
    for mod in j['modules']:
        fps = mod['logical_register_fingerprints']
        phys = {p: fps.index(f) for p, f in mod['physical_probe']}
        cand = {}
        for cal in mod['calibrations']:
            op, a, b, c, i = cal['word']
            a, b, c = phys[a], phys[b], phys[c]
            ok = set()
            for name in j['operations']:
                r, m = list(cal['before'][0]), list(cal['before'][1])
                pc = step(name, a, b, c, i, r, m, cal['before'][2])
                if [r, m, pc] == cal['after']:
                    ok.add(name)
            cand[op] = cand.get(op, set(j['operations'])) & ok
        # each operation has one opcode per module: propagate unique answers
        for _ in range(20):
            done = {next(iter(s)) for s in cand.values() if len(s) == 1}
            for op, s in cand.items():
                if len(s) > 1:
                    cand[op] = s - done
        amb = {k: v for k, v in cand.items() if len(v) != 1}
        print('module', mod['module'], 'opcodes', len(cand), 'unresolved', amb)
        for p in mod['programs']:
            words = [struct.unpack_from('<BBBBH', code, p['offset'] + 6 * k) for k in range(p['words'])]
            r, m = list(p['initial_registers']), list(p['initial_memory'])
            pc = steps = 0
            while pc < p['words']:
                op, a, b, c, i = words[pc]
                (name,) = cand[op]
                pc = step(name, phys[a], phys[b], phys[c], i, r, m, pc)
                steps += 1
                assert steps < 10_000_000, 'no halt'
            print('  halted after', steps, 'steps, pc', pc)
            states.append([r, m, pc])

    token = hashlib.sha256(json.dumps(states, separators=(',', ':')).encode()).hexdigest()
    print('token', token)
    a = j['archive']
    ct = d[base + j['bytecode_length']:]
    print('ciphertext', len(ct), 'expected', a['bytes'])
    key = hashlib.sha256(token.encode()).digest()
    nonce = bytes.fromhex(a['nonce'])
    stream = bytearray()
    k = 0
    while len(stream) < len(ct):
        stream += hmac.new(key, nonce + struct.pack('>I', k), hashlib.sha256).digest()
        k += 1
    pt = bytes(x ^ y for x, y in zip(ct, stream))
    z = zlib.decompressobj()
    out = z.decompress(pt)
    print('inflated', len(out), 'complete', z.eof, out[:64])
    open(sys.argv[2] + '/stage%d.bin' % depth, 'wb').write(out)


solve(sys.argv[1])
