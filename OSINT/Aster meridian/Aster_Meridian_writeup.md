# Aster Meridian (250) — Writeup

> *A Firefly surveyor vanished outside the quarantine zone. A weathered map is the only surviving record of her final journey.*
>
> Author: jasuskixd · Flag format: `BYPASS_CTF{...}`

**Flag:** `BYPASS_CTF{aster_meridian_4736c9080580fed527069271c3a36b3f}`

---

## TL;DR

The challenge has two layers:

1. **The map.** I located six colour "plates" inside a 96×96 lettered atlas, used a table of squared distances (one of them deliberately wrong) to pick the right placement, read the atlas letters under the numbered plate cells, and decoded them as Base32. That gave a dispatch code.
2. **The archive.** The PNG hides 61 encrypted `aSTr` chunks. The dispatch code decrypts record 1. Each record contains two puzzles, and their answers are the key for the next record. Record 61 is the flag.

---

## Layer 1 — The map

### Recon

The image shows:

- a 96×96 atlas of letters on coloured cells (7 pastel colours),
- six 11×11 colour plates labelled A–F, with numbered cells 01–16,
- `SURVEY R2 – 1 BAD`, a list of 15 plate pairs with 5-digit numbers,
- `DISPATCH B32 / A-F`.

Running `exiftool` / dumping PNG chunks on the original file showed several things that matter later:

```
tEXt field-record   {"atlas":[35,90,10,96],"plates":[[1020,112,25,11],...],
                     "range2":[[2,3,1901],[1,5,784],...],"faults":1,"dispatch":"B32"}
tEXt archive-record {...}
aSTr × 61           (unknown ancillary chunks)
```

`field-record` gives the exact geometry: the atlas starts at (35,90) with 10 px cells, and each plate is at (x,y) with 25 px cells and size 11. `range2` is the survey table in machine-readable form. Plates are indexed 0–5 = A–F, and `range2` holds *squared* distances.

### Digitising

With the geometry known, I took the modal colour of every atlas cell and every plate cell and quantised both to the 7-colour palette. That gave a 96×96 colour grid plus six 11×11 grids.

### Finding the plates

For each plate I tried all 8 orientations (4 rotations × optional mirror) at every offset in the atlas and counted matching cells. Each plate matches **exactly three** places with 121/121 cells, so that step alone is ambiguous.

### Using the survey

The survey numbers are squared distances between plate origins, e.g. `BF 00784` = 28². I took the 3⁶ = 729 combinations of candidate positions and scored how many of the 15 distances each one satisfied. One combination satisfies **14/15**:

| Plate | Atlas (row, col) |
|---|---|
| A | (16, 2) |
| B | (58, 44) |
| C | (72, 44) |
| D | (72, 2) |
| E | (30, 58) |
| F | (58, 72) |

The odd one out is `CD 01901`. The true value is 1764 = 42², which is the "1 BAD".

### Reading the code

For each plate, I mapped each numbered cell (01–16) through the plate's orientation onto the atlas and read the letter there. Going plate by plate (A–F) in label order:

```
IREVGUCBKRBUQLJQ GE3DEOKDIMYEGRJQ GAYUCNJXHFCDKNJ
UII4EIRRQGE4EMN  KCGVCEIMCGGVDEI  OJZG4YDKQKDIFCA
```

Concatenated and Base32-decoded (after adding padding):

```
DISPATCH-01629CC0CE001A579D554B8DF018F5B5DD0F5FD99705ACAD
```

It reads as a flag-like string, but it isn't the flag. It's the key to the next layer.

---

## Layer 2 — The archive

### The scheme

The `archive-record` text chunk spells out the format:

```json
{"count":61,
 "transport":"PNG ancillary aSTr payload: sequence:u32be | ciphertext; inflated UTF-8 HTML. Observations in application/json blocks.",
 "stream":"XOR SHAKE256(domain ASCII || sequence u32be || previous UTF-8); inflate zlib",
 "domain":"AM", "sequence":"1-based", "initial":"recovered dispatch",
 "previous":"canonical record answers in printed order, joined by LF, no trailing LF",
 "terminal":"UTF-8 flag"}
```

So, for record *k*:

```python
def dec(k, prev):
    c  = R[k]                                   # aSTr payload minus 4-byte seq
    ks = hashlib.shake_256(b"AM" + struct.pack(">I", k) + prev.encode()).digest(len(c))
    return zlib.decompress(bytes(a ^ b for a, b in zip(c, ks))).decode()
```

`prev` is the full dispatch string for record 1. After that it's the previous record's two answers joined by `\n`. Each decrypted record is a small HTML page with two `<article>`s. Each article has a puzzle statement, a "Canonical answer" format, and JSON data blocks (sometimes base64 files such as PPM images or binary shards).

The chain checks itself as you go. If an answer is even slightly wrong, the next record fails zlib's header check. Many puzzles also include an `answer_sha256`, so I could verify those individually.

### Workflow

I wrote one Python module (`lib.py`) with a solver per puzzle type and a driver (`auto.py`). The driver decrypts record *k*, dispatches each article to a solver by its `<h2>` title, writes the answers, and immediately test-decrypts *k+1*. From about record 37 on, puzzle types repeat with fresh data, so the last ~25 records ran almost unattended.

### Puzzle catalogue

Here's how I solved each type:

| Puzzle | Approach |
|---|---|
| Interference Spectrum | Graph colouring with min cost: DFS in vertex order with a sum-of-min-costs bound, so the first optimum found is lex-smallest. |
| State Bus | Mealy machine: probes give the full table; walk from state 0 inverting the output bijection. |
| Mosaic of Salt | 7×7 jigsaw from PPM tiles: edge-distance threshold, dark-border rules, row-major backtracking from the anchor tile. |
| Polyform Foundry | Exact cover with all rotations/reflections; each piece must contain its anchor and no other piece's anchor. |
| Rotated Bit Bus | For each output bit, find the input bit + polarity agreeing with ≥55/64 probes; invert the targets (little-endian ASCII). |
| Drift Register | Brute-force gain/bias/period per device (all but 5 readings fit); invert event readings by binary search; sort. |
| Overlapping Export | Undo the left rotation of each 16-cell fragment and place it on the 101-cell ring. |
| Fragmented Seating | Permutation search over 10 slots. *Gotcha:* `before` means a<b no matter what its `value` field says. |
| Sable Grammar | `qu-` = subject, `za-` = object; verb suffix `-um/-ak/-es` = present/past/future, with orders SOV/OVS/VSO. A role-independent noun-form lexicon (irregular plurals included) decodes all 32 queries. |
| Drifted Public Clocks | Exact integer quadratic per channel by Lagrange over triples (RANSAC); solve for the reference tick. |
| Interaction Ghost | RANSAC over the 15 feature pairs with 8-row exact solves; integer, bounded coefficients; 30/44 inliers. |
| Calibration Film | Nearest prototype per red value, undo row shifts, pack nibbles, check the archive SHA. |
| Single-Pass Itinerary | Held-Karp with precedence masks, then greedy lex-smallest reconstruction. |
| Circular Bloom | Canonical k-mer counts / depth → multiplicities; DFS assembly from the anchor using paired reads to resolve repeats. |
| Factory Interlock | Job-shop with iterative-deepening B&B in lex order. |
| Congruence Matrix | Per prime: solve 5 equations mod p over subsets, keep the solution that misses exactly 3 rows; CRT. |
| Network Projection | Majority label permutation; per output channel, iterative least squares with outlier removal → 0/1 adjacency; check symmetry. |
| Signed Road Register | Random BFS spanning trees; keep the one satisfying all but 6 constraints. |
| Matching Vault | Signed axis permutation + offset by voting over calibration; match records on ≥4/5 channels. |
| Column Cipher | Recover the positional permutation from bijection consistency across probes; build the inverse substitution. |
| Sequence Alignment | Suffix DP, then greedy D<I<M for the lex-min op string. |
| Adjacent Powers | Each probe gives p(q(x)) = third column, which is the full permutation; invert. |
| Coupled Placement | QAP with B&B (sum-of-min-cost bound). |
| Projective Alphabet | Möbius map over F₂₅₇ in homogeneous coordinates (∞ = 257): 3-point null-space RANSAC, invert. |
| Stripe Morgue | Reed–Solomon-style: per group, interpolate 8 of 12 shards, keep the fit rejecting exactly 2; unpack CRC-framed chunks. |
| Serpentine Film | Unmask (value⊕17), un-reverse odd rows, index into the alphabet; hash-checked. |
| Last Logbook | Clock offsets by mode; pair amber+obsidian fragments within ±2 ticks; verify header digests; walk back from the terminal digest (dedupe repeated headers first). |
| Unwritten Parities | GF(2) Gaussian elimination; check CRC32. |
| Threefold Budget | 3-D knapsack DP over cost tuples with lex tie-break. |
| Split Codeword / Root Register | Fit the monic polynomial by RANSAC (or use the given coefficients), then evaluate over the whole field (numpy for p≈10⁶). |
| Subset Transcript | Meet-in-the-middle on (weight sum, cube sum, count). |
| Scarred Inscription | From a long copy: all deletions × substitutions; filter by CRC32 and edit distance ≤2 to every copy. |
| Prism Matrix | Label permutation, per-row affine RANSAC mod 31, invert the CBC-like chaining. |
| Sealed Cargo | Bin packing: find min bins via memoised feasibility, then build containers greedily in lex order. |
| Circular Multiplication | Solve the convolution kernel mod 257, deconvolve the targets. |
| Archive of Echoes | Parse every fragment as both header revisions, unwhiten, RLE, XOR-delta, CRC-check; DFS on ordinal/parent tag, filtered by terminal CRC + SHA-256. |
| Copper Ledger | Per-terminal clock offsets, dedupe, order-preserving payment↔credit matching per group, replay balances; 11 mismatches. |
| Trajectory Forge | Brute-force v/a bounds; only the genuine track hits every frame. |
| Numbered Shares | Recover x from the two position fields, then degree-11 RS RANSAC mod 65537. |
| Relative Datum | Signed perm × scale × offset by voting from F0 outward; 3-D trilateration RANSAC for the beacon. *Gotcha:* the corrupted range IDs are **all** stations not matching the true beacon (false-beacon cluster + altered). |
| Meridian Ash | 2-D version of the above. |
| Residue Mirror | Roots of v² − sv + q mod p, disambiguated by the two tags; CRT. |
| Erased Stripes | RAID-5: XOR the surviving lanes to rebuild the missing one per stripe. |
| Projection Calc | RANSAC on 36-unknown linear systems (totals + random measurement subsets), integer 0–3 check. |
| Weighted Syntax | CYK with (cost, serialized string) per cell; leaves serialize as `A(terminal)`. |
| Differential Stream | Scan for valid frames, un-XOR the chain, link by parent CRC. |
| Transposed Bitplanes | Decode RLE planes, find bit permutation/polarity by calibration vote. |
| Latent Channel | Backward Viterbi, then greedy lex-min forward path. |
| Mutual Preference | Enumerate 9! matchings, keep stable ones, min cost then lex. |
| Perspective Survey | Homography with denominator constant 101, solved in exact `Fraction`s; ≥20/25 inliers; brute-force the 11×11 source grid. |
| Phase Mesh | Two-hop voting from the anchor, then iterate majority over all neighbours; exactly 260 bad edges. |
| Twofold Inventory | Per-class combinations + meet-in-the-middle on (mass, flux). |
| Cipher Cages | Killer-style Latin square in OR-Tools CP-SAT. |
| Cold Constellation | Similarity (+ reflection) from 2 fiducials, coarse-match the rest, least-squares refit on all 5, then match detections within 4.0 px. |
| Anonymous Scans | Per scan: 48 signed permutations × all point pairs → offset histogram peak = 21. |
| Lane Permutation | Column position + XOR mask by calibration vote; reassemble lanes. |
| Mixed Radix | Digit permutation from probes, recombine. |
| Reordered Alphabet | Build the alphabet map from examples, keep CRC-valid records, standard Base32 decode. |
| Reservoir Relay | Min-cost flow (OR-Tools `SimpleMinCostFlow`). |
| Ghost Instrument | Gain/bias brute force; RANSAC finds two exact models in A (25 vs 23 rows). The *minority* one is genuine because it's the one that also explains B with exactly 37 rejects. |
| Affine Transport | Brute-force odd multiplier/bias mod 256, invert the feedback chain. |
| Hidden Dendrite | Mode of the 7 replicates per pair, then single-linkage merges give the ultrametric tree. |
| Balanced Severance | Enumerate C(21,10) left sets satisfying the quotas; min cut. |
| Blackout Timetable / Violet Transit | Infer gate (period, phase, span) by exact fault count; then label-setting over the DAG with Pareto dominance on (toll, voucher discount, time, energy, risk) per (colours, last colour, checkpoint state). |
| Red Dispatch | Enumerate ordered task pairs per crew; B&B over crews in lex order with rig-interval disjointness. |
| Composite Register | Per-row affine RANSAC over F₂₅₇, invert. |
| Ivory Mosaic | Nonogram with unknown run lengths, quadrant and diagonal counts in CP-SAT. |
| Causal Order | CP-SAT enumeration of all orders satisfying precedence + group moments; CRC32 picks the one. |
| Unglossed Register | Constraint propagation over 2–4 letter splits of each 3-symbol example until every symbol has one code; decode the 140-symbol inscription (count + CRC check). |
| Fracture Plane | Polygon triangulation DP (O(n³)); a solution count showed the optimum is unique. |

### Things that cost me time

- **Ambiguous wording.** A few answers have more than one plausible reading (seating `before`, which IDs count as "corrupted ranges", the leaf serialization). Because a wrong answer just fails decompression, I tried each candidate against the next record's decryption, which settles it instantly.
- **Float creep.** In the homography solver, `int / int` produced floats inside my "exact" Gaussian elimination. Converting everything to `Fraction` fixed it.
- **CP-SAT vs big coefficients.** Twofold Inventory has ~10¹¹-sized weights, and CP-SAT stalled on it. Meet-in-the-middle per class solved it instantly.
- **Path explosion.** Plain DFS on the curfew-network routes never finished. Label-setting with dominance pruning runs in about 2 s.
- **Noisy fiducials.** In Cold Constellation, a two-point similarity estimate was off by up to 4.6 px, more than the 4.0 tolerance. A least-squares refit over all five fiducials fixed it.

---

## Flag

Record 61 decrypts to:

```
BYPASS_CTF{aster_meridian_4736c9080580fed527069271c3a36b3f}
```
