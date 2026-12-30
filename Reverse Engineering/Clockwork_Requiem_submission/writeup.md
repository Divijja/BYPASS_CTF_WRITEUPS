# Clockwork Requiem writeup

Dec 27, 2026 · King Adhi

## The challenge and first look

**Clockwork Requiem** (250 points, by jasuskixd) gives one file, `Clockwork_Requiem.cvm`, and the flag format `BYPASS_CTF{...}`. The file is a custom container, so I had to work out its layout before anything else.

`file` only reported `data`, so I opened it in `xxd`. It starts with the magic `CVM3`, followed by chunks of the form `tag (4 bytes) | length (u32 big-endian) | body`. A short parser walked all of them:

```python
import struct
d = open('Clockwork_Requiem.cvm', 'rb').read()
p, S = 4, {}
while p + 8 <= len(d):
    n = struct.unpack('>I', d[p+4:p+8])[0]
    S[d[p:p+4]] = d[p+8:p+8+n]
    p += 8 + n
```

| Chunk | Size in bytes | Contents |
| --- | --- | --- |
| `HEAD` | 383 | Plain-text description of the VM |
| `ASMB` | 288 | Assembler examples, logical to physical |
| `TRCE` | 17,165 | 100 execution traces |
| `PROG` | 19,500 | 6,500 three-byte instructions |
| `TERM` | 80 | Exported final cells |
| `ARCI` | 418 | JSON describing the archive encryption |
| `ARCV` | 664,439 | 61 encrypted records |

`HEAD` says the machine has 80 byte cells, seven operations (XOR, ADD, ROL, SWAP, MIX, MUL, XORMIX), and an initial frame of `CV | length | data | crc32 | padding`. The goal of the first stage was therefore to run `PROG` backwards from `TERM`.

## Stage 1: reversing the VM

The 100 traces were the key: they let me test every guess about the instruction set. Each trace holds a count, 80 cells before, up to five instructions, and 80 exported cells.

**Operand encoding.** Comparing the logical and physical triples in `ASMB` showed a physical instruction `[p0, p1, p2]` decodes as `a = p0 ^ 0x75`, `op = p1 ^ 0x9e`, `b = p2 ^ 3`. A few `ASMB` rows do not fit this, so I did not trust that table further.

**Export transform.** Even cells no instruction touched had changed, so the output was scrambled. Testing each output cell against each input cell showed a permutation plus a per-cell XOR: `export[k] = state[perm[k]] ^ c[k]`. Majority voting over the traces recovered both `perm` and `c`.

**Opcode order.** My first assumption, that the opcodes follow the order listed in `HEAD`, was wrong: the mismatches were exactly on the instruction targets. Working out what each opcode did to its target gave the real order:

| `op` | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Operation | SWAP | ROL | ADD | MIX | XORMIX | MUL | XOR |

With this, all 100 traces matched exactly.

**Running it backwards.** Every operation is invertible: ADD subtracts, ROL rotates the other way, and MUL uses the inverse of `2b+1` mod 256. I undid the export on `TERM`, then applied the inverses of all 6,500 instructions in reverse order. The result was a valid `CV` frame with a matching CRC32:

```
DISPATCH-9927B37413FDF6BD03939E75862524944384AA9E80D74667
```

## Stage 2: the 61-record archive chain

The dispatch string unlocks a chain of 61 records, where each record's answers form the key to the next. `ARCI` gives the recipe:

```python
key   = hashlib.shake_256(b'CR' + struct.pack('>I', seq) + previous.encode()).digest(len(ct))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, key)))
```

`previous` is the dispatch for record 1, then the previous record's answers joined by newlines. `ARCV` is a list of `u32 length | ciphertext` entries.

**The snag.** Record 1 decrypted and my first answer matched its hash, but record 2 would not open. My parser had kept only one `SPEC`/`DATA` pair per record, and there are two. Records 1 to 60 each hold two puzzles, so the key needs both answers in printed order.

**Workflow.** I wrote a runner that decrypts a record, dispatches each puzzle to a solver by its title, checks `answer_sha256` where one is given, caches the answer and moves on. When it met a new title, it stopped and printed the puzzle. I then wrote the solver and reran it. That came to 120 puzzles of 79 types. Once I had covered the types, later repeats solved themselves.

| Family | Examples | Technique |
| --- | --- | --- |
| Fitting with bad data | Split Codeword, Numbered Shares, Rational Refraction, Composite Register | Random-sample consensus: solve from a random subset mod p, keep the model that leaves the stated number of outliers |
| Small virtual machines | Packed Oracle, Scrambled Register Bus | Try all 7! opcode assignments against the traces, then run the program backwards |
| Optimization | Interference Spectrum, Single-Pass Itinerary, Threefold Budget | Branch and bound, bitmask DP, or OR-Tools CP-SAT |
| File reconstruction | Textile Codec, Broken Directory, Erased Stripes, Stripe Morgue | Keep fragments that pass CRC, chain them by parent tags, verify the archive SHA-256 |
| Codes and ciphers | Trellis Echo, Lost Codebook, Sheared Codebook | Viterbi, burst-error search, Hamming correction |
| Signals | Overlapping Frames, Spectrum Card | Correlation despreading and dual-tone detection with timing recovery |
| Logic and exact cover | Polyform Foundry, Cipher Cages, Fragmented Seating | Backtracking, choosing the most constrained choice first |

**Mistakes worth noting.** Numbered Shares failed until I read the garbled position formula as `x^3 + 3x`. In Blackout Timetable I charged a color-change fee on the first edge, which the rules say is free. Column Cipher's hash mismatched until I stripped the trailing padding.

## Flag

Record 61 does not start with the `CVM4` puzzle header; it decrypts straight to the flag:

```
BYPASS_CTF{clockwork_requiem_f38c7f1ac5e4b2e2c79f95b27d2120c6}
```

Some puzzles had no hash of their own, but a wrong answer would have broken the next decryption key. Reaching record 61 therefore confirms the whole chain.

**What I took from it:** use the traces as ground truth over the descriptive tables, read the decrypted data in full before assuming its shape, and automate as soon as the puzzles start to chain.

## Running the solver

`solve.py` holds all the code in one file: the container parser, the VM stage, the shared helpers, the puzzle solvers and the archive chain. It needs Python 3.10 or later with `numpy` and `ortools`.

```
pip install numpy ortools
python solve.py Clockwork_Requiem.cvm
```

It starts from the challenge file alone and prints the dispatch string, each solved puzzle and then the flag.
