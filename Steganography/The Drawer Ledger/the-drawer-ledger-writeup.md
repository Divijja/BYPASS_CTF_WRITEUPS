# The Drawer Ledger: Writeup

**Category:** Forensics / Stego | **Points:** 150 | **Flag:** `BYPASS_CTF{l457_5p00n_54v3d_c1v1l1z4710n}`

## TL;DR

The data is hidden in which duplicate palette entry each pixel uses. Decoding it gives a spec, then a permutation-masked grid, then a Latin-square puzzle, then a Reed–Muller decoding. Each layer produces the key for the next.

## 1. Recon

`The_Drawer_Ledger.png` is a 2304×2304 palette PNG. It has no extra chunks and no trailing data.

The palette has 256 entries but only 64 distinct RGB values, so every color exists under 4 different indices. That matches the prompt ("duplicate-colored filing labels were shuffled").

So the image looks the same whichever of a color's 4 indices a pixel uses, and the choice of index can carry data.

## 2. Reading the duplicate index

For each color I sorted its 4 palette indices and called a pixel's position in that list its rank (0–3). I rendered the rank as a grayscale image.

Banner text appeared in the flat letters, and the rest of the image was noise. The text was a 5×5 pixel font on an 8×8-pixel grid, but it only read cleanly where the underlying color was flat. In the textured areas the rank looked random.

## 3. The key observation

I tested whether the rank is a function of the color inside each 8×8 cell, using a grid aligned at (0,0). It is: zero conflicts across about 320k (cell, color) pairs. Other grid offsets gave tens of thousands of conflicts.

So each cell has a hidden 2-bit symbol, and each color has its own permutation of the 4 slots. Pixel rank is that color's permutation applied to the cell's symbol.

I verified this with joint-count tables for pairs of colors that share cells. They were exact bijections, with 4 nonzero entries each.

I then solved all the per-color permutations by BFS:

1. Fix one color (id 34) as the identity.
2. For each neighbouring color, read its permutation off the pair's joint table.
3. Repeat until nothing new is reachable.

This solved 63 of the 64 colors. Inverting gave one symbol per cell with zero disagreements across colors, so the result is a clean 288×288 symbol map.

## 4. The spec

The top of the symbol map spells out the format in plain text, using the pixel font:

```
INVENTORY REGISTER / ALIASES / ONE INK PER CELL
208 SQUARE AT 78,40 / FIRST 16 ROWS-COLS RAILS
Yij = Ri<Cj<Xij>> / PERMUTATIONS OF FOUR INKS
ANCHOR 16X16: X=SHA256 ASCII JSON [I,J]
FIRST BYTE MOD 4 / COMPACT JSON / R0 GAUGE ID
DATA ROW COLS 0:7 X=J MOD4
DATA COL ROWS 0:7 X=I MOD4
GROUPS OF FOUR QUADS / INDICES MSB AT 8:11
CHECK SUM MOD4, XOR, 3,2 AT 12:15
INNER 192 / DRWR U16 LENGTH
```

The 208×208 square is at row 78, column 40. Each cell is `Y = R_row(C_col(X))`, where R and C are permutations of the 4 symbols.

## 5. Unmasking the square

**Anchor.** For the top-left 16×16, X is the first byte of `SHA256("[i,j]")` mod 4, with compact JSON. I used R0 = identity as the gauge and ran constraint propagation to solve the 16 row and 16 column permutations. The solution was unique.

**Data rows and columns.** Rows 16 and up use columns 0–7, where X = j mod 4. That pins down each R_i. Data columns use rows 0–7, where X = i mod 4, which pins down each C_j. All three known regions verified.

**Index rails.** Rows 8–11 of each data column, and columns 8–11 of each data row, hold an 8-bit MSB-first index. The 192 values form a permutation of 0–191. Rows 12–15 hold sum mod 4, xor, 3 and 2, and every check passed.

Un-shuffle the rows and columns by those indices. Packing 4 quads per byte, row-major, gives bytes starting `DRWR`, a big-endian u16 length of 4713, and then JSON.

## 6. Stage 2: orthogonal Latin squares

The JSON describes three 16×16 grids A, B and C, as 9-byte records per cell:

- group IDs gA, gB, gC
- three candidate bitmasks
- a relation byte

The constraints are:

- Each grid is all-different across rows, columns and its own group labels.
- Every pair of grids is orthogonal (each ordered pair of symbols occurs once).
- Each cell satisfies `(3A+5B+7C+AB+BC+CA) mod 13 = relation`.

I modelled this in OR-Tools CP-SAT and got an optimal solution, which matched `grid_sha256`.

Next was the transversal: 16 cells with one in each row, column, group label and symbol value. I minimized the XOR/mod-65521 cost with CP-SAT. The result was 467324, matching `minimum_cost`.

The material is the compact JSON `[A,B,C,transversal]`. Its SHA-256 is the key. The stream is concatenated `HMAC-SHA256(key, counter_be32)`, XORed with the ciphertext. The plaintext hash verified.

## 7. Stage 3: Reed–Muller

The plaintext described a Boolean function on 10 variables, with degree at most 4, in three views. Each view is a 1024-bit truth table sampled at `x = (a·j + b) mod 1024`, and each has 28 shared flipped bits plus 7 of its own.

Rebuild each truth table from its view, then take a bitwise majority vote across the 3 views. The per-view noise drops out, leaving the 28 shared errors.

Decode with Reed's majority-logic algorithm for RM(4,10), which corrects up to 31 errors:

- For each degree from 4 down to 0, each monomial's coefficient is the majority parity over its disjoint flats.
- Subtract the monomials found at each degree before moving to the next.

The decoded function was at distance 28 from the majority table, as the puzzle stated.

The material is `[[mask, coef], ...]` for all masks with popcount at most 4, ascending. I hashed it, ran the HMAC stream and decrypted. The plaintext SHA-256 matched, giving the flag.

## Flag

```
BYPASS_CTF{l457_5p00n_54v3d_c1v1l1z4710n}
```
