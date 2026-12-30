# Winter Protocol (200 pts)

Author: jasuskixd
Flag: `BYPASS_CTF{winter_protocol_ab5a310c75cfd31b3c68c296e79018fb}`

> An isolated settlement prepared a last evacuation plan before a brutal winter. Only a fragmented computational register survived.

The file is a 1.5 MB text file with 56 lines. Line 1 is a JSON header: a spec, a routing puzzle and a table of glyphs. Lines 2 to 56 each look like `seq|<base85 blob>`. The header explains the rest. You solve the routing puzzle to get a dispatch key, which decrypts stage 1. From then on each stage is keyed by the answers to the previous one, and stage 55 holds the flag. That's 108 puzzles in a strict chain.

## Getting the dispatch key

The header has 57 layers of edges, each written `[from, to, cost, reward]`, and a budget of 228. You start at node 0, take exactly one edge per layer, and maximise total reward within the budget. Ties go to the lexicographically smallest node sequence. Reading `glyphs[layer][node]` along the chosen path spells the key.

It's a straightforward DP. I memoised `g(layer, node, budget_left)` as the best reward still reachable, then walked forward from layer 0, each time taking the smallest next node that still reaches the optimum. That greedy walk is what gives the lexicographic tie-break.

```
DISPATCH-F9079D285EC075D731C6DBD159CC7C484DFD95E70E09F47C
```

## The stage chain

```
stage_n = zlib( base85(line_n) XOR SHAKE256("WP" || u32be(n) || answers_{n-1}) )
```

Each stage decrypts to JSON with two `cases`. A case has a record title, a specification that pins down the exact answer format, and `observations`: evidence files given as JSON, base64 binaries (WAV audio, raw int16 captures) or text. The two answers are joined with a newline to form the next stage's key.

With 54 stages to get through, I wrote a driver instead of doing them by hand. It decrypts a stage, writes each case's evidence into its own folder, runs the solver for that title, and chains the answers. Many cases include an `answer_sha256`, so a wrong answer usually shows up right away. Otherwise the next stage refuses to inflate, which is just as clear.

The 108 puzzles break down into 94 types. Some are pure algorithms, like routing, scheduling, knapsacks and exact cover. Others are reverse engineering, like learning an unknown cipher, VM or encoder from calibration samples. A few are signal processing on raw audio or radio-style captures.

### The puzzles

| Stages | Puzzle | What I did |
|---|---|---|
| 1 | Mosaic of Salt: Damaged Tesserae | Edge-matching jigsaw: all rotations, border-darkness masks, backtracking from the anchor tile. |
| 1 | Carry Cipher | `c = a·x + b + S` with state `S ← 3S + 5x + c`. Get a and b+S0 from first symbols, brute S0, decrypt. |
| 2 | Network Projection | Vote the label permutation, then RANSAC each node's 0/1 neighbour vector from probe sums. |
| 2, 48 | Road Time Audit | CP-SAT: edge times in range, itinerary totals with exactly k false. |
| 3 | Factory Interlock | Job shop: iterative deepening on makespan with DFS and memoised dead states; returns the lexicographically first schedule. |
| 3 | Quiet Carrier: Overlapping Frames | Pilot run lengths give the chip timing (base 3, +1 every 19th chip). For each code and start, despread, check the sync, de-interleave, Hamming(7,4), check the CRC. |
| 4 | Mixed Radix | Digit permutation from probes, then mixed-radix reconstruction. |
| 4 | Adjacent Powers | Probes give p(a) = b directly; invert. |
| 5 | State Echo | Mealy inference with CP-SAT element constraints; the second output of each trace is untrusted. |
| 5 | Black Pendulum: Phantom Clock | Vectorised brute force over (x0, v0, divisor) with the floor-division update, then vote the gain, bias and clock shift. |
| 6 | Sealed Cargo | Bin packing with conflicts: iterative bin count, canonical lexicographic subset generation. |
| 6, 51 | Violet Transit: Curfew Network | Label-setting Dijkstra over (node, checkpoint progress, voucher, last colour, colour mask) with Pareto pruning on time, energy and risk. |
| 7 | Differential Stream | The chunk key is `(prev_crc ^ seq·41) & 255`. Undo the XOR-delta, check the CRC, follow the CRC chain to the terminal. |
| 7 | Walking Survey | All 8 move-direction mappings × start cells; exactly k terrain mismatches. |
| 8 | Interference Spectrum | Graph colouring with per-colour costs: DFS with a suffix lower bound. |
| 8 | Residue Chronicle | Calibrate each channel's affine map, then random CRT subsets until the value fits under the bit limit and its SHA-256 matches. |
| 9 | Glass Orchard: False Plates | Find fiducial triples forming an orthogonal grid, read LSB XOR exposed/reference on rotating channels, check frame CRCs. |
| 9, 52 | Weighted Syntax | Weighted CKY. The best serialised tree per span is safe because serialisations are prefix-free. |
| 10 | Two Half-Rounds | Two Feistel half-rounds on nibbles: read F and G off the probes and undo both. |
| 10 | Numbered Shares | Recover share x from its two tags, then RANSAC Reed–Solomon. |
| 11 | Orphan Recurrence | Order-9 recurrence fitted from the authentic streams, run backwards from the 24 terminal values to the start of the length-120 stream. |
| 11, 51 | Prism Matrix | Vote the channel permutation, RANSAC the 6×6 affine map mod 31, invert with chaining on the previous canonical output, check the CRC. |
| 12 | Matching Vault | Learn the signature transform (each target column = ±source column + offset) from calibration pairs, then match. |
| 12, 53 | Oblique Datum | General integer affine frames (3-point RANSAC), then 2-D trilateration. |
| 13 | Sequence Alignment | Edit-distance DP with costs, lexicographic op string (D < I < M). |
| 13, 49 | Projection Calc | CP-SAT over cell values with soft measurement constraints (exactly k false). |
| 14 | Phantom Choir: Detuned Pilot | L−R cancels the decoys. Pilot bursts give the 41/40 clock stretch; demodulate 4×8 dual tones with alternating durations, checked by the base-32 CRC. |
| 14 | Unglossed Register | Segment compounds by constraint propagation over lexeme lengths 2–4 with a prefix-free check, then decode the long inscription. |
| 15 | Twofold Inventory | Meet-in-the-middle over (mass, flux, class-count vector). |
| 15 | Sable Grammar: Fractured Dialects | Parse word order and affixes by tense (`um`/`es`/`ak`) and number (`or`/`il`), vote the roots from glosses, translate the queries. |
| 16 | Causal Order | CP-SAT with precedence and group sum constraints, enumerating solutions until the order CRC matches. |
| 16 | Rotated Bit Bus | 32-bit bus: vote the source bit and polarity of each output line. |
| 17 | Reservoir Relay | Min-cost flow (OR-Tools). |
| 17 | Reordered Alphabet | Build the scrambled-Base32 alphabet from examples, join the CRC-valid records in order, Base32-decode. |
| 18 | Phase Mesh | Phase differences on a complete graph mod p: vote through two-hop paths, then refine. |
| 18 | Signed Road Register | Signed distance constraints with false edges: random spanning trees, keep the one with the fewest violations. |
| 19 | Cold Constellation: Twin Plates | Similarity transform with optional reflection, from fiducial pairs as complex numbers, least-squares refit, match within tolerance. |
| 19 | Spectrum Card | Learn the 32-symbol two-tone codebook from training (624/640 clock), search the duration delta and start, check the CRC. |
| 20 | Mutual Preference | All permutations; keep stable matchings, take the minimum cost. |
| 20 | Fragmented Seating | Backtracking over seat assignments. |
| 21 | Sparse Quadratic Instrument | RANSAC the full 29-term quadratic over F257 with exactly 18 false rows. |
| 21 | Archive of Echoes: Broken Directory | Blocks come in two header layouts with XOR+RLE encoding. I decode both and keep the CRC-valid ones, then backtrack the CRC-linked order to the archive SHA-256. |
| 22 | Fracture Plane | Interval DP storing (cost, sorted diagonal list). |
| 22 | Perspective Survey | RANSAC homography with exact `Fraction`s, then a grid search for the photographed point. |
| 23 | Balanced Severance | Balanced graph cut with quotas: brute force over subsets that contain vertex 0. |
| 23 | Resonance Kernel | RANSAC the integer FIR kernel and bias, try every recording rotation, run the inverse filter, check the CRC. |
| 24 | Line of Sight | Pairwise exact ray intersections; keep the point that exactly the stated number of rays pass through going forward. |
| 24 | Ghost Instrument: Coupled Sensors | Vote the feature permutation and gain/bias, RANSAC the integer linear model, report bad rows from both instruments. |
| 25 | Feedback Alphabet | `c[i] = m[i] + k[i mod P] + a·c[i−1] mod 251`. Search a and P, majority-vote the key stream (one calibration cell is wrong). |
| 25 | Circular Bloom: Repeated Islands | De Bruijn assembly of a circular genome from canonical k-mer counts, Eulerian-circuit enumeration, paired bridges to disambiguate. |
| 26 | Ivory Mosaic: Missing Runs | Nonogram with erased runs: enumerate line patterns, then CP-SAT table constraints plus quadrant and diagonal sums. |
| 26 | Locked Circuit: Clockwork Labyrinth | Dijkstra over (pos, keys picked, doors opened, switch bits, time mod 5) with (time, move string) priority, so the lexicographic tie-break comes out exact. |
| 27 | Projective Alphabet | A Möbius map over F257 ∪ {∞}. RANSAC a 3-point fit, invert. |
| 27 | Erased Stripes | RAID-style stripes: rebuild the one missing lane per stripe with XOR parity, then check the archive SHA-256. |
| 28 | Lane Permutation | For each output lane, vote for (source lane, XOR key) from the calibration pairs, then re-interleave and check the archive SHA-256. |
| 28, 50 | Cipher Cages | CP-SAT. |
| 29 | Serpentine Film | Unmask each row (mask XOR 17), reverse the odd rows, index into the alphabet. |
| 29, 50 | Feedback Cell | Vote (a, b) from probe pairs, run `S ← aS + b·in` backwards from the terminal. |
| 30 | Congruence Matrix | Per-prime RANSAC linear solve, then CRT per unknown. |
| 30 | Interaction Ghost | For each feature pair, RANSAC a linear model plus one interaction term; the right pair leaves exactly k bad rows. |
| 31 | Meridian Ash: Broken Datum | Like Relative Datum, but each frame's ties go straight from local to global coordinates: vote the signed permutation, scale and offset per frame, then trilaterate the beacon. |
| 31, 54 | Blackout Timetable | Infer each gate's period, phase and span from noisy observations, then run the same multi-constraint route search as Violet Transit. |
| 32 | Threefold Budget | 3-D knapsack with CP-SAT: optimum first, then fix items in id order to get the lexicographic selection. |
| 32, 49 | Unwritten Parities | Grid bits from parity constraints: a linear system over GF(2). |
| 33 | Stripe Morgue | Reed–Solomon over the card's field. In each group, find the degree-k fit that exactly 2 shards disagree with; those are the corrupt shard IDs. Then decode the length-prefixed, CRC-framed chunks. |
| 33, 52 | State Bus | Mealy table from probes; invert the output sequence. |
| 34 | Residue Mirror | Roots of `x² − s·x + prod` mod each prime, filtered by tags, then CRT. |
| 34 | Trajectory Forge | Constant acceleration from an anchored start: enumerate per-axis (v, a) that hit frame 1 and check every frame. |
| 35 | Polyform Foundry | Exact cover (Algorithm X) over the anchored placements of each piece. |
| 35 | Relative Datum | Signed-permutation, scale and offset per frame, chained by BFS from the global frame; beacon by RANSAC linearised trilateration. All non-genuine ranges count as corrupted. |
| 36 | Root Register | Evaluate the polynomial over all of F_p with vectorised Horner. |
| 36 | Fractional Press | Exact arithmetic decoding with `Fraction` over the given weights, checked by CRC. |
| 37 | Drift Register | Per-device `raw = g·t + b + ⌊t/q⌋`, voted over (g, q); invert events, sort. |
| 37 | Exponent Ledger | Discrete log of each channel's exponent base 3 mod 65537, then `m = t^(e⁻¹ mod 65536)`. |
| 38 | Hidden Dendrite | Mode of the replicated heights, then single linkage merged level by level. |
| 38 | Split Codeword | RANSAC a monic degree-9 fit with exactly 5 bad residues, then find its 9 roots. |
| 39 | Scarred Inscription | Find the string within edit distance 2 of all its noisy copies by local search over a median string, checked by CRC. |
| 39 | Anonymous Scans | For each scan, signed permutation + translation by voting over every local×global pair. |
| 40 | Circular Multiplication | Circulant convolution over F257: RANSAC the kernel, solve the circulant system. |
| 40 | Trellis Echo | Vote each channel's mask and polarity from training, then hard-decision Viterbi with a zero-terminated tail, checked by CRC. |
| 41 | Composite Register | Row-wise affine fit over F257 (RANSAC), invert block by block. |
| 41 | Drifted Public Clocks | Quadratic clock fits through exact rational triples, then invert the targets. |
| 42 | Serial Operators | One affine map per letter (voted), applied backwards along the program. |
| 42, 53 | Triangular Function | Bit i = x_i ⊕ const ⊕ linear(lower bits) ⊕ x_a·x_b. Try each pair (a,b) and solve the linear part over GF(2), then decode bit by bit from the bottom. |
| 43 | Coupled Placement | QAP by branch and bound with a fixed-cost lower bound. |
| 43 | Anisotropic Survey | Optional axis swap, signed scales 2–6, offset by voting. |
| 44 | Latent Channel | Viterbi with lexicographic tie-break and a fixed terminal state. |
| 44, 48 | Subset Transcript | Meet-in-the-middle on (sum, cube-check, count). |
| 45 | Single-Pass Itinerary | Held–Karp over subsets with precedence; greedy lexicographic reconstruction. |
| 45 | Overlapping Export | Rotated, overlapping windows of a 101-cell ring. Undo each record's rotation and merge. |
| 46 | Red Dispatch: Shared Rig | Assign two jobs per crew with a shared-rig time constraint: branch and bound with a memoised lower bound, lexicographic tie-break. |
| 46, 54 | Copper Ledger: Split Settlement | Clock-offset votes, dedupe, match payments to credits in time order per (terminal, auth, rate, amount), then replay balances and diff against reported closes. |
| 47 | Last Logbook: Anonymous Media | Each entry is split across two media. I try every amber×obsidian pair against each header digest, follow parents from the terminal, and hash the joined text. |
| 47 | Column Cipher | A 7-wide transposition plus substitution. A column pair is consistent when its symbol map is a bijection, and that recovers the permutation and alphabet. |

### The signal puzzles

These were the most interesting part for me, because there's actual demodulation involved, not just parsing.

**Quiet Carrier: Overlapping Frames (stage 3).** The capture is raw int16 samples holding two spread-spectrum frames added on top of each other. A separate pilot file alternates sign on every chip, so its run lengths give the chip timing. Every chip is 3 samples long, except every 19th, which is 4. For each candidate spreading code and each start offset, I multiplied the capture by the code, summed over each bit, and checked the 16-bit sync word with both polarities. With the right code, the other frame averages out to noise. After that it's a column-major de-interleave, Hamming(7,4) correction, and a CRC check.

**Phantom Choir: Detuned Pilot (stage 14).** This one is stereo. Subtracting left from right cancels the decoy tones, which are identical in both channels, while the real signal survives. The pilot has two bursts that should be 640 and 800 samples long but measure 656 and 820, so the sample clock is stretched by exactly 41/40. I scaled every tone frequency by that factor, then demodulated 4×8 dual-tone symbols with alternating symbol lengths, checking against the sync string and a 7-symbol base-32 CRC.

**Spectrum Card (stage 19).** Training audio plays the 32 symbols in a known order, and from that I learned which two tones make up each symbol. The clock runs at 624/640 of nominal. On the real recording I searched over the duration difference between short and long symbols, the start offset, and which length comes first, until the sync and CRC both matched.

**Trellis Echo (stage 40).** A rate-1/3 convolutional code with 4 bits of memory, but the generator masks and output polarities are unknown. The training examples have sparse errors, so I voted each channel's mask and polarity across all of them. Then hard-decision Viterbi with a zero-terminated tail decodes the main stream, and the CRC confirms it.

### A few other favourites

**Locked Circuit: Clockwork Labyrinth (stage 26)** is a maze with consumable keys, doors that open for good, toggle switches, gates that need certain switch bits, slow terrain, and tiles you can only enter at certain times mod 5. I ran Dijkstra over (position, keys picked up, doors opened, switch bits, time mod 5) and used (time, move string) as the priority, so the first time it reaches the exit is both the fastest route and the lexicographically smallest one.

**Cold Constellation: Twin Plates (stage 19)** asks which catalog stars appear on a photographic plate that has been rotated, scaled, translated and possibly mirrored, with a second decoy plate mixed in. Treating coordinates as complex numbers makes a similarity transform just `z → a·z + b`, or `a·conj(z) + b` when the plate is mirrored. Any two fiducials fix the transform. I tried every pair of candidate stars, kept transforms where all five fiducials matched, refined with least squares, and counted matches within tolerance.

**Line of Sight (stage 24)** gives 3-D rays where 18 genuinely meet at one point and 14 meet at a decoy point. I intersected every pair of rays exactly using fractions, kept integer intersection points that lie forward along both rays, and looked for the point exactly 18 rays pass through.

## The bug that cost me time

Stage 12 wouldn't decrypt, so one of stage 11's answers was wrong. Neither one failed loudly. Prism Matrix decoded a message that matched its CRC exactly, which pointed the finger at **Orphan Recurrence**: an order-9 linear recurrence over F257, where you have to run the stream backwards from its final 24 values to recover its first nine.

The recurrence itself was right, since it fit all eleven authentic streams perfectly. The problem was my backward step. When stepping back one value, I solved the equation for an element I already had instead of the one before it. Each new oldest value has to come from

```
s_old = (s[8] − Σ_{i<8} c_i·s[7−i]) · c_8⁻¹   (mod 257)
```

where `s[0..8]` are the current oldest nine values. Once I fixed it, the answer matched its hash and the chain continued all the way through.

## Flag

Stage 55 decrypts to:

```
BYPASS_CTF{winter_protocol_ab5a310c75cfd31b3c68c296e79018fb}
```

## Running the solver

Everything is in `winter_solve.py`: the dispatch DP, the stage chain and all 94 puzzle solvers.

```
pip install numpy ortools
python3 winter_solve.py Winter_Protocol.txt
```

The full chain takes about two minutes. Most of that is the two audio puzzles, which brute-force their start offsets. Each case's evidence is saved to `./work_winter/`.
