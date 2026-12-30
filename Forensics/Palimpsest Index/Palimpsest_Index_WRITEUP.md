# Palimpsest Index (250 pts)

Author: jasuskixd
Flag: `BYPASS_CTF{palimpsest_index_3728eedc6adafdd0ff6359cb547e105e}`

> A recovered FEDRA archive holds the last surviving account of a quarantine zone's mysterious collapse.

You get a single disk image. The description says almost nothing, and there are no plain strings to grep. It turned out to be a key-recovery step followed by 60 stages of puzzles, each one unlocking the next. This writeup covers how the container works, how I automated the long chain, and the one stage that held me up.

## First look

The file is a stack of 512-byte sectors. The first one starts with a `PALM2` magic, and the rest are tagged `CLK2`, `HIX2`, `PLF2`, `PLX4` and `PLV4`, with random-looking filler mixed in. `PLV4` sectors are rare and low-entropy, which made them worth reading first. They describe the vault format:

```
stage_n = zlib( PLX4_payload_n XOR SHAKE256("PI" || u32be(n) || answers_{n-1}) )
```

So it's a chain. Stage 1 needs a dispatch key, and every later stage needs the exact answers to the stage before it. Getting that dispatch key is the first job.

## Getting the dispatch key

Bytes 6 to 37 of sector 0 are a SHA-256 digest. It matches one of the `HIX2` index entries: the newest one. Each `HIX2` entry stores `seq | tick | id | prev_digest` and its own digest, so following `prev_digest` backwards from that anchor walks the real index. The disk also has decoy entries that fork off the chain, but nothing in the anchor's history points to them, so they never come up.

Each index entry describes a 32-byte payload that isn't stored in one place. It's split into two 16-byte halves on two "media" (the `PLF2` sectors), and the whole thing is XORed with the previous entry's digest. I paired them by brute force: for each entry, try every half from medium A with every half from medium B, unmask with the previous digest, and keep the pair whose SHA-256 matches the entry's digest. It's fast because there are only a few hundred fragments.

Most of the recovered payloads are filler notes. The ones starting with `D` are numbered zlib chunks, and stitching them together in order and inflating gives:

```
DISPATCH-DA1A39E06F54B507FA8DF85514F6775DDE6CC6230B467659
```

## The vault

With the dispatch key, stage 1 decrypts to a `PLR4` blob holding two records. Each record has a title, a precise specification (including the exact canonical answer format), and evidence files: JSON, raw binaries, BMP and PPM images, run-length planes, and so on.

Doing 60 stages by hand wasn't realistic, so I wrote a driver for the chain. It decrypts a stage, unpacks each record into its own folder, runs the solver for that record's title, joins the two answers with a newline, and uses the result as the key for the next stage. Many records also include an `answer_sha256`, which the driver checks right away. For the rest, the next stage acts as the check: a wrong answer gives garbage that won't inflate.

The 120 puzzles fall into 75 types, since many come back later in the chain. They cover a wide range: storage forensics, codecs, combinatorial optimisation, linear algebra over finite fields, coordinate geometry, and even a toy language with a grammar to reverse.

### The puzzles

| Stages | Puzzle | What I did |
|---|---|---|
| 1, 43 | Trajectory Forge | Constant acceleration from an anchored start: enumerate per-axis (v, a) that hit frame 1 and check every frame. |
| 1, 57 | Column Cipher | A 7-wide transposition plus substitution. A column pair is consistent when its symbol map is a bijection, and that recovers the permutation and alphabet. |
| 2 | State Bus | Mealy table from probes; invert the output sequence. |
| 2, 45 | Serpentine Film | Unmask each row (mask XOR 17), reverse the odd rows, index into the alphabet. |
| 3 | Balanced Severance | Balanced graph cut with quotas: brute force over subsets that contain vertex 0. |
| 3 | Sealed Cargo | Bin packing with conflicts: iterative bin count, canonical lexicographic subset generation. |
| 4 | Stripe Morgue | Reed–Solomon over the card's field. In each group, find the degree-k fit that exactly 2 shards disagree with; those are the corrupt shard IDs. Then decode the length-prefixed, CRC-framed chunks. |
| 4, 52 | Sable Grammar: Fractured Dialects | Parse word order and affixes by tense (`um`/`es`/`ak`) and number (`or`/`il`), vote the roots from glosses, translate the queries. |
| 5, 43 | Fractional Press | Exact arithmetic decoding with `Fraction` over the given weights, checked by CRC. |
| 5, 53 | Latent Channel | Viterbi with lexicographic tie-break and a fixed terminal state. |
| 6 | Broken Telegraph: Lost Codebook | Canonical Huffman with erased lengths: try every length permutation × two burst-flip positions, de-interleave 4 lanes, check the CRC. |
| 6, 47 | Glass Orchard: False Plates | Find fiducial triples forming an orthogonal grid, read LSB XOR exposed/reference on rotating channels, check frame CRCs. |
| 7 | Transposed Bitplanes | Run-length decode the 8 planes, vote each plane's source bit and polarity from samples, rebuild the bytes, check the SHA-256. |
| 7, 55 | Weighted Syntax | Weighted CKY. The best serialised tree per span is safe because serialisations are prefix-free. |
| 8, 40 | Affine Transport | Vote `y = a·x + b mod 256` (a odd) from calibration, then invert the feedback stream `x = a⁻¹(y−b) ^ prev`. |
| 8, 49 | Mosaic of Salt: Damaged Tesserae | Edge-matching jigsaw: all rotations, border-darkness masks, backtracking from the anchor tile. |
| 9, 59 | Matching Vault | Learn the signature transform (each target column = ±source column + offset) from calibration pairs, then match. |
| 9, 60 | Violet Transit: Curfew Network | Label-setting Dijkstra over (node, checkpoint progress, voucher, last colour, colour mask) with Pareto pruning on time, energy and risk. |
| 10 | Mutual Preference | All permutations; keep stable matchings, take the minimum cost. |
| 10 | Fragmented Seating | Backtracking over seat assignments. |
| 11, 48 | Coupled Placement | QAP by branch and bound with a fixed-cost lower bound. |
| 11, 50 | Binary Lattice | Each output bit is affine over GF(2). RANSAC over random subsets with Gaussian elimination, then invert the 20×20 system per capture word. |
| 12 | Subset Transcript | Meet-in-the-middle on (sum, cube-check, count). |
| 12 | Reordered Alphabet | Build the scrambled-Base32 alphabet from examples, join the CRC-valid records in order, Base32-decode. |
| 13 | Mixed Radix | Digit permutation from probes, then mixed-radix reconstruction. |
| 13, 53 | Numbered Shares | Recover share x from its two tags, then RANSAC Reed–Solomon. |
| 14 | Erased Stripes | RAID-style stripes: rebuild the one missing lane per stripe with XOR parity, then check the archive SHA-256. |
| 14, 55 | Unglossed Register | Segment compounds by constraint propagation over lexeme lengths 2–4 with a prefix-free check, then decode the long inscription. |
| 15 | Overlapping Export | Rotated, overlapping windows of a 101-cell ring. Undo each record's rotation and merge. |
| 15 | Residue Mirror | Roots of `x² − s·x + prod` mod each prime, filtered by tags, then CRT. |
| 16, 46 | Threefold Budget | 3-D knapsack with CP-SAT: optimum first, then fix items in id order to get the lexicographic selection. |
| 16, 56 | Hidden Dendrite | Mode of the replicated heights, then single linkage merged level by level. |
| 17, 41 | Twofold Inventory | Meet-in-the-middle over (mass, flux, class-count vector). |
| 17, 58 | Rotated Bit Bus | 32-bit bus: vote the source bit and polarity of each output line. |
| 18, 47 | Sheared Codebook | Hamming(7,4) with permuted and inverted planes. Vote position and polarity per plane, correct single errors, check the CRC. |
| 18, 51 | Ivory Mosaic: Missing Runs | Nonogram with erased runs: enumerate line patterns, then CP-SAT table constraints plus quadrant and diagonal sums. |
| 19 | Unwritten Parities | Grid bits from parity constraints: a linear system over GF(2). |
| 19, 40 | Circular Bloom: Repeated Islands | De Bruijn assembly of a circular genome from canonical k-mer counts, Eulerian-circuit enumeration, paired bridges to disambiguate. |
| 20 | State Echo | Mealy inference with CP-SAT element constraints; the second output of each trace is untrusted. |
| 20, 42 | Factory Interlock | Job shop: iterative deepening on makespan with DFS and memoised dead states; returns the lexicographically first schedule. |
| 21 | Ghost Instrument: Coupled Sensors | Vote the feature permutation and gain/bias, RANSAC the integer linear model, report bad rows from both instruments. |
| 21 | Last Logbook: Anonymous Media | Each entry is split across two media. I try every amber×obsidian pair against each header digest, follow parents from the terminal, and hash the joined text. |
| 22, 39 | Signed Road Register | Signed distance constraints with false edges: random spanning trees, keep the one with the fewest violations. |
| 22, 54 | Interaction Ghost | For each feature pair, RANSAC a linear model plus one interaction term; the right pair leaves exactly k bad rows. |
| 23 | Field of Mirrors | Pick the prime by vote, affine tag calibration, RANSAC the sum P+Q and product PQ, take the polynomial square root of the discriminant. |
| 23, 41 | Lane Permutation | For each output lane, vote for (source lane, XOR key) from the calibration pairs, then re-interleave and check the archive SHA-256. |
| 24, 38 | Causal Order | CP-SAT with precedence and group sum constraints, enumerating solutions until the order CRC matches. |
| 24, 51 | Calibration Film | Map pixel colour to nibble through calibration, undo each row's shift, pack the nibbles. |
| 25 | Perspective Survey | RANSAC homography with exact `Fraction`s, then a grid search for the photographed point. |
| 25, 42 | Projection Calc | CP-SAT over cell values with soft measurement constraints (exactly k false). |
| 26, 50 | Sequence Alignment | Edit-distance DP with costs, lexicographic op string (D < I < M). |
| 26, 56 | Differential Stream | The chunk key is `(prev_crc ^ seq·41) & 255`. Undo the XOR-delta, check the CRC, follow the CRC chain to the terminal. |
| 27 | Congruence Matrix | Per-prime RANSAC linear solve, then CRT per unknown. |
| 27, 60 | Nonlinear Parity | Each output bit is a degree-2 ANF in 37 monomials. RANSAC + GF(2) solve, build the 256-entry S-box, invert. |
| 28 | Interference Spectrum | Graph colouring with per-colour costs: DFS with a suffix lower bound. |
| 28 | Archive of Echoes: Broken Directory | Blocks come in two header layouts with XOR+RLE encoding. I decode both and keep the CRC-valid ones, then backtrack the CRC-linked order to the archive SHA-256. |
| 29, 46 | Relative Datum | Signed-permutation, scale and offset per frame, chained by BFS from the global frame; beacon by RANSAC linearised trilateration. All non-genuine ranges count as corrupted. |
| 29, 59 | Network Projection | Vote the label permutation, then RANSAC each node's 0/1 neighbour vector from probe sums. |
| 30 | Circular Multiplication | Circulant convolution over F257: RANSAC the kernel, solve the circulant system. |
| 30, 48 | Composite Register | Row-wise affine fit over F257 (RANSAC), invert block by block. |
| 31, 44 | Textile Codec | Majority-vote the MTF table, then run inverse MTF → inverse BWT (trying every primary index against the CRC) and order the blocks by their CRC links. |
| 31, 52 | Meridian Ash: Broken Datum | Like Relative Datum, but each frame's ties go straight from local to global coordinates: vote the signed permutation, scale and offset per frame, then trilaterate the beacon. |
| 32 | Drifted Public Clocks | Quadratic clock fits through exact rational triples, then invert the targets. |
| 32, 58 | Single-Pass Itinerary | Held–Karp over subsets with precedence; greedy lexicographic reconstruction. |
| 33 | Residue Chronicle | Calibrate each channel's affine map, then random CRT subsets until the value fits under the bit limit and its SHA-256 matches. |
| 33 | Drift Register | Per-device `raw = g·t + b + ⌊t/q⌋`, voted over (g, q); invert events, sort. |
| 34 | Scarred Inscription | Find the string within edit distance 2 of all its noisy copies by local search over a median string, checked by CRC. |
| 34, 57 | Red Dispatch: Shared Rig | Assign two jobs per crew with a shared-rig time constraint: branch and bound with a memoised lower bound, lexicographic tie-break. |
| 35 | Prism Matrix | Vote the channel permutation, RANSAC the 6×6 affine map mod 31, invert with chaining on the previous canonical output, check the CRC. |
| 35, 45 | Adjacent Powers | Probes give p(a) = b directly; invert. |
| 36, 44 | Anonymous Scans | For each scan, signed permutation + translation by voting over every local×global pair. |
| 36, 49 | Phase Mesh | Phase differences on a complete graph mod p: vote through two-hop paths, then refine. |
| 37 | Polyform Foundry | Exact cover (Algorithm X) over the anchored placements of each piece. |
| 37, 39 | Blackout Timetable | Infer each gate's period, phase and span from noisy observations, then run the same multi-constraint route search as Violet Transit. |
| 38, 54 | Copper Ledger: Split Settlement | Clock-offset votes, dedupe, match payments to credits in time order per (terminal, auth, rate, amount), then replay balances and diff against reported closes. |

### Ones worth a closer look

Broken Telegraph (stage 6) gives a canonical Huffman codebook with some code lengths erased, plus a transmission with two burst errors, interleaved across 4 lanes. There's no clever shortcut. I tried every assignment of the missing lengths and every burst position inside the stated windows, de-interleaved, decoded, and let the CRC choose. The search space turns out to be small enough.

Glass Orchard (stage 6) hides data in the least significant bits of BMP plates, read through a coordinate grid you have to find yourself. The reference plate contains three coloured fiducials. I tried every triple where the two edge vectors are perpendicular, axis-aligned and the same length, read the LSB of exposed XOR reference on a rotating colour channel, and kept the frames whose CRC checked. Three frames joined together give the message.

Field of Mirrors (stage 23) was the most fun. Each row gives an unordered pair of values from two polynomials P and Q at a tagged x. With unordered pairs you can't fit P and Q directly, but the sum P+Q and the product P·Q don't depend on order. I fitted both with RANSAC to get past the corrupt rows, then took the polynomial square root of the discriminant (P+Q)² − 4PQ = (P−Q)² to pull P and Q apart.

Violet Transit and Blackout Timetable are routing puzzles with a lot of rules at once: checkpoints in order, a one-time permit discount, colour-change fees, energy and risk budgets, gates with curfews, and a deadline. I ran a label-setting Dijkstra over (node, checkpoint progress, permit used, last colour, colours seen), with Pareto pruning on arrival time, energy and risk. Using (toll, time, path) as the heap key gives the lexicographic tie-break for free.

## The stage that held me up

Everything went smoothly until stage 30, which wouldn't decrypt. That meant one of stage 29's answers was wrong, and neither record had an answer hash to check against.

The suspect was Relative Datum. Its answer ends with a list of "corrupted range IDs". My solver had found the true beacon, which matched 17 stations. Of the remaining 18 stations, 15 pointed consistently at a fake beacon and 3 had simply been altered. I'd submitted only the 3 altered ones as "corrupted". The other reading is that anything that isn't a genuine range counts as corrupted, all 18 of them. The next stage's decryption works as an oracle, so I tried both. Only the 18-ID version produced valid zlib. I kept that interpretation for the later datum puzzles too, and it held.

After that the chain ran through to stage 61, which inflates to:

```
BYPASS_CTF{palimpsest_index_3728eedc6adafdd0ff6359cb547e105e}
```

## Running the solver

Everything is in one file, `palimpsest_solve.py`: the dispatch recovery, the vault driver, and all 75 puzzle solvers.

```
pip install numpy ortools
python3 palimpsest_solve.py Palimpsest_Index.img
```

The full chain takes a little over a minute. The unpacked stage files go to `./work_palimpsest/` if you want to look at individual puzzles.
