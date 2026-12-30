# Last Light Dispatch (200) — BYPASS CTF

**Category:** Network forensics / Misc
**Prompt:** *"The final exchange between two quarantine-zone relay stations was recovered from a damaged field recorder. Neither station answered again."*
**Flag:** `BYPASS_CTF{last_light_dispatch_bc8fe783552f2afacf5b184c5fdb749d}`

## TL;DR
The pcap is one UDP flow (53001 → 54001) sent entirely as IPv4 fragments. After reassembling the fragments, I found a custom transport with a JSON control message (`LDC3`) that documents the whole scheme. The `LDP3` packets carry a "dispatch" string, and the `LDA3` packets carry 55 chained, encrypted records. Each of records 1–54 holds two puzzles, and the answers to both are the key for the next record. Record 55 is the flag.

## 1. Reassembly (`r.py`)
Every frame is an IPv4 fragment. I grouped them by (src, dst, proto, IP ID), placed each piece by fragment offset and dropped incomplete datagrams (the last fragment still had the MF bit set). That left 2053 UDP datagrams:

| magic | count |
|---|---|
| `LDA3` | 2009 |
| `FILL` | 35 (noise) |
| `LDP3` | 8 |
| `LDC3` | 1 |

The single `LDC3` datagram is a JSON spec:
- stream cipher: `XOR SHAKE256("LL" || u32be(seq) || previous)`, then zlib inflate
- `previous` = the canonical record answers in printed order, joined by LF (record 1 uses the recovered dispatch)
- record encoding: `LNP3` magic + repeated `u32le length | JSON`
- frame layout for `LDP3`/`LDA3`: `magic:4 | sequence:u16be | part:u16be | total:u16be | len:u16be | payload | crc32be(over all preceding bytes)`
- `LDP3` uses sequence 0 and comes with a digest of the compressed dispatch (the anchor)

## 2. Framing (`s.py`) and the dispatch (`d.py`)
I parsed every `LDP3`/`LDA3` frame, dropped the ones whose CRC32 failed (the recorder is "damaged") and de-duplicated by (magic, sequence, part). All 55 `LDA3` records reassembled cleanly.

The dispatch (`LDP3`, sequence 0) had more than one CRC-valid candidate for some parts, so I tried every combination of parts and kept the one whose SHA-256 matches the anchor digest from `LDC3`:
```
DISPATCH-D8CB3FBE116CBED3C87543FE3C9C0D44580C54298F89AC54
```

## 3. Record chain
```
key_n   = SHAKE256(b"LL" || u32be(n) || prev).digest(len(record_n))
plain_n = zlib.decompress(record_n XOR key_n)     # LNP3 → [puzzle A JSON, puzzle B JSON]
prev    = answer_A + "\n" + answer_B
```
A wrong answer gives garbage that zlib rejects, so every step checks itself. Many puzzles also include an `answer_sha256` or CRC.

| # | Puzzle A | Puzzle B | Technique (A · B) |
|---|---|---|---|
| 1 | Latent Channel | Masked Parity Volume | Viterbi (min-cost HMM path) · voted byte permutation + mask, rebuilt erased byte from XOR parity |
| 2 | Fragmented Seating | Interference Spectrum | Brute force over 10! seatings with constraints · branch-and-bound graph 4-colouring with costs |
| 3 | Meridian Ash: Broken Datum | Broken Telegraph: Lost Codebook | Voted signed-perm/scale/translation per datum, lattice-point voting on squared ranges · canonical Huffman rebuild + burst search, CRC-checked |
| 4 | Projection Calc | Glass Orchard: False Plates | RANSAC least squares on the row/column totals + masks · BMP fiducials → grid, XOR-differential bits, CRC-valid frames reassembled |
| 5 | Clockwork Oracle: Scrambled Register Bus | Resonance Kernel | Brute force over the opcode mapping on the reversible VM traces, then ran the program backwards · RANSAC filter fit + inverse recurrence |
| 6 | Sealed Cargo | Unwritten Parities | Exact bin packing (lexicographic) · GF(2) linear solve |
| 7 | Residue Chronicle | Blackout Timetable | Affine residue vote + CRT · gate schedule fit + constrained route DP |
| 8 | Drift Register | Mosaic of Salt: Damaged Tesserae | Fit `gain·t+bias+⌊t/period⌋` per clock by voting, then inverted the events · 7×7 tile edge-matching backtracking |
| 9 | Coupled Placement | Overlapping Export | QAP branch-and-bound (C++) · undid the rotations and merged the overlapping fragments |
| 10 | Violet Transit: Curfew Network | Circular Multiplication | Pareto-label route DP · circulant kernel over F257 by vote, then deconvolved |
| 11 | Polyform Foundry | Numbered Shares | Anchored exact cover · Berlekamp–Welch decoding |
| 12 | Frozen Recurrence | Parity Cathedral: Twin Choirs | RANSAC linear recurrence mod p · split the two degree-7 polynomials |
| 13 | Rational Refraction | Mutual Preference | Rational interpolation with error locator mod p · Gale–Shapley stable matching |
| 14 | Packed Oracle | Exponent Ledger | Voted the 3-byte packing, then the VM solve · discrete log of each channel exponent from the calibration, then exponentiated the target by the inverse exponent mod 65536 |
| 15 | Perspective Survey | Scarred Inscription | Homography fit with outlier rejection · edit-distance neighbourhood intersection + CRC |
| 16 | Congruence Matrix | Prism Matrix | Robust modular linear solve, then CRT · output permutation vote + affine solve over F_p |
| 17 | Feedback Alphabet | State Echo | Solved the IV/key/feedback mod 251 · rebuilt the FSM from traces |
| 18 | Field of Mirrors | Postfix Scriptorium | Prime search consistent with the register tests · mapped the postfix operator tags by consistency |
| 19 | Ghost Instrument: Coupled Sensors | Trellis Echo | Robust integer affine fit · fitted the convolutional code taps, then decoded |
| 20 | Red Dispatch: Shared Rig | Sheared Codebook | Constrained scheduling search · undid the bit shear, then Hamming(7,4) |
| 21 | Hidden Dendrite | Fragment Pool | Ultrametric tree reconstruction · CRC-valid fragments grouped by frame and reassembled |
| 22 | Signed Road Register | Serpentine Film | Robust 1-D offset alignment · unscrambled the odd rows and the row masks |
| 23 | Interaction Ghost | Relative Datum | Interaction-pair enumeration + integer fit · chained signed-perm/scale frame registration from F0, then 3-D beacon from ranges |
| 24 | Phantom Choir: Detuned Pilot | Carved Record Trail | Stereo difference/sum split, pilot detune estimate, demod · parsed the scan records and followed the parent-hash chain |
| 25 | Factory Interlock | Redundant Delta Log | Job-shop schedule search · XOR/delta decode with CRC check |
| 26 | Sequence Alignment | Single-Pass Itinerary | Weighted edit DP · Held–Karp TSP path DP |
| 27 | Causal Order | Rotated Bit Bus | Topological order search + checksums · bit permutation/mask vote |
| 28 | Column Cipher | Textile Codec | Column permutation + bijection backtracking · BWT index search |
| 29 | Network Projection | Nonlinear Parity | Recovered the adjacency from linear projections · degree-2 ANF fit, then inverted |
| 30 | State Bus | Matching Vault | Rebuilt the state machine · registry axis transform + 4-of-5 matching |
| 31 | Triangular Function | Reversible Loom | Solved the lower-triangular GF(2) map · ran the reversible CA backwards |
| 32 | Quiet Carrier: Overlapping Frames | Adjacent Powers | Chip-rate/offset search + despreading · recovered the permutation cycle from the power probes |
| 33 | Balanced Severance | Anonymous Erasure Rows | Quota-constrained min-cut enumeration · polynomial interpolation over F257 |
| 34 | Last Logbook: Anonymous Media | Composite Register | Paired the halves by checksum · solved the affine map over F257 |
| 35 | Residue Mirror | Sable Grammar: Fractured Dialects | Per-prime root disambiguation via tags, then CRT · word-order grammar inference |
| 36 | Circular Bloom: Repeated Islands | Black Pendulum: Phantom Clock | Circular genome assembly resolving the repeats · brute force over fixed-point dynamics |
| 37 | Mixed Radix | Subset Transcript | Mixed-radix decode under the export permutation · subset search on weighted sum + cube sum |
| 38 | Trajectory Forge | Stripe Morgue | Exact constant-acceleration track fit · polynomial-coded stripe recovery mod p |
| 39 | Projective Alphabet | Binary Lattice | Fractional-linear (Möbius) map over F257 · fault-tolerant GF(2) affine solve |
| 40 | Spectrum Card | Quadrature Watermark | Dual-tone codebook + timing search (CRC) · FFT bin-pair symbols |
| 41 | Feedback Cell | Ivory Mosaic: Missing Runs | Solved a, b of `S←aS+b·x` over F65537 from two probes, then ran the update backwards to the initial state · nonogram line-solver with missing runs |
| 42 | Copper Ledger: Split Settlement | Archive of Echoes: Broken Directory | De-dup + cross-export reconciliation · two-revision fragment parsing + CRC chain |
| 43 | Unglossed Register | Phase Mesh | Code-length least squares + prefix decode · potential voting on phase differences |
| 44 | Eight-Lane Stegogram | Weighted Syntax | Bit perm/mask vote + Hamming(7,4) · CYK min-cost parse |
| 45 | Drifted Public Clocks | Fractional Press | Integer quadratic clock fits · exact arithmetic decoding |
| 46 | Twofold Inventory | Anonymous Scans | Per-class combination search matching the mass/flux totals · 3-D registration voting |
| 47 | Two Half-Rounds | Threefold Budget | Recovered the Feistel F/G tables from probes, then inverted · 3-D knapsack branch-and-bound |
| 48 | Phase Mesh | Serpentine Film | (same solvers as above) |
| 49 | Trellis Echo | Projective Alphabet | (same solvers as above) |
| 50 | Ghost Instrument: Coupled Sensors | Last Logbook: Anonymous Media | (same solvers as above) |
| 51 | Unglossed Register | Sealed Cargo | (same solvers as above) |
| 52 | Interaction Ghost | Fragment Pool | (same solvers as above) |
| 53 | Congruence Matrix | Coupled Placement | (same solvers as above) |
| 54 | Copper Ledger: Split Settlement | Adjacent Powers | (same solvers as above) |

Many puzzle types repeat, so I moved the solvers into `lib.py` as reusable functions, and the later records became one-liners (`Nb.py` / `run.py`). Solving record 54 decrypts record 55, which holds the flag as UTF-8.

## Flag
```
BYPASS_CTF{last_light_dispatch_bc8fe783552f2afacf5b184c5fdb749d}
```

## Files
- `r.py`: pcap parsing + IPv4 defragmentation → UDP payloads
- `s.py`: LDP3/LDA3 frame parsing, CRC filter, de-dup, reassembly
- `d.py`: picks the dispatch combination that matches the anchor digest
- `el.py` (unlock/parse), `fin.py` (save answers + unlock next), `la.py` (modular linear algebra), `lib.py` (all reusable solvers), `tele.py` (Huffman telegraph solver)
- `1.py` unlocks record 1, and `Nb.py` solves record N (unlocking N+1). `2c.py`, `4a.py`, `24a.py` and `35a.py` are the fixed/alternate stages for those records.
- `run_all.sh` runs the full chain (put the pcap next to it as `Last_Light_Dispatch.pcap`)
