# A Photograph for Sarah (100 pts, author: jasuskixd)

**Flag:** `BYPASS_CTF{4_m3m0ry_7h3_w0rld_c4nn07_3r453}`

## Solve script

`solve.py` does everything, from the original BMP to the flag. It needs Python 3 with `numpy` and `pillow`.

```powershell
python solve.py ..\A_Photograph_for_Sarah.bmp
```

In the script, `stage_00` recovers the token, `open_page` decrypts the notebook, and `stage_01` to `stage_20` solve pages 1 to 20.

## 1. Looking at the file

The BMP header declares a 312x19 image and a file size of 17,838 bytes, but the file is 715,774 bytes. The appended data starts with `PHOT4\0`, a 4-byte length, then JSON. The JSON describes the image layout and holds an encrypted 21-page "notebook".

## 2. The photograph pairs (first token)

The image is eight panels, each a 19x19 reference, a one-column gap, and a transformed negative.

For each panel:

1. **Geometry:** an affine transform of (x, y) mod 19, solved from 8 calibration points.
2. **Brightness:** `negative = (scale * modified + offset) mod 251`, solved from the same pixels.
3. **Readout:** undo both, then at each of 40 listed positions, adjusted minus reference is +1 (bit 1) or -1 (bit 0).

Concatenating the eight 5-byte chunks, written as lowercase hex, gives:

```
77a4226f5c81947caccc5addfaefaa10e1129e02ff8910ce05c4510aca1e4a3d6e8535bc6d528efc
```

## 3. The notebook encryption

For page `n` (from 1):

- `key = SHA256(previous_answer || salt)`
- keystream = `HMAC-SHA256(key, uint16be(n) || uint32be(counter))`, counter from 0
- plaintext = `zlib_inflate(base64(body) XOR keystream)`, checked against the page's SHA-256

The previous answer is the token for page 1, then each puzzle's exact canonical answer. A wrong answer fails to decompress.

## 4. The pages

| Page | Puzzle | Method |
|---|---|---|
| 1 | Hidden bits in image plates, with decoy markers | Try every marker triad forming a square grid; keep frames with a valid CRC32 |
| 2 | Star-field matching | Fit rotation/scale/flip from candidate fiducial pairs; require 42 matches |
| 3 | Two instruments, with a majority decoy model | RANSAC exact models on A, then keep the one matching both reject counts |
| 4 | 7x7 mural of rotated tiles | Backtracking on edge distance; one solution |
| 5 | Noisy affine map over GF(2) | RANSAC with Gaussian elimination for each output bit |
| 6 | Five survey frames and a false beacon | Vote for each frame transform; RANSAC trilateration |
| 7 | Polynomial-coded shards mod 257 | Drop every possible bad pair and interpolate |
| 8 | 6x6 grid from projections | RANSAC least squares |
| 9 | Linear model with one interaction term | Try all 15 feature pairs with RANSAC |
| 10 | Two scrambled registries | Vote for axis map; match records on 4 of 5 channels |
| 11 | Quadratic assignment, 11 sites | Exhaustive search; unique minimum 7073 |
| 12 | 3-D point cloud alignment | Vote on translation for all 48 signed permutations |
| 13 | Masked, row-reversed pixels | Unmask (mask XOR 17), unreverse odd rows, index into base32 |
| 14 | Nibbles stored in a PPM "film" | Calibrate red levels and undo row shifts |
| 15 | Cyclically shifted scanlines | Shift amount gives the letter |
| 16 | Parity bits at listed pixels | Read the LSB parity, MSB first |
| 17 | Ultrametric tree | Median of 7 readings, then merge in height order |
| 18 | Polyomino exact cover, 9x9 with holes | Backtracking |
| 19 | Phase differences mod 257 | Iterative majority vote per node; exactly 260 faults |
| 20 | Damaged strings, 9 copies each | Enumerate edits of one copy; filter by CRC32 and edit distance |
| 21 | Final page | Plaintext is the flag |

## Pitfall

On page 6, "corrupted range IDs" means every station that does not fit the true beacon (the 15 false-beacon stations plus the 3 altered ones), not only the 3 altered readings. Listing only the 3 fails to decrypt page 7.
