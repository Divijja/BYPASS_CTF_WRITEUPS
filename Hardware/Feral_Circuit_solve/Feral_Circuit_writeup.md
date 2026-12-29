# Feral Circuit (200 pts): writeup

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{feral_circuit_73fbfc602356d5cc79253748c5511ec1}`

> A salvaged electronic recorder captured the final moments of an underground laboratory. Its last activity remains unexplained.

## TL;DR

The VCD hides an encrypted archive of 55 records. Each record is locked with the answers to the previous one. Records 1 to 54 hold two puzzles each (108 in total), and record 55 is the flag.

## 1. Reading the capture

The file has one scope with five signals: `CLK`, `MODE` (2 bits), `REF` (8), `BUS` (8) and `ARCHIVE` (256). The useful part is a `$comment CONTROL {...}` block in the header, which describes the whole format.

I sampled every signal on the rising edge of `CLK`, which gave 49,382 samples in three modes:

| MODE | Samples | Contents |
|---|---|---|
| 0 | 80 | Calibration: known byte on `REF`, scrambled byte on `BUS` |
| 1 | 57 | A scrambled passphrase on `BUS` |
| 2 | 49,245 | The archive on `ARCHIVE` |

## 2. Undoing the bus scramble

The bus applies a fixed bit permutation plus an XOR mask, and eleven probe bits are wrong. For each logical bit I tried all eight physical bits, both inverted and not, and kept the one with the fewest mismatches over the 80 samples. The winners are clear: at most 3 mismatches, against 30 or more for the runner-up, and 11 in total.

| Logical bit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Physical bit | 0 | 5 | 4 | 1 | 7 | 2 | 3 | 6 |
| Inverted | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 1 |

Decoding the MODE 1 bytes gives the passphrase, and its CRC32 matches the header (1085955926):

```
DISPATCH-A0E25A9E8A60280987624EA7041BD051F20C1DBC90B6F84E
```

For MODE 2, I joined the 256-bit words big-endian and cut the result to 1,575,824 bytes. It splits into 55 records, each prefixed with a `u32be` length.

## 3. The chain

For record `n` (counting from 1):

```python
keystream = SHAKE256(b"FC" + n.to_bytes(4, "big") + previous.encode())
plaintext = zlib.decompress(record XOR keystream)
```

`previous` is the passphrase for record 1. After that it is the previous record's answers, in printed order, joined by `\n`.

Each plaintext starts with `FWR3`, followed by `SPEC` (puzzle text) and `DATA` (JSON) blocks. This makes a convenient oracle: one wrong character in any answer and the next record fails to decompress.

## 4. Solving the puzzles

I wrote a driver (`chain.py`) that decrypts a record, runs the matching solver for each puzzle, caches the answers and moves on. When it hit a puzzle type it didn't know, it stopped and printed the spec. I wrote that solver and ran it again.

There were 94 puzzle types across the 108 puzzles. The last new one appeared in record 47, and the rest of the chain ran unattended.

Most of them fall into a few families:

| Family | Examples | Method |
|---|---|---|
| Toy virtual machines | Packed Oracle, Halfword Machine | Try every opcode assignment against the traces, then run the program backwards |
| Noisy algebra | Frozen Recurrence, Rational Refraction, Split Codeword | Solve from random subsets and keep the model with the stated number of errors (RANSAC) |
| Error-correcting codes | Stegogram, Sheared Codebook, Trellis Echo | Recover the bit mapping by majority, then Hamming or Viterbi decoding |
| Optimisation | Coupled Placement, Factory Interlock, Red Dispatch | Branch and bound or DP with the stated tie-breaks |
| Logic puzzles | Ivory Mosaic, Cipher Cages, Projection Calc | OR-Tools CP-SAT |
| Signals and images | Spectrum Card, Quiet Carrier, Glass Orchard | Correlation or DFT, then CRC checks |
| Damaged archives | Textile Codec, Last Logbook | Rebuild candidates and follow the hash or CRC chain back from the trusted end |

## 5. Where I got stuck

- **Fragmented Seating (record 5):** `before` constraints carry `value: 0`. I read it as "not before". It is a dummy value, and `a` is always before `b`.
- **Projective Alphabet (record 7):** my first output wasn't ASCII because I applied the map forwards. The target needs the inverse.
- **Sheared Codebook (record 12):** the CRC failed until I used `plane_tags` to put the bit planes back in order.
- **Red Dispatch (record 21):** the rig is reserved over `[start, finish)`. I had treated the finish tick as occupied.
- **Relative Datum (record 33):** "damaged range records" means all 18 that don't fit the true beacon, not only the 3 that fit neither beacon.

The last two were the sneakiest. Both solvers returned clean, plausible answers, and only the failed decryption of the next record showed they were wrong.

## 6. Flag

Record 55 isn't another puzzle. It decrypts straight to:

```
BYPASS_CTF{feral_circuit_73fbfc602356d5cc79253748c5511ec1}
```

## Reproducing

The scripts are in `Feral_Circuit_solve/`. They need Python 3 with `numpy` and `ortools`, plus `g++` for the placement solver. From the folder containing the VCD:

```powershell
$S = "$PWD\Feral_Circuit_solve"
g++ -O3 -march=native -static "$S\qap.cpp" -o "$S\qap.exe"
python -I "$S\p.py" "$PWD\Feral_Circuit.vcd" "$S\r.pkl"
python -I "$S\q.py" "$S\r.pkl" "$S\blob.bin"
python -I -X utf8 "$S\chain.py" "$S"
```

The run takes a few minutes. It ends with an `AssertionError` that prints the flag, because the final record has no `FWR3` header.
