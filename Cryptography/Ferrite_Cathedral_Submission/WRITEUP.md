# Ferrite Cathedral — Write-up

**Category:** Misc / Crypto · **Points:** 250 · **Author:** jasuskixd
**Flag:** `BYPASS_CTF{ferrite_cathedral_37dce52831380bc71f42511bdab8c12c}`

> Beneath an abandoned hospital lies the sealed transcript of a forgotten Firefly experiment. Its researchers never returned.

We get one file, `Ferrite_Cathedral.json` (about 1.4 MB). It holds an instrument "bench" with noisy calibration data, two polynomial "streams", and an `archive` of 61 encrypted hex entries called folios. The flag is the plaintext of folio 61, and the only way to decrypt a folio is to solve every puzzle in the folio before it. The challenge is a chain of about 120 small, exact math, coding-theory and reverse-engineering problems.

---

## 1. Outer layer: recovering the dispatch

The top-level JSON describes a measuring instrument:

1. **Bench modulus.** The bench rows are `(a, b, c, result)` with `result = a·b + c mod q`. We tried every prime in the stated interval. **q = 65539** fits 15 of the 18 rows; the other 3 are faulty readings.
2. **Affine relabelling.** In each stream the exported value is an affine mask `m·y + k`, and the sample tag is an affine relabelling `a·x + b` of the true evaluation point. Both are fixed by the calibration pairs.
3. **Reed–Solomon decoding.** Each stream gives, at each point, the sum `S = f+g` and product `Q = f·g` of two hidden polynomials, with some readings corrupted. We decoded `S` and `Q` separately using Berlekamp–Welch.
4. **Factoring.** `S² − 4Q` is a perfect square `(f−g)²`, so `f = (S + √(S²−4Q))/2` and `g = (S − √(S²−4Q))/2`.
5. **Packing.** Concatenating `g0, f0, f1, g1` as big-endian u16 coefficients gives a payload whose declared length and CRC32 check out:
   `DISPATCH-25D0FD8734BF3B6409507403047B838CF947AA98237AC0F2`

That string is the `initial` key for the archive.

## 2. The archive chain

`archive.control` documents the format:

```
plaintext_i = zlib.inflate( entry_i XOR SHAKE256("FC" || u32be(i) || previous)[:len] )
previous    = canonical answers of folio i-1, in printed order, joined by "\n"
              (for i = 1 this is the recovered DISPATCH string)
terminal    = folio 61 is the UTF-8 flag
```

Each folio is JSON with two (once three) independent "cryptograms". Each one gives a `specification`, some observations (JSON, or base64 binary such as BMP, PPM or i16 audio), and an exact *canonical answer* format.

**Checking answers.** A wrong answer, even off by one character, breaks the next folio's zlib stream, so every step is checked automatically. Many problems also publish an `answer_sha256`, `crc32` or `archive_sha256`, and we checked those wherever they were given. When a spec left a convention ambiguous (bit order, rotation direction), we tried each candidate and kept the one that decrypted the next folio.

## 3. Problems by folio

Many problem types repeat with new data, so the table describes each technique briefly. Section 4 covers the less obvious ones.

| Folio | Problems | Technique |
|---|---|---|
| 1–10 | rational-function reconstruction with faults, circular convolution, Field of Mirrors, arithmetic decoding, scrambled-opcode VM, constrained graph colouring, GF(2) parity reconstruction, byte-affine feedback, polynomial-coded shards, quadratic assignment, reversible cellular loom, serial affine operators, CRT residues, prefix-code dictionary inference, feedback cipher, permuted base32, carry cipher, Mealy machine (z3), Serpentine Film / Two Half-Rounds | Solved in the first session (scripts not kept; see §5) |
| 11 | Lane Permutation / Numbered Shares | majority vote of `(src lane, xor mask)` per output byte · RS decode with points recovered from `(x²+17x+9, x³+3x)` |
| 12 | Resonance Kernel / Quiet Carrier | robust 9-tap integer FIR fit (RANSAC), try every rotation, invert the filter, check CRC · DSSS despreading (below) |
| 13 | Differential Stream / Erased Stripes | header parse, de-whiten, XOR-delta, CRC-linked chain · XOR-parity lane recovery |
| 14 | Split Codeword / Nonlinear Parity | Berlekamp–Welch on `y − x⁹`, then roots · GF(2) parity fit |
| 15 | Feedback Cell / Adjacent Powers | solve `S ← aS + b·in` from probe pairs, run it backward |
| 16 | Integer Lifts / Trellis Echo | undo `cell_i += c·cell_j²` in reverse order · trellis search |
| 17 | Column Cipher / Clockwork Labyrinth | column permutation by consistency, then substitution · time-expanded BFS (below) |
| 18 | Phase Mesh / Subset Transcript | two-hop majority vote over a complete graph · subset reconstruction |
| 19 | Exponent Ledger / Transposed Bitplanes | discrete log base 3 mod 65537, then invert odd exponents mod 2¹⁶ · bit-plane transposition |
| 20 | Scarred Inscription / Broken Telegraph | edit-distance-2 candidate search with CRC filter · codebook recovery |
| 21 | Composite Register / Sheared Codebook | affine map over F257 by per-row RANSAC · Hamming(7,4) with unknown permutation and polarity |
| 22 | Packed Oracle / Rotated Bit Bus | VM unpacking (below) · 32-bit permutation and mask by majority |
| 23–28 | Ghost Instrument, Mixed Radix, State Bus, Binary Lattice, Prism Matrix, Cipher Cages, Sable Grammar, Fragmented Seating, Projection Calc, Weighted Syntax, Glass Orchard (BMP fiducials), Residue Chronicle | see the matching sections in `solve.py` |
| 29 | Textile Codec / Black Pendulum | BWT + MTF + RLE (below) · brute-force fixed-point mechanics |
| 30 | Sequence Alignment / Calibration Film | edit-distance DP with lexicographic tie-break · PPM red-channel prototype decoding with row unshift |
| 31 | Twofold Inventory / Latent Channel | meet-in-the-middle over class combinations · Viterbi with lexicographically smallest path |
| 32 | Triangular Function / Frozen Recurrence | per-bit GF(2) solve over `{1, lower bits, one product pair}`, triangular inversion · RANSAC on the order-11 recurrence |
| 33 | Interaction Ghost / Root Register | RANSAC integer fit for each of the 15 feature pairs · brute-force roots mod 1000003 |
| 34 | Twin Choirs / Postfix Scriptorium | RS on sum and product, then square-root factoring · 720 opcode bijections, keep the one with exactly 5 faults |
| 35 | Matching Vault / Network Projection | axis, sign and offset by majority, match on ≥4 channels · per-row 0/1 least squares with RANSAC |
| 36 | Congruence Matrix / Broken Directory | 5×5 solve per prime over all 5-row subsets, then CRT · two header revisions, DFS over the parent-tag chain |
| 37 | Ivory Mosaic / Projective Alphabet | CP-SAT nonogram with enumerated line placements · Möbius map over F257 ∪ {∞} by RANSAC |
| 38 | Lane Permutation / State Echo | as folio 11 · Mealy machine: outputs from first emissions, next-states by majority voting on the second emission |
| 39 | Differential Stream / Residue Chronicle | as folio 13 · per-channel affine fit, then CRT over every choice of 5 excluded channels with SHA check |
| 40 | Feedback Alphabet / Scarred Inscription | search `a` so `c[i] − m[i] − a·c[i−1]` agrees across probes · as folio 20 |
| 41 | Weighted Syntax / Integer Lifts | CKY with (cost, serialised tree) minimisation · as folio 16 |
| 42 | Two Half-Rounds / Interaction Ghost | Feistel nibble tables `F(R)=L⊕L'`, `G(L')=R⊕R'` · as folio 33 |
| 43 | Projective Alphabet / Sable Grammar | as folio 37 · lexicon of stems with `qu`/`za` role prefixes, `il`/`or` number, `ak`/`um`/`es` tense |
| 44 | Column Cipher / Calibration Film | as folios 17 and 30 |
| 45 | Cipher Cages / Reversible Loom | CP-SAT (uniqueness checked) · 256 rules × 47 rotations × bit-order conventions |
| 46 | Fractional Press / Circular Multiplication | exact-rational arithmetic decoding · circulant kernel solve over F257 |
| 47 | Root Register / State Bus | numpy root scan · walk the Mealy table |
| 48 | Split Codeword / Clockwork Labyrinth | as folio 14 · as folio 17 |
| 49 | Mixed Radix / Phase Mesh | digit permutation by consistency · as folio 18 |
| 50 | Composite Register / Field of Mirrors | as folio 21 · prime scan, tag affine fit, RS sum/product factoring |
| 51 | Exponent Ledger / Prism Matrix | as folio 19 · export permutation, affine RANSAC mod 31, undo CBC-style feedback |
| 52 | Feedback Cell / Triangular Function | as folios 15 and 32 |
| 53 | Rotated Bit Bus / Sheared Codebook | as folios 22 and 21, plus plane-tag reordering |
| 54 | Erased Stripes / Stripe Morgue | as folio 13 · per-column RS (degree 7, 2 errors), frame and CRC parse |
| 55 | Serial Operators / Rational Refraction | per-letter affine fit, run the program backward · rational Berlekamp–Welch: `A(x) = y·B(x)` with `A = E·N`, `B = E·D`, then gcd |
| 56 | Coupled Placement / Affine Transport | DFS branch-and-bound QAP · odd multiplier and bias by majority, undo output feedback |
| 57 | Fragmented Seating / Twofold Inventory | CP-SAT · as folio 31 |
| 58 | Carry Cipher / Projection Calc | linear system in `(a, b, S₀)` tracked symbolically · CP-SAT with 7 relaxable equations |
| 59 | Quiet Carrier / Twin Choirs | as folios 12 and 34 |
| 60 | Packed Oracle / Ivory Mosaic | as folios 22 and 37 |
| **61** | — | **flag** |

## 4. Notes on the trickier problems

**Textile Codec (folio 29).** Sixteen 69-byte blocks were stored as about 56 anonymous, partly damaged replicas. Each file has a header `crc32:u32 | size:u16 | parent_crc_low:u8`, followed by a run stream of `(count, index)` byte pairs.
- The initial MTF table comes from the witness majority, with at least 3 of 4 witnesses agreeing.
- The key point is that a run `(count, index)` means *perform the MTF lookup at `index` `count` times*. We first read it as "repeat one symbol `count` times", which decoded only 2 of the 16 blocks.
- With the fix, every block's inverse cyclic BWT matched its CRC at one of the 69 possible primary rows.
- The parent tags then link chunks 00 → 15, the last CRC equals `terminal_crc32`, and SHA-256 of the 16 messages matched `archive_sha256`.

**Black Pendulum (folio 29).** Vectorised brute force over `x₀ ∈ [−150,150]`, `v₀ ∈ [−50,50]` and `d ∈ [12,48]`, checking the trusted final position and the velocity bound. For each survivor we then tried every `k` and gain, and took the bias as the most common residual. Exactly one model has 25 of 31 readings agreeing.

**Quiet Carrier (folios 12 and 59).**
- The pilot shows 3 samples per chip, with an extra sample on every 19th chip.
- We built chip boundaries from that, then correlated the 16-bit sync against every candidate code and start offset in [0, 512].
- The strongest peaks were despread, de-interleaved column-major into Hamming(7,4) words, and single-bit corrected.
- Only the genuine frame's last 4 bytes are a correct CRC32 of its 32 ASCII characters.

**Clockwork Labyrinth (folio 48).** The search state is `(position, keys picked, doors opened, switch bits)` at each exact time step. `~` tiles cost 3 time units and `?` tiles depend on arrival time mod 5.
- A forward layer search finds the minimum time, 84.
- A backward pass marks which states can still reach `X` at exactly time 84.
- A greedy walk in `D<L<R<U<W` order then gives the lexicographically smallest move string.

**Reversible Loom (folio 45).** Two conventions fit all calibrations: rule 158 under "bit 0 = leftmost cell" and rule 214 under the mirrored order. The rotation can also be read as `k` or `W−k`. Only `158,21,…` decrypted folio 46. This matches the lesson from folio 6, where the loom also needed the alternative rotation.

**Packed Oracle (folios 22 and 60).**
- Field order and XOR masks are fixed by the majority over assembler fixtures.
- The export permutation comes from registers the traces never touch.
- The opcode → operation bijection is found by backtracking over all 7! assignments against the compound traces.
- The program is then run backward from the exported terminal state.

**Phase Mesh (folio 49).** Hundreds of the 1,485 edges were altered. The phase of each node relative to the anchor is the most common value among the direct edge and the 53 two-hop paths, followed by a few rounds of majority refinement. The edges that disagree with the result are the altered ones (260).

## 5. Reproducing

```
pip install numpy sympy scipy ortools z3-solver pillow
mkdir run && cd run
python ../solve.py ../Ferrite_Cathedral.json
```

`solve.py` starts from folio 11, using the folio-10 answers recorded at the top of the file. It then solves every folio from 11 to 60 from its own data and prints folio 61:

```
FLAG: BYPASS_CTF{ferrite_cathedral_37dce52831380bc71f42511bdab8c12c}
```

`keys.json` holds every verified answer set from folio 12 to 61. `python resume.py Ferrite_Cathedral.json keys.json` re-opens all of those folios directly (writing `f12.json` … `f61.json`) without solving anything.

Folios 1–10 and the outer dispatch were solved in an earlier session whose scripts were not kept. Their method is described in §1 and in the first row of the table. Their correctness is confirmed by the fact that the folio-10 answers decrypt folio 11 and the rest of the chain.
