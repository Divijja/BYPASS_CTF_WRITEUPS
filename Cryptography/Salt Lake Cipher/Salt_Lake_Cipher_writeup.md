# Salt Lake Cipher (150 pts): Writeup

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_7ru7h_5urv1v35_7h3_f1r3}`

## Overview

The challenge is a single JSON "laboratory notebook". It turns out to be three chains nested inside each other:

1. 44 maths experiments, where each answer decrypts the next one
2. a sealed archive holding a simulated instrument, "FC9"
3. 19 encrypted folios, where each folio's answers decrypt the next

Every step is gated by the previous one, so nothing can be skipped. The good part is that a wrong answer shows up immediately.

## Stage 1: the 44 experiments

Only experiment A01 is in plaintext. The `register` block describes how to open the rest:

- `key = SHA256(canonical JSON of the previous answer)` (compact separators, `ensure_ascii=True`)
- `stream = HMAC-SHA256(key, nonce || counter_u32be)`
- `plaintext = ciphertext XOR stream`, checked against a SHA-256 digest

I wrote that as a small harness first, so every solver only had to produce an answer:

```python
def canon(x):
    return json.dumps(x, separators=(',', ':'), ensure_ascii=True).encode()

def page(n, prev):
    e = [e for e in D['sealed_experiments'] if e['number'] == n][0]
    key = hashlib.sha256(canon(prev)).digest()
    c, nonce = bytes.fromhex(e['ciphertext']), bytes.fromhex(e['nonce'])
    s = b''.join(hmac.new(key, nonce + i.to_bytes(4, 'big'), hashlib.sha256).digest()
                 for i in range(len(c)//32 + 1))
    p = bytes(a ^ b for a, b in zip(c, s))
    assert hashlib.sha256(p).hexdigest() == e['digest'], 'wrong previous answer'
    return p.decode()
```

Most experiments are finite-field algebra, many with deliberately false rows. Two tools covered the noisy ones:

- **Berlekamp-Welch** for polynomials with wrong evaluations. To fit degree `d` with up to `e` errors, solve `Q(x) = y·E(x)` with `E` monic of degree `e`, then `f = Q/E`.
- **Random sampling** for everything else: solve from a minimal subset of rows and keep the solution that agrees with enough of the others.

| # | Puzzle | Method |
|---|--------|--------|
| 1 | Common conjugator | `SA = BS` is linear in `S`; try every 5-of-7 subset |
| 2 | Common relabeling | Guess `S[0]`, propagate through the permutations |
| 3 | Composed polynomial | Berlekamp-Welch, then decompose `g∘h` from the top coefficients |
| 4 | Damaged Hermite tape | Brute force the 10 good rows out of 13 (values and derivatives) |
| 5 | Spectral register | Newton's identities, then find the roots |
| 6 | Signed residue register | Modular square roots, all sign choices, CRT |
| 7 | Cyclic field witness | Discrete log |
| 8 | Noncommuting register | `AX − XB = C` as a linear system |
| 9 | Projective iteration | Fit the Möbius map, raise its matrix to the power |
| 10 | Curve witness | Table of all `kG` for `k < 16000` |
| 11 | Common monic factor | Polynomial GCD |
| 12 | Common subspace | Null space of `[Lᵀ \| −Rᵀ]`, then RREF |
| 13 | Rank-one perturbation | `det(M+X) = det M + tr(adj(M)·X)`, linear in `X` |
| 14 | Quadratic extension table | Solve in `F257[w]`, split into two `F257` equations each |
| 15 | Quotient-ring parcel | Multiplication by `A` as a 17×17 matrix |
| 16 | Rational derivative tape | Linearise `yQ = P` and `y'Q + yQ' = P'`, sample rows |
| 17 | Projective plane calibration | 4-point homography with inlier counting |
| 18 | Formal inverse | Fix one coefficient of the series at a time |
| 19 | Specified matrix root | Lagrange interpolation on the eigenvalues |
| 20 | Anonymous sum multiset | Peel off the smallest remaining pair sum |
| 21 | Opposed matrix action | Stack `AXB = U` and `BXA = V` |
| 22 | Intersecting cyclic witnesses | Discrete logs, then CRT |
| 23 | Irreducible factor register | Trial-divide by every irreducible quadratic |
| 24 | Coupled polynomial | Interpolate `A`, decode `B+kA`, use the anchor to get `k` |
| 25 | Triplet symmetric sampler | Decode `e1, e2, e3`, take cubic roots per `x`, match branches |
| 26 | Translated coefficients | Try every shift `s` |
| 27 | Divisor residue | Common roots of `F` and `Q−R` |
| 28 | Matrix observers | `C` is invertible, so `X = C⁻¹D` (the noisy `B` isn't needed) |
| 29 | Weighted relabeling | All 7! permutations, solve for the weights |
| 30 | Affine sampler relabeling | Fit `F`, try every `a` |
| 31 | Projective equation deck | Gaussian elimination over `F101` |
| 32 | Scratched evaluation strip | Berlekamp-Welch |
| 33 | Subset moment seal | All 5-element subsets |
| 34 | Circular convolution | Circulant linear system |
| 35 | Sparse moment ledger | Prony's method |
| 36 | Linear dynamical matrix | Solve each row of `M` from consecutive states |
| 37 | Quadratic polynomial pair | `(A−B)² = S² − 4T`, polynomial square root |
| 38 | Dilated coefficients | Try every `s` |
| 39 | Interpolation functional | Interpolate and evaluate |
| 40 | Sylvester ledger | `AX + XB = C` as a linear system |
| 41 | Symmetric transport | Solve `(AAᵀ)v = output` |
| 42 | Shuffled abscissa | Fit `F`; the anchors give the affine map |
| 43 | Pairwise field balance | Linear system |
| 44 | Rank-one residual | `D − AB = uvᵀ` |

A44 decrypts a 45th page, which is a hex token:

```
168da72a4b6efa03db08f3aa2f702b6edb52bb6542a130f52df0eb9a2c4a1c61
```

With `SHA256(token)` as the key, the same HMAC stream (using the archive's own nonce), then zlib inflate, the `sealed_archive` opens. Its SHA-256 matches the descriptor.

## Stage 2: the FC9 instrument

The archive contains "bench" rows, two "streams" (13 calibration rows and 44 samples each) and another encrypted archive.

**Modulus.** The bench format is `a,b,c,(ab+c) mod p`. A GCD over all rows gives 1, because some rows are false. Scanning primes instead, `p = 65539` fits 15 of 18.

**Calibration.** The columns are `x,tag,y,export`. Searching for sparse relations between them showed that both disguises are affine:

```
tag    = α·x + β
export = c·y + d
```

Each relation holds on at least 11 of 13 rows.

**Samples.** Each is `tag, export(A(x)+B(x)), export(A(x)·B(x))` for two hidden degree-9 polynomials. After undoing both maps:

1. Berlekamp-Welch recovers `S = A+B` and `P = AB` (7 false samples in each)
2. `(A−B)² = S² − 4P`, so a polynomial square root gives `A` and `B`

**Unpacking.** The packing hint is `u16be length, data, crc32be, padding`. I wrote the coefficients as big-endian 16-bit values and tried the orderings until the CRC32 matched:

```
DISPATCH-7273EA76C863A0149C0EB719A07BD38D95FB37F7FB16FD30
```

## Stage 3: the 19 folios

The final archive's `control` block gives the scheme:

```python
s = hashlib.shake_256(b'AC' + seq.to_bytes(4, 'big') + previous.encode()).digest(len(c))
record = zlib.decompress(bytes(a ^ b for a, b in zip(c, s)))
```

For folio 1, `previous` is the dispatch string. After that it is the previous folio's answers joined by `\n`. Folios 1 to 18 hold two puzzles each.

| Folio | Puzzle | Method |
|------|--------|--------|
| 1 | Composite Register | Noisy affine map over `F257`, sample and invert |
| 1 | Sheared Codebook | Learn the bit permutation and polarity, Hamming(7,4) correction, CRC |
| 2 | Residue Chronicle | Recover each channel's gain and bias, fault-tolerant CRT |
| 2 | Two Half-Rounds | Read both Feistel S-boxes straight from the probes |
| 3 | Unwritten Parities | GF(2) linear system |
| 3 | Cipher Cages | Constraint propagation with backtracking |
| 4 | Binary Lattice | Noisy affine map over GF(2), one output bit at a time |
| 4 | Mixed Radix | Match digit columns to find the permutation |
| 5 | Split Codeword | Berlekamp-Welch, then roots |
| 5 | Adjacent Powers | Probe columns 2 and 3 give the permutation directly |
| 6 | Broken Telegraph | Brute force 24 code-length orders and both burst positions; CRC picks one |
| 6 | Root Register | Evaluate every field element |
| 7 | Orphan Recurrence | Find two consistent streams, then run the recurrence backwards |
| 7 | Weighted Syntax | CYK dynamic programming with a lexicographic tie-break |
| 8 | Unglossed Register | Backtracking over word boundaries; the dictionary is unique |
| 8 | Parity-Coupled Permutation | Fit each output bit as a noisy affine function |
| 9 | Residue Mirror | Use the tags to pick each root, then CRT |
| 9 | Serial Operators | Fit seven affine maps, run the program backwards |
| 10 | Sparse Quadratic Instrument | Random sampling over all 29 coefficients |
| 10 | Fractional Press | Arithmetic decoding with exact fractions |
| 11 | Rotated Bit Bus | Majority vote for each bit's source and mask |
| 11 | Twin Choirs | Decode sum and product, then square root |
| 12 | Prism Matrix | Find the bus permutation, fit the affine map, unchain the blocks |
| 12 | Field of Mirrors | Recover the prime and tag map, then as in Twin Choirs |
| 13 | Numbered Shares | Map the position fields back to `x`, Berlekamp-Welch |
| 13 | Exponent Ledger | Discrete logs, invert the exponents mod `p−1` |
| 14 | Triangular Function | Try each AND pair per bit, then invert bit by bit |
| 14 | Projective Alphabet | Noisy Möbius map |
| 15 | Frozen Recurrence | Use the first post-seed value of random traces |
| 15 | Composite-Ring Cipher | Elimination mod 2¹⁶ using odd pivots |
| 16 | Column Cipher | Find the positional permutation that keeps the substitution consistent |
| 16 | Interaction Ghost | Try all 15 feature pairs with random sampling |
| 17 | Carry Cipher | Brute force `a` and the initial state |
| 17 | Trellis Echo | Recover the masks, then Viterbi decoding, CRC |
| 18 | Integer Lifts | Undo the operations in reverse order |
| 18 | Latent Channel | Dynamic programming over hidden states |

Folio 19 is the flag.

## Flag

```
BYPASS_CTF{7h3_7ru7h_5urv1v35_7h3_f1r3}
```

## Takeaways

- Build the decryption harness before solving anything. It turns every answer into an instant pass or fail.
- "Some rows are false" nearly always means Berlekamp-Welch or random sampling.
- Read the answer format carefully. In folio 14 I first packed the bytes in the wrong order, and the hash caught it.
