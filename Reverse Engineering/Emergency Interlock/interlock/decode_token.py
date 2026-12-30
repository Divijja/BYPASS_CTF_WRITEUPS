import re, json, base64, hashlib, hmac, zlib, struct, sys

vcd = open(sys.argv[1]).read()
ctl = json.loads(re.search(r'\$comment CONTROL4 (.*?) \$end', vcd, re.S).group(1))
edge = {m['module']: m['sampling_edge'] for m in ctl['modules']}
names = {'!':'clk', '"':'valid', '#':'reset', '$':'cal', '%':'module', '&':'line'}

# Rebuild the signal state at every timestamp, keep the clock edges
state, samples, prev = {}, [], None
for block in re.split(r'^#\d+\s*$', vcd, flags=re.M)[1:]:
    for ln in block.split():
        if ln[0] == 'b': bus = ln[1:]
        elif ln[0] in '01': state[names[ln[1:]]] = ln[0]
        else: state['module'] = bus
    if prev is not None and state['clk'] != prev:
        samples.append(dict(state))
    prev = state['clk']

words = {m: [] for m in edge}
for s in samples:
    m = int(s['module'], 2)
    if s['clk'] != ('1' if edge[m] == 'rising' else '0'): continue
    if s['reset'] == '1':
        words[m].append({'start': s['line'], 'cal': s['cal'], 'bits': []})
    elif s['valid'] == '1' and words[m]:
        words[m][-1]['bits'].append(s['line'])

def decode(w, order, t):
    last, bits = w['start'], []
    for x in w['bits']:
        bits.append(t if x != last else 1 - t)
        last = x
    data = bits[:8] if order == 'lsb' else bits[:8][::-1]
    return sum(b << i for i, b in enumerate(data)), sum(bits) % 2 == 0

token = b''
for m in sorted(edge):
    train = [w for w in words[m] if w['cal'] == '1']
    for order, t in [(o, t) for o in ('lsb', 'msb') for t in (0, 1)]:
        if [decode(w, order, t)[0] for w in train] == [150, 59, 208]:
            data = [decode(w, order, t) for w in words[m] if w['cal'] == '0']
            assert all(ok for _, ok in data)
            token += bytes(v for v, _ in data)
            break
token = token.hex()
print(len(token) // 2, token)

notes = json.loads(base64.b64decode(re.search(r'\$comment NOTES4 (\S+) \$end', vcd).group(1)))

def open_note(n, previous_answer):
    page = notes['pages'][n - 1]
    key = hashlib.sha256(previous_answer.encode() + bytes.fromhex(notes['salt'])).digest()
    body = base64.b64decode(page['body'])
    stream, counter = b'', 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack('>HI', n, counter), hashlib.sha256).digest()
        counter += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    assert hashlib.sha256(plain).hexdigest() == page['sha256']
    return plain.decode()

print(open_note(1, token)[:80])
