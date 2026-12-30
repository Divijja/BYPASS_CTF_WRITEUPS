# Firefly Infected Trials: writeup

**Author of challenge:** jasuskixd
**Points:** 150
**Flag:** `BYPASS_CTF{7h3_1mp05518l3_m4ch1n3_dr34m3d}`

## Overview

I was given one file, `Firefly_Infected_Trials.json`. The description says each experiment's outcome is needed to understand the next, and that is literal: the answer to one puzzle is the decryption key for the following one.

The file holds:

| Key | Contents |
| --- | --- |
| `first_experiment` | The only puzzle in plaintext |
| `register` | How the sealed pages are encrypted |
| `sealed_experiments` | 33 encrypted pages |
| `sealed_archive` | An encrypted, compressed blob with its own descriptor |

The full path was:

1. 33 puzzles (1 open, 32 sealed), ending in a token
2. The token opens the archive, which is a second set of challenges
3. A linear system gives a "dispatch" string
4. 19 records of two puzzles each
5. The 20th record is the flag

## Stage 1: the sealed pages

### Encryption

From the `register` block:

- `key = SHA256(canonical JSON of the previous result)`, using compact separators, ASCII only, no trailing newline
- `stream = SHA3-256(key || nonce || counter_u32be)`, with the counter starting at 0
- `plaintext = ciphertext XOR stream`
- Each page carries `SHA256(plaintext)`

The digest matters. It tells me immediately whether an answer is exactly right, including its format.

```python
def canon(r):
    return json.dumps(r, separators=(',', ':'), ensure_ascii=True).encode()

def dec(page, result):
    key = hashlib.sha256(canon(result)).digest()
    ct, nonce = bytes.fromhex(page['ciphertext']), bytes.fromhex(page['nonce'])
    stream = b''.join(hashlib.sha3_256(key + nonce + c.to_bytes(4, 'big')).digest()
                      for c in range(len(ct) // 32 + 1))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    return pt if hashlib.sha256(pt).hexdigest() == page['digest'] else None
```

### First experiment

17 unknown gates, 9 primary inputs, 155 trace rows. 13 rows each contain one false internal bit. Because the noise is so small, I tried all six gate types on each node and kept the one with the fewest mismatches.

```python
F = {'AND': lambda a,b: a&b, 'OR': lambda a,b: a|b, 'XOR': lambda a,b: a^b,
     'NAND': lambda a,b: 1-(a&b), 'NOR': lambda a,b: 1-(a|b), 'XNOR': lambda a,b: 1-(a^b)}

result = [min(F, key=lambda n: sum(F[n](t[a], t[b]) != t[9+i] for t in trace))
          for i, (a, b) in enumerate(wires)]
```

### The other 32 puzzles

| Pages | Topic | Method |
| --- | --- | --- |
| L02, L03, L05, L10, L11 | Unknown gates, wiring or multiplexers | Exhaustive search per node, or over all labelings (L03) |
| L04 | Nine reversible gates in unknown order | All 9! orders against the calibrations, then run backwards |
| L06, L26 | Decision diagram, sensitivity | Direct computation on the truth table |
| L07, L15, L30 | Probabilities and model counting | Enumerate all assignments |
| L08 | Minimal sum of products | Prime implicants, then smallest exact cover |
| L09 | Clause satisfaction | Unit propagation with backtracking |
| L12 | Comparator network | Undo the swaps in reverse order |
| L13 | GF(2) polynomial multiplication | Multiply by the kernel's inverse |
| L14, L29 | Fixed points and orbits | Iterate |
| L16 | Gate delays | Event-driven simulation |
| L17, L18 | Noisy linear and parity fits | Random-sample consensus, brute force |
| L19, L20, L32 | Small optimizations | Enumerate all bitmasks |
| L21 | Walsh spectrum | Inverse Walsh transform |
| L22 | Shift register | Read the start state from the output, try all 512 feedback masks |
| L23, L24, L25, L27, L28, L31, L33 | Fault masks, cycles, automata, matching, counting | Direct simulation or BFS |

The last sealed page is not a puzzle. It is the archive token:

```
29f14f58e2172cf056fd421ac309230a2667ddba48e239d087505d3788d1dbbd
```

## Stage 2: the archive

### Opening it

- `key = SHA256(token)`
- `stream = HMAC-SHA256(key, nonce || counter_u32be)`
- XOR, then zlib inflate

The result is 245,156 bytes and matches the SHA-256 in the descriptor. There is no flag in it, only a "second set" with `mask_rows`, `observations` and 20 encrypted entries.

### The dispatch

Each observation is `[row, parity]`, meaning `parity(mask[row] & X) = parity` for an unknown 64-bit block `X`. I solved each of the 8 blocks by Gaussian elimination over GF(2), joined them little-endian and trimmed to 57 bytes. The CRC32 matched.

```
DISPATCH-5046693F11014701A87C8C3F8CB592D3EEE7A8B38E13A2AA
```

### The record chain

For record `i`:

```python
stream = hashlib.shake_256(b'IL' + i.to_bytes(4, 'big') + previous.encode()).digest(len(ct))
record = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
```

`previous` is the dispatch for record 1. After that it is **every** answer from the previous record, joined with `\n`.

This caught me out. I first solved only the Reversible Loom and record 2 would not open. Record 1 had a second case, Unwritten Parities, and the key needs both answers.

| # | Puzzles | Method |
| --- | --- | --- |
| 1 | Reversible cellular automaton; damaged image | Try 256 rules and 47 rotations; GF(2) elimination |
| 2 | Two mixed polynomials; hidden-state decoding | Berlekamp-Welch on the sum and product, then a polynomial square root; Viterbi |
| 3 | Scrambled VM; predicate VM | Try all opcode mappings, then run the program backwards |
| 4 | 24×24 nonogram; permutation powers | Line-by-line DP with backtracking; lookup |
| 5 | Subset selection; 11-site placement | Meet in the middle; branch and bound |
| 6 | Bin packing with conflicts; 16-bit VM | Backtracking; opcode search |
| 7 | Residue reconstruction; byte-packed VM | Drop 5 of 24 channels and apply CRT; recover field order and masks, then opcodes |
| 8 | Hidden network; seating order | Sampled least squares per vertex; backtracking |
| 9 | Postfix operators; sum cages | 720 mappings; constraint propagation |
| 10 | Scrambled instruction format; Hamming code | Opcode search; recover the bit permutation and polarity, then try plane orders against the CRC |
| 11 | Sparse quadratic over F257; weighted grammar | Sampled Gaussian elimination; CYK-style DP |
| 12 | Triangular bit function; graph coloring | Solve bit by bit; branch and bound |
| 13 | Stable matching; damaged projections | All 9! matchings; sampled solving with 7 bad readings |
| 14 | Mealy machine inversion; noisy affine map | Table lookup; consensus per output bit |
| 15 | Polyomino exact cover; two-sensor model | Backtracking; sample exact fits from sensor A and check them against sensor B |
| 16 | Affine letter ciphers; integer lifts | Invert each step in reverse |
| 17 | Parity-coupled permutation; subset sum | Recover the permutation from output-bit differences; meet in the middle |
| 18 | Polygon triangulation; balanced cut | Interval DP; enumerate partitions |
| 19 | Degree-2 S-box; bit permutation | Fit each output bit's ANF; majority vote per bit |

In seating (record 8), the `before` clues all carry `value: 0`. The value is a placeholder and the clue still means "a is earlier than b". Reading it as a negation also gives a unique solution, but the next record stays locked.

### The flag

Decrypting entry 20 with the two answers from record 19 gives plain text instead of another puzzle:

```
BYPASS_CTF{7h3_1mp05518l3_m4ch1n3_dr34m3d}
```

## Takeaways

- Check whether there is a verifier before solving anything. Here, the digests and zlib failures caught every wrong or badly formatted answer.
- Most of the "noisy data" puzzles fall to two tricks: majority vote when the search space is small, and solving random samples when it is large.
- Read the whole record. One missed case looks exactly like a wrong answer.
