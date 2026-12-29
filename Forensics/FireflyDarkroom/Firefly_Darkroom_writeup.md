# Firefly Darkroom (150 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{wh47_7h3_l19h7_l3f7_83h1nd}`

> A hidden Firefly laboratory yielded two sets of photographic exposures from shortly before its evacuation. Both appear to depict the same scenes, yet the images differ in orientation, color and certain unexpectedly small details. Someone may have used the second exposure to preserve information that could not safely be written down.

The challenge is three layers deep: an image-difference stage, a second image-difference stage, and then a long chain of puzzles where each set of answers unlocks the next.

## 1. First look

The file is `Firefly_Darkroom.bmp`, 641,826 bytes. The header says it is a 576×23, 24-bit image, so the pixel data should end at byte 39,798. Everything after that is extra.

At offset 39,798 there is an 8-byte magic, `SNTRAIL1`, then a little-endian uint32 length, then a JSON blob, then about 595 KB of ciphertext. The JSON explains the whole first stage.

## 2. Stage 1: aligning the two exposures

The image holds 12 panels side by side. Each is a 23×23 reference, a 2-column gap, and a 23×23 "negative". The negative was made from the reference by:

1. one of the eight rotations/reflections of a square,
2. a cyclic row and column shift,
3. a permutation of the RGB channels,
4. an additive offset per channel, mod 256.

For each panel the JSON gives nine anchor pairs, which are pixels known to be otherwise unchanged. That makes brute force easy. For each of the 8 orientations, the first anchor fixes the shift and the other eight confirm it. Then, for each of the 6 channel orders, the offset has to be identical at all nine anchors. Every panel had exactly one solution.

```python
forms = [lambda r,c:(r,c),   lambda r,c:(c,-r), lambda r,c:(-r,-c), lambda r,c:(-c,r),
         lambda r,c:(r,-c),  lambda r,c:(-r,c), lambda r,c:(c,r),   lambda r,c:(-c,-r)]

for t, F in enumerate(forms):
    r0, c0, nr, nc = anchors[0]
    a, b = F(r0, c0)
    dr, dc = (nr - a) % 23, (nc - b) % 23
    M = lambda r, c, F=F, dr=dr, dc=dc: ((F(r,c)[0]+dr) % 23, (F(r,c)[1]+dc) % 23)
    if any(M(r, c) != (x, y) for r, c, x, y in anchors):
        continue
    for perm in itertools.permutations(range(3)):
        off = {tuple((neg[x,y] - ref[r,c][list(perm)]) % 256) for r, c, x, y in anchors}
        if len(off) == 1:
            solution = (M, perm, off.pop())
```

I lost a little time here: my first version of `M` did not bind `F`, `dr` and `dc` as defaults, so Python's late binding applied the wrong transform everywhere except the anchors.

After undoing the transform, the aligned image differs from the reference in exactly 40 places per panel. At each listed readout position, I looked at channel `(row + col) % 3`: a difference of +1 is a 1 and -1 is a 0. Packing MSB first and joining the 12 panels as lowercase hex gives the token.

The archive is then decrypted as described in the JSON:

- `key = SHA256(token as ASCII)`
- keystream = `HMAC-SHA256(key, nonce || counter_be32)`, counter starting at 0
- XOR, then zlib inflate

The output is a 653,271-byte BMP whose SHA-256 matches the one in the JSON.

## 3. Stage 2: the dispatch string

The new BMP is 256×128 and top-down: a reference panel on the left and a suspect panel on the right, with a `BMF3` trailer after the raster.

Bits are hidden in the blue channel. A sample is taken at `x = 3 + 5*column`, `y = 4 + 6*row` within each panel, and it is a 1 if blue differs between the panels. Each row is XORed with a calibration bit at `x = 1`. That gives 19 rows × 24 bits = 57 bytes:

```
DISPATCH-90D59F51732F85855AFB79EC7795D639ABC293BECE11DE3D
```

Its CRC32 matches the value in the control JSON.

## 4. Stage 3: the chain

The trailer holds 19 length-prefixed encrypted packets:

```python
keystream = shake_256(b"SN" + seq.to_bytes(4, "big") + previous).digest(len(packet))
html = zlib.decompress(xor(packet, keystream))
```

`previous` is the dispatch string for packet 1. After that it is the answers of the **previous record only**, in printed order, joined with `\n`. I first tried accumulating all answers, which fails at the third packet.

Packets 1 to 18 each contain two puzzles, and packet 19 is the flag. A wrong answer shows up immediately as a zlib header error, so every step is self-checking. I wrote one solver function per puzzle and a driver that picks the function from the puzzle title and caches the answers.

| Record | Puzzle | Approach |
|---|---|---|
| 1 | Fragmented Seating | CP-SAT constraint model |
| 1 | Projection Calc | CP-SAT, exactly 7 equations allowed to fail |
| 2 | Calibration Film | nearest-prototype decode of the red channel, undo row shifts |
| 2 | Composite Register | RANSAC for an affine map over F257, then invert |
| 3 | Unwritten Parities | Gaussian elimination over GF(2) |
| 3 | Walking Survey | try all direction mappings and start cells, 7 bad readings |
| 4 | Anonymous Scans | vote on the translation for each of 48 orientations |
| 4 | Overlapping Export | undo rotations, merge overlapping fragments |
| 5 | Meridian Ash: Broken Datum | fit each datum by voting, intersect range circles |
| 5 | Network Projection | match the channel permutation, CP-SAT for the edges |
| 6 | Relative Datum | chain frame transforms, solve random 4-sphere subsets |
| 6 | Rotated Bit Bus | best input bit and mask for each output bit |
| 7 | Mosaic of Salt | edge-matching backtracking over 49 tiles × 4 rotations |
| 7 | Shifted Scanlines | best cyclic shift gives the letter |
| 8 | Interference Spectrum | minimum-cost 4-colouring, then lexicographic tie-break |
| 8 | Scarred Inscription | DFS with one edit-distance row per noisy copy, CRC32 check |
| 9 | Matching Vault | consensus axis transform, match on 4 of 5 channels |
| 9 | Anonymous Landmarks | vote over orientation, scale and translation |
| 10 | Serpentine Film | unmask rows, reverse the odd ones, index into the image |
| 10 | Glass Orchard: False Plates | test every fiducial triad and offset, keep CRC-valid frames |
| 11 | Interaction Ghost | RANSAC over all 15 feature pairs |
| 11 | Sequence Alignment | DP from the end, greedy D < I < M reconstruction |
| 12 | Trajectory Forge | brute force velocity and acceleration |
| 12 | Circular Multiplication | solve for the convolution kernel over F257 |
| 13 | Cold Constellation | similarity transform from fiducial pairs, refine by least squares |
| 13 | Binary Lattice | Walsh-Hadamard transform to recover each parity mask |
| 14 | Phase Mesh | majority voting over two-hop paths, then iterate |
| 14 | Three-Plane Watermark | XOR of the three channel LSBs at each fiducial |
| 15 | Perspective Survey | RANSAC homography with exact fractions |
| 15 | Hidden Dendrite | majority height per pair, then single linkage |
| 16 | Sheared Codebook | recover bit permutation and polarity, Hamming(7,4) correct |
| 16 | Stripe Morgue | drop two shards per group until interpolation is consistent |
| 17 | Coupled Placement | CP-SAT quadratic assignment |
| 17 | Transposed Bitplanes | decode RLE planes, recover permutation and mask |
| 18 | Polyform Foundry | exact cover with CP-SAT |
| 18 | Fracture Plane | interval DP triangulation with lexicographic tie-break |

Packet 19 decrypts straight to the flag:

```
BYPASS_CTF{wh47_7h3_l19h7_l3f7_83h1nd}
```

## Takeaways

- Compare the BMP header's expected size with the real file size before doing anything visual.
- The puzzles are built with outliers and decoys, so consensus methods (voting, RANSAC, constraint solvers with a fault count) work far better than exact fitting.
- With a chained format, get the key derivation exactly right early. The hashes and CRCs tell you at once when something is off.
