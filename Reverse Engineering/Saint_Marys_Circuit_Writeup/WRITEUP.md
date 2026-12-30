# Saint Mary's Circuit (150) writeup

- **Author:** jasuskixd
- **File:** `Saint_Marys_Circuit.vcd`
- **Flag:** `BYPASS_CTF{7h3_pul53_r3fu53d_70_d13}`

## Overview

The challenge is one VCD (logic analyzer) file, nested like this:

1. An outer trace with 16 scrambled modules, which gives the key to an encrypted archive.
2. The archive, a second VCD holding a start token and 21 encrypted records.
3. A chain where the answers to record *n* are the key to record *n+1*. Record 21 is the flag.

To reproduce everything (Python 3 and numpy, about 15 seconds):

```
pip install numpy
python solve.py
```

## Stage 1: the outer trace (`scripts/stage1_outer_trace.py`)

The header declares `clk`, `valid`, `cal`, `module` (5 bits), `index` (8 bits) and `bus` (12 bits). Most of the file is two comments: `CONFIG9`, JSON describing the capture format with training words per module, and `SEALED9`, a base64 ciphertext.

For each module:

1. Sample the bus on that module's active edge, keeping samples with `valid=1` and a matching module number.
2. Recover the wiring from the `cal=1` samples. Training word `0` gives the XOR mask and each one-hot word gives one bit position. The other training words confirm it.
3. Order the data by converting the index from Gray code and computing `(seq - start) % 256`.
4. Correct single-bit errors with Hamming(12,8). The syndrome is the position of the bad bit.
5. Undo the chaining, since each byte was XORed with the previous original byte.

The 192 recovered bytes, as lowercase hex, are the token:

```python
key = hashlib.sha256(token.encode()).digest()
stream = b''.join(
    hmac.new(key, nonce + c.to_bytes(4, 'big'), hashlib.sha256).digest()
    for c in range(len(ct) // 32 + 1))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
```

The output is 2,621,185 bytes and its SHA-256 matches the one in `CONFIG9`.

## Stage 2: the inner trace (`scripts/stage2_inner_trace.py`)

The decrypted file is another VCD. Its `CONTROL` comment describes three modes, sampled on the rising clock edge:

| Mode | Contents |
|---|---|
| 0 | Known byte and its scrambled bus byte, for calibration |
| 1 | The start token, sent over the scrambled bus |
| 2 | The encrypted records, as 256-bit words |

The bus is a fixed bit permutation plus XOR, with 11 faulty calibration bits. For each logical bit, take the physical bit and polarity with the fewest mismatches. The total is exactly 11. Mode 1 then decodes, with a matching CRC32, to:

```
DISPATCH-23C8802C1B0D8781FA036B3E47C39487102BAC16EC44EFC9
```

Mode 2 splits into 21 length-prefixed records, each opened with:

```python
def open_record(k, prev):
    r = recs[k - 1]
    s = hashlib.shake_256(b'QC' + struct.pack('>I', k) + prev.encode()).digest(len(r))
    return zlib.decompress(bytes(a ^ b for a, b in zip(r, s)))
```

`prev` is the token for record 1, then the previous record's answers joined by newlines. A wrong answer makes zlib fail, so the chain checks itself.

## Stage 3: the record chain (`scripts/record01.py` to `record20.py`)

Records 1-20 contain two puzzles each. The recovered answers are in `answers/`.

| # | Puzzles | Approach |
|---|---|---|
| 1 | Postfix calculator; nine-tap filter | Try all 720 operator maps; RANSAC, then try each rotation against the CRC |
| 2 | Scrambled register VM; Mealy machine | Try all 5040 opcode maps while narrowing the register permutation; direct inversion |
| 3 | 16-bit VM; noisy affine map over GF(2) | Opcode brute force; Walsh-Hadamard transform per output bit |
| 4 | Parity-coupled permutation; modulus-predicate VM | XOR output pairs to cancel the shared parity; brute force and reverse |
| 5 | Permuted Hamming(7,4); hidden-state decoder | Majority vote; Viterbi with lexicographic tie-breaking |
| 6 | Integer lifts; affine map over F257 | Run backwards; RANSAC |
| 7 | Feedback cipher mod 251; affine cell updates | Search multiplier and period; fit from pairs |
| 8 | Reversible cellular automaton; six-channel matrix mod 31 | Try all 256 rules, then rewind; RANSAC |
| 9 | Masked parity rows; packed instruction bus | Recover permutation and mask; brute-force opcodes |
| 10 | Huffman with missing lengths and bit bursts; linear state update | Search lengths and bursts against the CRC; fit from pairs |
| 11 | Rational function with bad points; order-11 recurrence | RANSAC for both |
| 12 | Convolutional code; pendulum with shifted clock | Fit masks, then Viterbi; simulate backwards from the final state |
| 13 | Circular convolution mod 257; 32-bit permutation | Solve circulant systems; minimum-error matching |
| 14 | Maze with keys, switches and timed gates; missing image cells | Dijkstra plus latest-arrival pass for tie-breaking; GF(2) elimination |
| 15 | Grid from projections; two mixed polynomials | RANSAC; interpolate sum and product, then split |
| 16 | Quadratic Boolean permutation; affine letters | Fit algebraic normal form by random elimination; fit from pairs |
| 17 | Affine map over GF(2^8); phase mesh with 260 bad edges | RANSAC; majority vote over triangles |
| 18 | Carry cipher mod 257; dual-tone WAV | Brute-force parameters; tone energy plus timing search |
| 19 | Hidden graph; Mealy machine from noisy traces | RANSAC per vertex; voting plus local search |
| 20 | Unknown prime with two mixed polynomials; packed VM | Search primes in range; brute-force opcodes and reverse 3200 instructions |

Three ideas covered most of these:

- **RANSAC over finite fields.** Many puzzles are linear systems with a stated number of bad samples. Solve random minimal subsets until the mismatch count is at or below that number.
- **Brute-forcing opcode maps.** Seven opcodes give only 5040 mappings, and wrong ones fail within a few traces. Every VM operation is reversible, so the program can then run backwards from its final state.
- **Splitting unordered pairs.** For two unlabelled polynomials f and g, f+g and fg don't depend on order. Interpolate both, then take the polynomial square root of (f+g)^2 - 4fg to get f-g, which gives f and g.

### Details that are easy to get wrong

- **Record 8:** the export rotation is a left rotation of the *integer*, so the answer is 35, not 12.
- **Record 18:** the clock factor is 0.975 (624 real samples per symbol against 640 nominal). It affects the tone frequencies too: the true tones sit at nominal / 0.975.
- **Record 19:** the hashed transition table needs full state names (`Q00`), not plain numbers.

## Flag

The answers to record 20 open record 21, which is raw text:

```
BYPASS_CTF{7h3_pul53_r3fu53d_70_d13}
```
