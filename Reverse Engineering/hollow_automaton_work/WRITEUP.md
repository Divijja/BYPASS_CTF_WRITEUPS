# Hollow Automaton (200 pts), BYPASS_CTF

**Challenge author:** jasuskixd

> An abandoned FEDRA controller still holds the remnants of its final operation. Its operator disappeared before the system could be shut down.

**Flag:** `BYPASS_CTF{hollow_automaton_02be89f94ee7acaa85671ca7c3b50e9f}`

## Summary

The single file, `Hollow_Automaton.cvm`, has two stages:

1. A custom 80-cell virtual machine. Reversing its program gives a "dispatch" string.
2. A chain of 55 encrypted records. The dispatch opens record 1, and each record's puzzle answers form the key to the next. Records 1 to 54 hold 108 puzzles of 94 different kinds. Record 55 is the flag.

Tools: Python 3, NumPy, OR-Tools (CP-SAT), SymPy.

## 1. First look

`file` only says `data`, but the hex dump starts with `CVM3HEAD`. The layout is a `CVM3` magic followed by `tag (4 bytes) | length (u32 BE) | body` sections:

| Tag | Bytes | Contents |
|---|---|---|
| `HEAD` | 383 | Plain-text description of the machine |
| `ASMB` | 288 | 48 assembler examples: logical 3 bytes to physical 3 bytes |
| `TRCE` | 17165 | 100 execution traces |
| `PROG` | 19500 | 6500 physical instructions |
| `TERM` | 80 | Exported final state |
| `ARCI` | 418 | JSON describing the encrypted archive |
| `ARCV` | 1614328 | 55 encrypted records |

`HEAD` is effectively the manual: 80 byte cells, seven operations (XOR, ADD, ROL, SWAP, MIX, MUL, XORMIX), and a starting frame of the form `CV | length:u8 | data | crc32be | padding`. So the job is to run `PROG` backwards from `TERM`. Three things stand in the way: the instruction encoding, the opcode numbering and the export format.

## 2. Stage 1: the virtual machine

### 2.1 Instruction encoding

XORing the logical and physical columns of `ASMB` shows that each physical byte is one logical field XORed with a fixed mask, in reverse order:

```
b      = phys[0] ^ 0x9f
a      = phys[1] ^ 0xa3
opcode = phys[2] ^ 0x5c
```

46 to 47 of the 48 rows agree with each mask, so I took the majority value.

### 2.2 The export layer

My first attempt numbered the opcodes in the order `HEAD` lists them and replayed the traces. All 100 failed, with essentially every cell wrong, including cells that no instruction touched. That meant the exported state is not the raw state.

Testing every (output cell, state cell) pair across the traces showed

```
export[k] = state[perm[k]] ^ const[k]
```

with `perm` a permutation of the 80 cells. This can be recovered by majority vote even while the opcodes are still wrong, because each trace runs only a few instructions and most cells stay untouched.

### 2.3 Opcode numbering

With the export layer removed, the only cells that still disagreed were the ones named by instructions. So the opcode numbers are shuffled. There are only 7! = 5040 assignments, and exactly one satisfies all 100 traces:

| Number | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Operation | ROL | ADD | MUL | MIX | XOR | XORMIX | SWAP |

### 2.4 Running it backwards

`TERM` uses the same export layer, so I undid that first and then applied the 6500 instructions in reverse order:

| Operation | Inverse |
|---|---|
| `a ^= b` | same |
| `a += b` | `a -= b` |
| rotate left by `b` | rotate right by `b` |
| swap cells `a`, `b` | same |
| `a += cell[b]` | `a -= cell[b]` |
| `a *= 2b+1` | multiply by the inverse of `2b+1` mod 256 |
| `a ^= cell[b]` | same |

The two cell-to-cell operations would not be reversible with `a == b`, but the program never does that.

The initial state is a `CV` frame with a valid CRC32:

```
DISPATCH-152035707A662EA746BBDF89044EC6E2688DB81D7845FC40
```

The full stage 1 solver is in `stage1.py`.

## 3. Stage 2: the record chain

`ARCI` describes the archive. Each `ARCV` entry is `u32 length | ciphertext`, and record `n` (1-based) is decrypted like this:

```python
key   = hashlib.shake_256(b"HA" + n.to_bytes(4, "big") + previous.encode()).digest(len(ct))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, key)))
```

`previous` is the dispatch for record 1, and after that it is the canonical answers of the record before, joined with `\n`. The plaintext is `CVM4` followed by `SPEC` (the puzzle statement) and `DATA` (JSON) sections.

There is no way to skip ahead: every key depends on exact answers to the record before. The upside is that the chain checks itself. A wrong answer, even by one character, makes `zlib` fail with "incorrect header check" on the next record.

### A mistake worth avoiding

Record 1 decrypted, I solved the route puzzle in it, and record 2 refused to open. I swept paths, costs and formats before finding the real problem: **each record holds two puzzles**. My parser stored sections in a dictionary keyed by tag, so the second `SPEC`/`DATA` pair silently overwrote the first. The key is both answers joined by a newline.

### Approach

I wrote one solver function per puzzle title and a driver (`main.py`) that decrypts a record, dispatches each puzzle to its solver, caches the answers and moves on. When it met an unknown title it printed the statement and stopped. Several kinds repeat in later records, and everything from record 48 onward reused solvers I already had.

A few techniques covered most of the puzzles:

- **RANSAC with modular Gaussian elimination** for linear systems with false observations.
- **Berlekamp–Welch** for polynomials with corrupted points.
- **Try every opcode assignment** (usually 5040 or fewer) and test it on the traces, then run the program backwards.
- **Majority voting** to recover permutations, masks and clock offsets from noisy calibration.
- **CP-SAT** for constraint and optimisation puzzles, fixing variables one at a time when a lexicographic tie-break was required.
- **Using the supplied CRC32 or SHA-256** to pick among candidates.

## 4. The one ambiguous puzzle: Relative Datum (record 45)

The puzzle gives 35 range readings: 17 from the true beacon, 15 from a coherent decoy and 3 altered. The answer asks for the "corrupted range IDs". I first listed only the 3 altered ones, and record 46 would not open. The expected list is **all 18 readings that disagree with the true beacon**, decoys included.

## 5. The flag

Record 55 is only 69 bytes and has no `CVM4` wrapper. Decrypting it with the answers from record 54 and inflating it gives the flag directly:

```
BYPASS_CTF{hollow_automaton_02be89f94ee7acaa85671ca7c3b50e9f}
```

## Reproducing

From the solver folder:

```powershell
python -I stage1.py ..\Hollow_Automaton.cvm
```

```powershell
python -I p.py ..\Hollow_Automaton.cvm
```

```powershell
python -I -X utf8 main.py
```

The first prints the dispatch, the second extracts the sections, and the third walks the chain and prints the flag. Delete `ans.json` first to solve everything again instead of using the cached answers; a full run takes a little over a minute.

## Appendix: all 94 puzzle types

"Record" is where each type first appears.

| Record | Puzzle | Method |
|---|---|---|
| 1 | Ivory Mosaic: Missing Runs | CP-SAT with a table of valid patterns per line |
| 1 | Blackout Timetable | Brute-force each gate's period, phase and span, then best-first route search |
| 2 | Copper Ledger: Split Settlement | Recover clock offsets, deduplicate, match payments in order, replay balances |
| 2 | Exponent Ledger | Brute-force discrete logs, invert the exponents |
| 3 | Physical Instruction Bus | Vote on field order and mask, try 4! opcode maps, reverse |
| 3 | Sparse Quadratic Instrument | RANSAC over F257, 29 unknowns |
| 4 | Last Logbook: Anonymous Media | Match SHA-256 header digests, walk the parent chain |
| 4 | Network Projection | Vote on the permutation, CP-SAT for the edges |
| 5 | Adjacent Powers | The probe columns give the permutation directly |
| 5 | Reservoir Relay | Min-cost flow |
| 6 | Causal Order | CP-SAT, enumerate until the CRC32 matches |
| 6 | Mosaic of Salt: Damaged Tesserae | CP-SAT over tile and rotation with edge compatibility |
| 7 | Polyform Foundry | Exact cover in CP-SAT |
| 7 | Overlapping Export | Undo rotations and stitch fragments |
| 8 | Hidden Dendrite | Mode of the replicates, then single-linkage merging |
| 8 | Residue Chronicle | Fit each channel, then CRT excluding 5 bad channels |
| 9 | Textile Codec | Undo run-length, move-to-front and BWT, follow the CRC chain |
| 9 | Projection Calc | CP-SAT with exactly 7 violated equations |
| 10 | Two Half-Rounds | Each probe reveals one entry of F and one of G |
| 10 | Rational Refraction | Berlekamp–Welch for a rational function |
| 11 | Quiet Carrier: Overlapping Frames | Chip timing from the pilot, correlate the sync, Hamming decode |
| 11 | Black Pendulum: Phantom Clock | NumPy brute force over the initial state and divisor |
| 12 | Broken Telegraph: Lost Codebook | Brute-force the missing code lengths and both bursts |
| 12 | Trellis Echo | Fit the masks, then Viterbi |
| 13 | Unwritten Parities | GF(2) elimination |
| 13 | Triangular Function | Bit by bit: try each product pair, solve over GF(2) |
| 14 | Circular Multiplication | Solve for the kernel, then for the plaintext |
| 14 | Postfix Scriptorium | Try all 6! operator maps |
| 15 | Drift Register | Brute-force gain and period, vote on bias |
| 15 | State Bus | Invert the state table |
| 16 | Serial Operators | Two points fix each affine map, then invert |
| 16 | Serpentine Film | Undo row reversal and mask |
| 17 | Root Register | Evaluate every field element |
| 17 | Frozen Recurrence | RANSAC for the coefficients |
| 18 | Residue Mirror | Pick each root using the tags, then CRT |
| 18 | Trajectory Forge | Brute-force velocity and acceleration |
| 19 | Fractional Press | Arithmetic decoding with exact rationals |
| 19 | Twofold Inventory | Meet in the middle |
| 20 | Glass Orchard: False Plates | Locate the fiducials, extract bits, keep CRC-valid frames |
| 20 | Sable Grammar: Fractured Dialects | Split role prefixes and tense suffixes, build a lexicon |
| 21 | Feedback Cell | Solve for `a` and `b`, run backwards |
| 21 | Mutual Preference | Enumerate 9! matchings, keep stable ones |
| 22 | Coupled Placement | Exhaustive 11! search in NumPy |
| 22 | Parity Cathedral: Twin Choirs | Berlekamp–Welch on sum and product, polynomial square root |
| 23 | Scarred Inscription | Edit-distance search checked by CRC32 |
| 23 | Binary Lattice | Walsh–Hadamard transform per output bit |
| 24 | Carry Cipher | Brute-force `a` and `b` |
| 24 | Nonlinear Parity | RANSAC over GF(2) for degree-2 functions |
| 25 | Integer Lifts | Reverse the updates with big integers |
| 25 | Archive of Echoes: Broken Directory | Try both header layouts, follow the CRC chain |
| 26 | Composite Register | RANSAC per output coordinate |
| 26 | Congruence Matrix | RANSAC per prime, then CRT |
| 27 | Mixed Radix | Recover the digit permutation |
| 27 | Single-Pass Itinerary | Bitmask DP with precedence |
| 28 | Weighted Syntax | CYK parsing with a tie-break |
| 28 | Phase Mesh | Iterative majority voting |
| 29 | Unglossed Register | Backtracking over a prefix-free code |
| 29 | Split Codeword | Berlekamp–Welch, then find roots |
| 30 | Threefold Budget | CP-SAT with greedy lexicographic fixing |
| 30 | Fracture Plane | Interval DP triangulation |
| 31 | Column Cipher | Backtrack over the column permutation |
| 31 | Predicate Machine | Try 4! modulus maps, reverse |
| 32 | Feedback Alphabet | Brute-force period and feedback, vote on the key |
| 32 | Ghost Instrument: Coupled Sensors | RANSAC candidates that match both rejection counts |
| 33 | Sequence Alignment | Edit-distance DP |
| 33 | Clockwork Oracle: Scrambled Register Bus | Filter 7! opcode maps, recover the export order, reverse |
| 34 | Sheared Codebook | Vote on bit order and polarity, Hamming correct |
| 34 | Balanced Severance | Enumerate all partitions |
| 35 | Subset Transcript | Meet in the middle |
| 35 | State Echo | Infer next states by voting |
| 36 | Cipher Cages | CP-SAT |
| 36 | Interference Spectrum | CP-SAT with lexicographic fixing |
| 37 | Spectrum Card | DFT tone detection with clock correction |
| 37 | Halfword Machine | Try 7! opcode maps, reverse |
| 38 | Factory Interlock | Branch and bound |
| 38 | Noncommuting Operations | Identify each update rule, reverse |
| 39 | Resonance Kernel | RANSAC the filter, try each rotation, invert |
| 39 | Anonymous Scans | Try 48 signed permutations, vote on translation |
| 40 | Numbered Shares | Recover x values, then Berlekamp–Welch |
| 40 | Packed Oracle | Vote on packing, then as Clockwork Oracle |
| 41 | Rotated Bit Bus | Vote per output bit |
| 41 | Stripe Morgue | Berlekamp–Welch per column |
| 42 | Projective Alphabet | Fit the Möbius map from 3 points |
| 42 | Field of Mirrors | Find the prime and tag map, then as Parity Cathedral |
| 43 | Latent Channel | Viterbi-style DP |
| 43 | Reversible Loom | Brute-force rule and rotation, rewind |
| 44 | Fragmented Seating | CP-SAT |
| 44 | Red Dispatch: Shared Rig | CP-SAT over task pairs with a shared resource |
| 45 | Relative Datum | Vote on frame transforms, RANSAC trilateration |
| 45 | Locked Circuit: Clockwork Labyrinth | Shortest path over position, keys, doors, switches and time |
| 46 | Phantom Choir: Detuned Pilot | Left minus right, DFT per symbol, CRC32 |
| 46 | Interaction Ghost | Try all 15 feature pairs with RANSAC |
| 47 | Matching Vault | Vote on the axis transform, match 4 of 5 channels |
| 47 | Prism Matrix | Vote on the bus order, RANSAC the affine map, undo chaining |
