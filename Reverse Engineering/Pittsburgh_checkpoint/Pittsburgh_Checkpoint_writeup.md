# Pittsburgh Checkpoint (150 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_8r0k3n_9473_r3m3m83r5}`

## TL;DR

The `.cvm` file is three layers deep:

1. A fabricated 16-bit register controller (`CVM9`) whose final states form a decryption key.
2. A second machine with 80 byte cells (`CVM3`) that has to be run backwards to get a dispatch string.
3. A chain of 17 encrypted records (`CVM4`). Each of the first 16 holds two puzzles, and their answers are the key to the next record. The 17th is the flag.

I solved all of it offline with Python (NumPy, plus OR-Tools for two of the puzzles).

## Stage 1: the CVM9 controller

The file starts with the magic `CVM9`, then a little-endian length and a JSON header of that size. The header documents the machine:

- 8 registers and 16 memory cells, all 16-bit
- 6-byte instructions: `opcode, a, b, c, imm16`
- 16 operations (MOV, ADD, XOR, ROL, LOAD, STORE, JNZ and so on)
- 9 modules, **each with its own opcode numbering** and register encoding

After the header come 15,552 bytes of bytecode and then the encrypted archive.

**Registers.** Each module lists `[physical_code, fingerprint]` pairs and a list of fingerprints in logical order, which gives the physical-to-logical register map directly.

**Opcodes.** Each module has 64 calibration records (one instruction, state before, state after). For every opcode I tried all 16 operations and kept the ones that reproduced every record using it. All opcodes in all modules resolved to a single operation.

```python
for cal in mod['calibrations']:
    op, a, b, c, imm = cal['word']
    ok = {name for name in OPS if simulate(name, a, b, c, imm, cal['before']) == cal['after']}
    cand[op] = cand.get(op, set(OPS)) & ok
```

**Decryption.** I ran all 27 programs (3 per module) and followed the recipe in the header:

```python
token  = sha256(compact_json(terminal_states)).hexdigest()
key    = sha256(token.encode()).digest()
stream = b''.join(hmac.new(key, nonce + pack('>I', i), sha256).digest() for i in range(n))
stage2 = zlib.decompress(xor(ciphertext, stream))
```

One thing that briefly confused me: the header's `bytes` value (304,122) is larger than the ciphertext in the file (300,938). The file isn't truncated; that number is the size after inflation.

## Stage 2: the CVM3 machine

This layer is a set of tagged sections: `ASMB` (assembler samples), `TRCE` (traces), `PROG` (6,500 instructions), `TERM` (80 final cells), and `ARCI`/`ARCV` (the archive).

**Instruction encoding.** From the assembler samples, where a few rows are deliberately noisy, the majority rule is:

```
a  = p0 ^ 0x84
b  = p1 ^ 0xF8
op = p2 ^ 0xCA
```

**Traces.** `TRCE` holds 100 records of `count, before[80], instructions[3*count], export[80]`. The export is not the raw state. It is permuted and XOR-masked: `export[i] = cell[perm[i]] ^ k[i]`.

My first mistake was assuming the opcode numbers followed the order the operations are listed in. The export mapping almost fit, but some traces always disagreed. I recovered `perm` and `k` by majority vote across the traces, then tried all 7! = 5,040 opcode assignments. Exactly one matched all 8,000 cells:

| 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| ROL | XOR | XORMIX | MUL | MIX | SWAP | ADD |

**Running it backwards.** Every operation is invertible (MUL uses an odd multiplier), so I un-exported `TERM` and ran `PROG` in reverse. The result was a frame of the form `CV | length | data | crc32`, with a matching CRC:

```
DISPATCH-83A816B536DFDD9B5F1E01B16335DFB5E8C015769C961B9D
```

## Stage 3: the record chain

Each record is encrypted like this:

```
keystream = SHAKE256("SE" || u32be(sequence) || previous)
record    = zlib.decompress(ciphertext XOR keystream)
```

`previous` is the dispatch string for record 1. After that it is the previous record's answers, in printed order, joined with `\n`.

My second mistake was here. My parser stored the sections in a dictionary, so the second puzzle in each record silently overwrote the first. Record 2 refused to decrypt until I noticed that record 1 contains **two** `SPEC`/`DATA` pairs.

| # | Puzzle | Method |
|---|--------|--------|
| 1 | Weighted Syntax | CYK dynamic programming, minimum cost then lexicographically smallest tree |
| 1 | Coupled Sensors | Majority vote for the permutation, brute force gain and bias, random-subset solving for coefficients |
| 2 | Postfix Scriptorium | All 720 operator assignments |
| 2 | Nonlinear Parity | Random-subset GF(2) solving of each degree-2 output bit |
| 3 | Rational Refraction | Berlekamp-Welch over F_65537 |
| 3 | Textile Codec | Majority vote for the MTF table, BWT rows by CRC, DFS over parent tags |
| 4 | Sheared Codebook | Fit bit permutation and polarity, then Hamming(7,4) correction |
| 4 | Feedback Alphabet | Brute force multiplier and period, majority vote for the key |
| 5 | Triangular Function | Solve bit by bit over GF(2), then invert from the low bit up |
| 5 | Packed Oracle | Recover field order and masks, search opcodes, reverse the program |
| 6 | Scrambled Register Bus | Same approach with 20 registers |
| 6 | Interaction Ghost | Try all 15 feature pairs with random-subset solving |
| 7 | Spectrum Card | DFT tone detection, search over timing, confirmed by sync word and CRC |
| 7 | Frozen Recurrence | Solve from each trace's first prediction, rejecting bad samples |
| 8 | Physical Instruction Bus | Recover slot masks, search opcodes, reverse |
| 8 | Halfword Machine | All 5,040 opcode assignments, reverse |
| 9 | Integer Lifts | Subtract the squares in reverse order |
| 9 | Adjacent Powers | Read the permutation off the probe columns and invert it |
| 10 | State Echo | Majority vote plus hill climbing on the transition table |
| 10 | Trellis Echo | Fit the masks, then Viterbi decoding |
| 11 | Noncommuting Operations | Fit each affine update, then undo the program |
| 11 | Circular Multiplication | Linear solve for the inverse kernel over F_257 |
| 12 | Projection Calc | OR-Tools CP-SAT, with a check that the grid is unique |
| 12 | Serial Operators | Recover each affine map and invert in reverse order |
| 13 | Two Half-Rounds | Read F and G straight from the probes |
| 13 | Interference Spectrum | Branch-and-bound graph colouring |
| 14 | Network Projection | CP-SAT for each vertex's neighbours |
| 14 | Resonance Kernel | Random-subset fit, then try every rotation against the CRC |
| 15 | Latent Channel | Viterbi with lexicographic tie-breaking |
| 15 | State Bus | Walk the machine using the output-to-input map |
| 16 | Locked Circuit | Dijkstra over position, keys, doors, switches and time mod 5 |
| 16 | Predicate Machine | All 24 modulus assignments, reverse |

A recurring trick was corrupted calibration data. Where the corruption was light, majority voting was enough. Where it was heavy, I solved from random subsets and kept the solution that matched the stated number of good rows. In the sensor puzzle, the *majority* model is a decoy.

Record 17 isn't a puzzle container. Decrypting it with record 16's answers gives the flag directly:

```
BYPASS_CTF{7h3_8r0k3n_9473_r3m3m83r5}
```

## Takeaways

- Check inferred semantics against traces instead of trusting the order in which a spec lists things.
- Don't parse repeated tagged sections into a dictionary.
- Chained crypto is a free verifier: if the next record inflates, every previous answer was right.
