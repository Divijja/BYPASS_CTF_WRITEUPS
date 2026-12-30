# The Ladder Tax (150)

**Challenge author:** `jasuskixd`
**Category:** Steganography
**File:** `The_Ladder_Tax.png`
**Flag:** `BYPASS_CTF{gr4v17y_h45_n0_jur15d1c710n}`

> Two exhausted survivors documented the least glamorous part of crossing a ruined city. A Firefly survey team kept the same image as a stack of faulty exposures, with a final route somewhere in the recording.

## Summary

The meme is an animated PNG. Eight hidden frames carry the instructions and a JSON spec. The other 120 frames carry damaged projections of a 43×43 grid. Restoring the grid and walking the cheapest legal route through it gives a key, which opens a final lattice puzzle.

```
APNG -> 8 exposures -> bit planes -> instructions + LDR0/LDR1 -> JSON spec
     -> 120 rungs -> 40 views + 250 anchors -> 43x43 grid
     -> constrained route -> key -> hidden number problem -> flag
```

## 1. Recon

The file is 9.6 MB for a 960×960 image, which is far too big. Walking the chunks showed `acTL`, `fcTL` and `fdAT`, so it is an APNG with 129 frames ("a stack of faulty exposures"):

| Frames | Size | Position | Delay numerators |
|---|---|---|---|
| 1 (baseline) | 960×960 | 0,0 | 100 |
| 8 (exposures) | 576×176 | 64,300 | 201 to 208 |
| 120 (rungs) | 72×264 | 64,128 | 1 to 44, three of each |

Every hidden frame looks like a copy of the meme, so the data is in the difference from the baseline. Only red and blue change, in opposite directions.

## 2. Exposures: eight mixed bit planes

The red differences are even values from −8 to 8, constant over 2×2 blocks. That is what eight ±1 planes mixed with an orthogonal ±1 matrix look like. I tried all 128 sign vectors (up to overall sign) and kept those where every cell sums to exactly ±8. Exactly eight passed, giving eight 288×88 bit planes.

One plane is readable text:

![Instruction sheet](instruction_sheet.png)

As the sheet says, XORing four planes gives a tagged record: `LDR0` or `LDR1`, a u16 big-endian length, the shard and its SHA-256 (bytes MSB first). I tried all 70 choices of four planes, plain and inverted. Both hashes verified, and `LDR0 + LDR1` is a JSON spec with the rest of the rules and a sealed ciphertext.

## 3. Rungs: the projections

Each narrow frame is a 12×44 grid of 6×6 cells, one bit per cell (red up = 1).

- The first row is a header: two 6-bit numbers `a` and `b`.
- Row `j` of the other 43 is bin `(a*j+b) mod 43`, a 12-bit sum.
- The frame delay is the view label.

So there are 40 views (labels 17, 21, 32 and 37 are absent), with three copies each.

These are projections of a finite Radon transform: at slope `s`, bin `v` is the sum of `M[y][x]` over `x + s*y = v (mod 43)`. Labels 1 to 7 are slopes 0 to 6, label 44 sums each row, and the other labels are a shuffled set of slopes.

**Repairing the damage.** A majority vote fixes most bins. For labels 1 to 7 and 44 that is enough, and they all total **58551**. Every other view has two bins where all three copies differ. Of the nine possible choices, only one gives the right total.

**Identifying the slopes.** The k-th moment of a view, `Σ v^k · P_s(v) mod 43`, is a degree-k polynomial in `s`. I fitted it from the seven known slopes plus the row view, then matched moments k = 1 to 7 for each unlabelled view. Each had exactly one match. The missing slopes are **9, 17, 25 and 36**.

## 4. Restoring the four lost views

The sheet says "anchors in filter log". The log is the PNG **scanline filter type** bytes (0 to 4). I joined them for the baseline frame and then the exposures in delay order 201 to 208, and read them as base-5 digits:

- first 4 digits: the anchor count (250)
- each following 8 digits: `(y*43+x)*64 + value`

The inverse transform is `43·M[y][x] = Σ_s P_s(x+s*y) − T + R[y]`, where `T` is the common total and `R` the row view. Each anchor gives one linear equation in the 172 unknown bins, and each missing view must total `T`. The system has full rank. The restored grid is all 6-bit integers and matches every anchor.

## 5. The route

The spec asks for a path from `(0,0)` to `(42,42)`:

- moves go right or down by one cell, or by three with a "ladder" if bit 4 (right) or bit 5 (down) of the current cell is set
- exactly 4 right ladders, 6 down ladders and 22 direction changes
- the sum of the landing stamps `((r+1)(c+1) XOR value) mod 11` is 5 mod 11
- minimise the primary cost, then the secondary cost

A dynamic program over (cell, direction, turns, right ladders, down ladders, stamp) solves it exactly. The best cost is **(237, 31603)**.

The key is `SHA256` of the path as compact JSON `[[row,col,ladder],...]`. The keystream is `HMAC-SHA256(key, u32be counter)`. The plaintext hash verified.

## 6. Final layer: hidden number problem

The plaintext is another puzzle. There are six unknowns `z0..z5` modulo `p = 2^61 − 1`, and 36 samples `q_i = floor((t_i · z mod p) / 2^37)`. The coefficients come from SHA-256 of `[i, cell, j]`. Two of the samples are wrong.

Each good sample leaks 24 bits, far more than needed. I picked random sets of 22 samples, built a lattice with an embedded target and ran LLL. A set with no outliers gives a short error vector, and solving for `z` then matches 34 of the 36 samples.

```
z = [35900510938410147, 1710646391533624967, 737954183725865737,
     1497640478797869895, 938270050401056517, 2177549792023700243]
```

The same envelope, keyed with `z` as compact JSON, decrypts to the flag.

## Flag

```
BYPASS_CTF{gr4v17y_h45_n0_jur15d1c710n}
```

## Running the solver

```bash
pip install -r requirements.txt
python3 solve.py The_Ladder_Tax.png
```

It took about two and a half minutes on my run. It also writes the eight bit planes as `plane0.png` to `plane7.png`.

## Files

- `WRITEUP.md`: this write-up
- `solve.py`: end-to-end solver
- `requirements.txt`: Python packages
- `instruction_sheet.png`: the readable bit plane
