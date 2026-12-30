# Emergency Interlock: CTF writeup

Dec 27, 2026 · @Ashwin

## Challenge

Emergency Interlock (100 points, author: jasuskixd). The only file is `Emergency_Interlock.vcd`, a signal dump of about 460 KB. Flag format: `BYPASS_CTF{...}`.

A portable recorder found in the hospital basement captured the final activity of a safety interlock. The electrical lines were rewired after a fault, and some of the readings are incomplete. Patterns in the observed signals suggest the circuit was trying to preserve a message before it failed.

The file hides two layers. The waveform encodes a 90-byte token, and that token opens a chain of 21 encrypted notes stored in the same file. Notes 1 to 20 are puzzles, and note 21 is the flag.

## Step 1: decoding the signals

I started with the VCD header. It declares six signals (`clk`, `valid`, `reset`, `cal`, a 4-bit `module` and `line`), and a `$comment CONTROL4` block describes the protocol:

- Each of 10 modules is sampled on one particular clock edge. Everything seen on the other edge is ignored.
- `reset=1` opens a new word and gives the starting line level. `valid=1` with `reset=0` captures a bit.
- A word is 8 data bits plus an even parity bit.
- `line` toggles when the logical bit equals an unknown value T (0 or 1).
- The bit order is LSB-first or MSB-first, depending on the module.
- Each module sends three training words (150, 59, 208) before its nine data words.

For each module there are only four combinations of bit order and T, so I tried all of them and kept the one that reproduced the training bytes.

| Module | Clock edge | Bit order | Toggle means |
|---|---|---|---|
| 0 | falling | MSB | 1 |
| 1 | falling | LSB | 1 |
| 2 | rising | MSB | 0 |
| 3 | rising | LSB | 0 |
| 4 | rising | MSB | 1 |
| 5 | rising | LSB | 0 |
| 6 | falling | LSB | 1 |
| 7 | falling | MSB | 1 |
| 8 | rising | MSB | 0 |
| 9 | falling | MSB | 1 |

All parity checks passed. Concatenating the data bytes by module, then word order, gave the token:

```
8a86e5f0e8dbc68f67321a9c75e0a7d636cbba9e551f7ba983b4bedbac2432f2
e079937f7bf5bc6a5446e27e2cd2c9b243fa22a819703a5b2b3ac7739504d755
2f9927711cbebc9e7acd6c032737199ee082a07f9d525275b068
```

The token is one unbroken hex string; it is wrapped here for width.

The decoder:

```python
import re, json, sys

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
print(token)
```

## Step 2: unlocking the sealed notes

The VCD has a second comment, `NOTES4`, which is base64-encoded JSON. It holds a salt, a decryption rule and 21 encrypted pages. The rule is:

1. `key = SHA256(previous_answer || salt)`. For note 1 the previous answer is the token.
2. The keystream is `HMAC-SHA256(key, uint16be(n) || uint32be(counter))`, with the counter starting at 0.
3. XOR the page body with the keystream, inflate it with zlib and check its SHA-256.

```python
import base64, hashlib, hmac, zlib, struct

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

print(open_note(1, token))
```

This made the chain self-checking. A wrong answer cannot open the next note, so every successful decryption confirmed the previous solution.

## Step 3: solving the 20 puzzles

I wrote one short Python script per note. Most fell to one of three ideas: brute force over a small space, linear algebra over the right field, or random-sample fitting to reject planted errors.

| Note | Puzzle | How I solved it |
|---|---|---|
| 1 | Two faulty instruments sharing a hidden linear model | Random-sample fitting; recovered the channel permutation, gain 3 and bias -10 |
| 2 | Maze with keys, doors, switches and timed gates | Dijkstra over position, inventory, switches and time; ties broken by move string |
| 3 | Damaged Huffman transmission | Tried every missing code length and error burst; checked CRC32 |
| 4 | Reversible VM, 20 registers | Tried all 7! opcode mappings, matched export columns, ran the program backwards |
| 5 | 11-state machine with noisy traces | Backtracking with constraint propagation over 44 transitions |
| 6 | Nine-tap filter with bias | Random-sample fit of the kernel, then tried every ring rotation; checked CRC32 |
| 7 | Reversible cellular automaton, width 47 | Brute force over 256 rules and 47 rotations, then rewound 3612 steps |
| 8 | VM with scrambled, masked instructions | Recovered field order and masks by majority vote, then as in note 4 |
| 9 | 6×6 grid from noisy projections | Least squares on random subsets plus row and column totals, then rounding |
| 10 | 13×13 image with missing cells | Gaussian elimination over GF(2) |
| 11 | Hidden 8-bit permutation | Fitted each output bit as a degree-2 Boolean polynomial |
| 12 | Rational function over GF(65537) | Linearised it and used random-sample fitting against 12 bad points |
| 13 | Affine register updates | Fitted each letter's operation from pairs of probes, then reversed the program |
| 14 | Bit permutation plus a hidden parity | XORed two output bits to cancel the parity, then solved for its mask |
| 15 | Second masked VM, four-byte instructions | Majority vote for the packing, then tried all 24 opcode mappings |
| 16 | Sparse polynomial over GF(257) | Random-sample fit of all 29 possible terms |
| 17 | Chained six-channel affine encoder, GF(31) | Recovered the channel order, fitted each channel, undid the chaining |
| 18 | Order-11 linear recurrence | Fitted from each trace's first predicted value, verified on all 70 traces |
| 19 | Dual-tone audio | Learned the 32 tone pairs from the training WAV, then searched timing offsets |
| 20 | Affine operations over GF(65537) | Fitted each letter and inverted the program; the answer was 34039 |

### The solver I reused

Notes 12, 16, 17 and 18 all need a linear solve modulo a prime. I picked random subsets of equations, solved them, and kept the solution that left no more errors than the note allowed.

```python
def solve(M, p):
    n = len(M)                      # M is an n x (n+1) augmented matrix
    for c in range(n):
        r = next((r for r in range(c, n) if M[r][c]), None)
        if r is None:
            return None             # singular sample, draw again
        M[c], M[r] = M[r], M[c]
        iv = pow(M[c][c], -1, p)
        M[c] = [v * iv % p for v in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [(a - f * b) % p for a, b in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]
```

## Where it was not straightforward

- **Note 1:** instrument A holds two consistent models, and the larger one is the decoy. The model with 23 rows, not 25, is the one that also explains instrument B.
- **Note 5:** my first search trusted every second output that was not contradicted by a repeat, and found no solution. Treating all second outputs as unreliable gave exactly one.
- **Note 19:** the training file has 624 samples per symbol against a nominal 640, so every frequency had to be divided by 0.975. The message used symbols of 624 and 702 samples in alternation. The sync word `Z6XUGR` and the CRC confirmed the timing.

## Flag

Note 21 is plain text:

```
BYPASS_CTF{0n3_m0r3_h34r78347}
```

The lesson I took from it: read every comment in a file before analysing the data. The waveform looked like the whole challenge, but it only produced the first key.
