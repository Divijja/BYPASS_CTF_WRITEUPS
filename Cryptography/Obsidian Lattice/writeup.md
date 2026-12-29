# Obsidian Lattice — writeup

**Challenge:** Obsidian Lattice (200 points), author jasuskixd, BYPASS_CTF
**Given:** `Obsidian_Lattice.json` (about 1.6 MB)
**Flag:** `BYPASS_CTF{obsidian_lattice_585116ffe1087faf5185db9c00b2f23a}`

## 1. First look

The JSON has four parts that matter:

| Key | Content |
|---|---|
| `bench` | 18 rows of `a,b,c,(ab+c) mod p`, with `p` not given |
| `streams` | two streams, each with 13 calibration rows and 44 samples |
| `packing` | `u16be coefficients; u16be length, data, crc32be, padding` |
| `archive` | 55 encrypted entries and a description of the cipher |

The archive control block says each entry is XORed with `SHAKE256("OL" || seq_u32be || previous)` and then zlib-compressed. For entry 1, `previous` is a "recovered dispatch". For every later entry it is the previous entry's answers joined by newlines. So there is no skipping ahead: I need the dispatch, then every entry in order.

## 2. Recovering the modulus

Each correct bench row satisfies `p | (a*b + c - r)`. Some rows are wrong, so a single GCD over all rows gives 1. Taking GCDs pairwise, one value dominates: **p = 65539**. A few rows fail under it and are the faulty ones.

## 3. Recovering the dispatch

The calibration columns are `x, tag, y, export`. Fitting relations between them, allowing for a few bad rows, showed two affine maps per stream:

| Stream | `export = αy + β` | `x = m·tag + k` |
|---|---|---|
| 0 | α = 5787, β = 29412 | m = 49719, k = 42225 |
| 1 | α = 57495, β = 18135 | m = 18823, k = 48915 |

The samples are `tag, export(sum), export(product)`. Undoing both maps gives points of a sum polynomial S (degree 9) and a product polynomial P (degree 18). Some samples are corrupted, so I used Berlekamp–Welch decoding. Each of the four decodes had 7 errors.

S and P are the sum and product of two polynomials A and B, so `(A−B)² = S² − 4P`. Taking the polynomial square root gives `A, B = (S ± √(S² − 4P)) / 2`.

Writing the coefficients as big-endian u16 words, in the order B₀, A₀, A₁, B₁ (subscript = stream), matches the packing format: length `0x0039`, 57 bytes of ASCII, then a CRC32 that verifies.

```
DISPATCH-5A8F7C43DF5FAB6B4A1B5560EFD573BBFCB4A3488276062B
```

## 4. Walking the archive

```python
def dec(n, prev):
    x = bytes.fromhex(entries[n-1])
    ks = hashlib.shake_256(b'OL' + n.to_bytes(4, 'big') + prev).digest(len(x))
    return zlib.decompress(bytes(a ^ b for a, b in zip(x, ks)))
```

The dispatch opens entry 1, which is a "folio" of two puzzles. Their answers, in printed order and joined by a newline, open entry 2, and so on. There are **54 folios (108 puzzles)**, then the final entry.

A successful zlib decompression confirms that the previous answers were right. Most puzzles also carry their own CRC32 or SHA-256, which helps to find which half of a failed folio is wrong.

## 5. Techniques that covered the puzzles

| Family | Method |
|---|---|
| Noisy linear, affine or polynomial data | Pick a random minimal subset, solve modulo p, keep the solution that fits enough rows |
| Polynomials with errors, unordered pairs | Berlekamp–Welch, then a polynomial square root to split sum and product |
| GF(2) and GF(256) maps | Gaussian elimination with the same random-subset idea |
| Bit and byte permutations | Majority vote for each output position |
| Grids, tilings, scheduling, colouring | OR-Tools CP-SAT |
| Small search spaces (opcode maps, rules, keys) | Brute force |
| Paths, alignment, parsing, decoding | Dijkstra, dynamic programming, Viterbi |
| Archive and file formats | Parse, drop blocks with bad CRCs, follow the parent chain |

Puzzle types started repeating in the later folios, so earlier solvers could be reused.

## 6. Traps I hit

- **Folio 4, Phantom Clock:** ticks are zero-based, so the position after tick `t` is `x[t+1]`. Getting this wrong still fits the data but shifts the clock offset `k` by one, and the next entry will not decrypt.
- **Folio 12, Parity Cathedral:** erased records appear as `null` pairs and must be removed before decoding.
- **Ordering:** answers go in the order the puzzles are printed.

## 7. Final entry

Entry 55 is not JSON. Decrypted with the answers from folio 54, it is the flag:

```
BYPASS_CTF{obsidian_lattice_585116ffe1087faf5185db9c00b2f23a}
```

## Appendix: puzzles in each folio

| Folio | First puzzle | Second puzzle |
|---|---|---|
| 1 | Differential Stream | Residue Chronicle |
| 2 | State Bus | Network Projection |
| 3 | Split Codeword | Adjacent Powers |
| 4 | Black Pendulum: Phantom Clock | Stripe Morgue |
| 5 | Transposed Bitplanes | Reversible Loom |
| 6 | Serpentine Film | Ivory Mosaic: Missing Runs |
| 7 | Subset Transcript | Overlapping Export |
| 8 | Glass Orchard: False Plates | Matching Vault |
| 9 | Composite Register | Resonance Kernel |
| 10 | State Echo | Orphan Recurrence |
| 11 | Column Cipher | Threefold Budget |
| 12 | Erased Stripes | Parity Cathedral: Twin Choirs |
| 13 | Calibration Film | Reservoir Relay |
| 14 | Projection Calc | Unglossed Register |
| 15 | Interaction Ghost | Frozen Recurrence |
| 16 | Archive of Echoes: Broken Directory | Rational Refraction |
| 17 | Interference Spectrum | Binary Lattice |
| 18 | Clockwork Oracle: Scrambled Register Bus | Balanced Severance |
| 19 | Congruence Matrix | Packed Oracle |
| 20 | Triangular Function | Carry Cipher |
| 21 | Prism Matrix | Composite-Ring Cipher |
| 22 | Polyform Foundry | Perspective Survey |
| 23 | Circular Multiplication | Weighted Syntax |
| 24 | Trellis Echo | Locked Circuit: Clockwork Labyrinth |
| 25 | Integer Lifts | Textile Codec |
| 26 | Parity-Coupled Permutation | Twofold Inventory |
| 27 | Sable Grammar: Fractured Dialects | Field of Mirrors |
| 28 | Exponent Ledger | Mosaic of Salt: Damaged Tesserae |
| 29 | Signed Road Register | Unwritten Parities |
| 30 | Phase Mesh | Hidden Dendrite |
| 31 | Feedback Cell | Feedback Alphabet |
| 32 | Circular Bloom: Repeated Islands | Affine Transport |
| 33 | Lane Permutation | Nonlinear Parity |
| 34 | Sequence Alignment | Numbered Shares |
| 35 | Ghost Instrument: Coupled Sensors | Sheared Codebook |
| 36 | Rotated Bit Bus | Latent Channel |
| 37 | Causal Order | Mixed Radix |
| 38 | Residue Mirror | Two Half-Rounds |
| 39 | Reordered Alphabet | Sparse Quadratic Instrument |
| 40 | Scarred Inscription | Cipher Cages |
| 41 | Drifted Public Clocks | Mutual Preference |
| 42 | Postfix Scriptorium | Coupled Placement |
| 43 | Extension Field Bus | Broken Telegraph: Lost Codebook |
| 44 | Serial Operators | Projective Alphabet |
| 45 | Fragmented Seating | Fracture Plane |
| 46 | Quiet Carrier: Overlapping Frames | Fractional Press |
| 47 | Root Register | Sealed Cargo |
| 48 | State Bus | Locked Circuit: Clockwork Labyrinth |
| 49 | Affine Transport | Drifted Public Clocks |
| 50 | Sheared Codebook | Orphan Recurrence |
| 51 | Matching Vault | Serial Operators |
| 52 | Sequence Alignment | Residue Mirror |
| 53 | Packed Oracle | Extension Field Bus |
| 54 | Mosaic of Salt: Damaged Tesserae | Stripe Morgue |
