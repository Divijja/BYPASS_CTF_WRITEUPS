# The Brick Tax: writeup

Dec 27, 2026 · @Ashwin

I got the flag by pulling four layers out of one meme. The challenge is worth 150 points, by jasuskixd.

`BYPASS_CTF{0n3_p3bbl3_07h3r_w4y_70_v1c70ry}`

The description turned out to be a fairly literal map of the solve:

| Clue | What it meant |
|---|---|
| Two faulty print passes | Two hidden layers, in the R−G and B−G colour differences |
| Two registration marks | Anchor cells for aligning the layers |
| Meticulous wall survey | Instructions for rebuilding a 10×10 wall of stones |
| The Brick Tax | A minimum-cost domino tiling |

## Finding the hidden layers

The meme looks grayscale, but its colour channels don't match. The PNG (2118×2118) had clean chunks and no trailing data, so I went to the pixels.

R−G and B−G only ever take the values −6, −4, −2 and 0, about equally often. That is 2 bits of data per difference. Both are constant over 6×6 blocks, which gives two hidden 353×353 grids. 353 is prime, which mattered in the next step.

```python
import numpy as np
from PIL import Image

a = np.array(Image.open("The_Brick_Tax.png")).astype(int)[::6, ::6]
P = (a[..., 0] - a[..., 1] + 6) // 2   # R-G layer
Q = (a[..., 2] - a[..., 1] + 6) // 2   # B-G layer
```

Exactly four cells fell outside 0–3. These are the registration marks:

| Layer | Value 4 at (x, y) | Value 5 at (x, y) |
|---|---|---|
| R−G | (5, 68) | (347, 68) |
| B−G | (73, 301) | (279, 199) |

## Lining up the two print passes

I guessed the passes were related by an affine map modulo 353, with the marks as two known point pairs. Two pairs fix half the matrix. That leaves 353² candidates, small enough to brute-force.

For each candidate I sampled 6,000 cells and ran a chi-square test on the joint values of the two layers. Unrelated layers look uniform, so only the right map should stand out.

```python
N = 353
P4, Q4 = P % 4, Q % 4
X, Y = np.random.default_rng(1).integers(0, N, (2, 6000))

# marks: (5,68) -> (73,301) and (347,68) -> (279,199)
inv = pow(347 - 5, -1, N)
m00 = (279 - 73) * inv % N     # 238
m10 = (199 - 301) * inv % N    # 266

for b in range(N):
    for d in range(N):
        nx = (m00*(X-5) + b*(Y-68) + 73) % N
        ny = (m10*(X-5) + d*(Y-68) + 301) % N
        h = np.bincount(4*P4[Y, X] + Q4[ny, nx], minlength=16)
        score = ((h - len(X)/16)**2).sum() / (len(X)/16)
```

One candidate scored 4418, against about 59 for the next best:

```
x' = (238x +  19y +  62) mod 353
y' = (266x + 303y + 253) mod 353
```

XORing the R−G layer with the remapped B−G layer gave clean black-and-white text above a grid of 100 stones.

## Reading and rebuilding the wall

The recovered text is the rulebook for the whole wall:

```
WALL SURVEY: 10X10 STONES, 24X24 EACH
LOCAL INK PERMUTATION AND DIHEDRAL ROTATION
CORNERS CW FROM TL: 3,2,1,0 AT INSET 1
N,W,S,E EDGE DOTS 4:18 / H15,11 EVEN / LSB
UP TO 2 DAMAGE / SEAM INDEX INTO CODEBOOK
0,3,5,6,8,11,13,14,
17
0 OUTSIDE / INTERNAL SEAMS EQUAL
CORE 16X16 AT 4,4 / QUADS MSB FIRST
SERIAL U16 / 4 COST U16 BE / 54 RECEIPT B
WALL ORDER / FIRST U16 BE RECEIPT LENGTH
```

The stones start at cell (56, 72). I processed each one like this:

1. Tried all 8 rotations and flips. In each, the four corner dots give the colour permutation, because they must read 3, 2, 1, 0.
2. Read 15 dots per edge, using the low bit of each colour. Position 4 is bit 1 of the Hamming(15,11) word.
3. Matched each edge to the nearest of the 9 codebook words. Every edge was 1 or 2 bits off; none was clean.
4. Kept the orientation where all four edges decode and the background colour maps to 0.

**My wrong turn:** I first treated the codebook list as a pattern and extended it to 181 unique seam numbers. The assembly search died after 41 nodes. The 17 was only a wrapped line, so there are just 9 values, and seam IDs 0–8 repeat.

With that fixed, I backtracked row by row, requiring 0 on the border and equal IDs on touching edges. This gave 8 possible walls. Only 4 produced valid JSON, and only 1 matched the `wall_sha256` inside that JSON.

Each stone's 16×16 core holds 64 bytes: a serial, four costs and 54 bytes of message. Joined in wall order, the message is 3,435 bytes.

## Lock 1: domino tiling

The message is JSON describing a puzzle, plus an encrypted payload. The task is to cover the 10×10 wall with dominoes at minimum cost, subject to:

- exactly 24 vertical dominoes
- the seam contributions summing to 7 mod 11
- the stamp contributions summing to 3 mod 7

A domino costs the sum of its two facing costs, stored per stone in top, left, bottom, right order.

I solved it with a broken-profile DP over the 100 cells. The state was the 10-bit column mask, vertical count, mod-11 sum and mod-7 sum. The minimum came out as 340037, exactly the value stated in the JSON.

The key is the SHA256 of the tiling, written as compact JSON rows `[row, col, "R"|"D", serial1, serial2, seam_id]`:

```python
key = hashlib.sha256(material).digest()
stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest()
                  for i in range(len(ct) // 32 + 1))
pt = bytes(x ^ y for x, y in zip(ct, stream))
```

The plaintext matched its SHA256. After zlib decompression it was a second puzzle.

## Lock 2: support bits and flag

The last lock asks for 50 bits that minimise the weight of broken constraints. The rules were:

- exactly 25 ones
- `sum((i+1) * bit_i) % 17 == 7`
- each observation `[i, j, p, w]` costs `w` if `bit_i XOR bit_j != p`
- a stated upper bound of 131

I used simulated annealing. Each move swaps a 1 with a 0, so the count stays at 25, and a wrong residue is penalised. It quickly found a solution with cost 125:

```
00010110001010111010011000111101001111010011000101
```

Using that bit array as the key, with the same envelope as before, decrypted the flag. Annealing alone doesn't prove 125 is optimal, but the SHA256 match confirms this is the intended answer.

```
BYPASS_CTF{0n3_p3bbl3_07h3r_w4y_70_v1c70ry}
```
