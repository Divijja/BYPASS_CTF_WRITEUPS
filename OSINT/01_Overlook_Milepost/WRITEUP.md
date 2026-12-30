# Overlook Milepost (100) — BYPASS CTF

**Category:** Forensics / Stego / Misc  **Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_r04d_83nd5_70w4rd_h0m3}`

## TL;DR
The PNG holds a JSON blob in a `tEXt` chunk. The JSON has a set of "charts" drawn in the image, plus an encrypted 20-page notebook. I decoded the charts to get a token that unlocks page 1. Each page is a puzzle, and its exact answer is the key for the next page. Page 20 holds the flag.

## 1. Recon
`pngcheck`/a quick chunk walk showed a large `tEXt` chunk next to the image data. The value is JSON with these keys:

- `charts`: each chart is a 37-px-wide vertical strip of the image, with `landmark_coordinates` (6 survey points) and `range_observations`
- `legend`: a list of RGB colours (index = symbol value)
- `landmark_palette`: the exact colours used to paint the 6 landmarks
- `notebook`: `{salt, pages:[{number, body(b64), sha256}]}`

## 2. Stage 0: decoding the charts → page 1
For each chart strip:

1. **Find the landmarks.** I searched the strip for pixels that exactly match each `landmark_palette` colour, which gives candidate pixel positions for the 6 landmarks.
2. **Recover the map.** Survey coordinates map to pixels by an affine map mod 37 (`X = a·x + b·y + c mod 37`, and the same form for Y). I took 3 non-collinear landmarks, inverted the 3×3 system mod 37, and kept the map only if it sent all 6 landmarks onto their coloured pixels. Each chart gave exactly one map.
3. **Locate the hidden points.** Each range observation is a list of squared distances to the 6 landmarks, one of them corrupted. I brute-forced the 37×37 grid for the point that matches 5 of the 6 distances. The result was unique every time.
4. **Read the symbol.** I mapped that point through the affine map, read the pixel and picked the nearest `legend` colour.

The list `[[chart, x, y, legend_index], ...]` is serialised as compact JSON (`separators=(',',':')`), and its SHA-256 hex is the token.

**Notebook crypto (same for every page):**
```
key = SHA256(prev_answer || bytes.fromhex(salt))
keystream = HMAC-SHA256(key, u16be(page) || u32be(counter)) for counter = 0,1,2…
page = zlib.decompress(body XOR keystream)   # checked against the page's sha256
```
For page 1, `prev_answer` is the token. For every later page it is the canonical answer string of the page before.

## 3. Pages 1–19: the puzzle chain
Each page is a JSON "case card" with a description, evidence files and a strict *canonical answer* format. A wrong answer makes the zlib decompression fail, so every answer could be checked right away.

| Page | Puzzle | How I solved it |
|---|---|---|
| 1 | 7×7 mural from 49 rotated PPM tiles | Pulled the 22 inner pixels from each edge, built L1 edge-distance compatibility matrices, then backtracked with the rule that dark edges face outward. The trusted top-left tile fixes the rotation. |
| 2 | Constant-acceleration track among clutter | For each anchor and pair of detections at two ticks, I solved for v and a on each axis exactly. I kept the only track that has a detection at every tick. |
| 3 | 3-D point-cloud registration | Voted over the 48 signed axis permutations × translations. The most common vote wins for each scan. |
| 4 | Plate landmark matching | Voted over scale 2–5, signed axis swaps and translation, then output the base labels of the winning cluster. |
| 5 | Affine clocks mod 10007 | Fitted scale and offset per clock by voting on the calibration data. Then I inverted every log and kept events that agree across several clocks in [1000, 4000]. |
| 6 | Constrained route (checkpoints, voucher, colour fees, gates) | Forward DP over the DAG with Pareto-pruned labels (cost, time, energy, risk) and admissible lower bounds. |
| 7 | Same network, gate schedules lost | Fitted each gate's (period, phase, span) by minimum mismatches against the noisy observations, then reran the route DP. |
| 8 | Two registries, permuted, signed and offset channels | Voted the axis transform from the calibration data, then matched records that agree on at least 4 of 5 channels. |
| 9 | Quadratic assignment, 11 instruments | Exact branch-and-bound in a small C++ helper. |
| 10 | Bin packing with incompatibilities | Exact search for the fewest containers, enumerating in lexicographic order. |
| 11 | Balanced min-cut with quotas | Enumerated all C(21,10) splits (vertex 0 on the left) that meet the quotas, then took the minimum cut and the lexicographically smallest tie. |
| 12 | Min-weight polygon triangulation (56-gon) | Interval DP with lexicographic tie-breaking on the diagonal sets. |
| 13 | Weighted sequence alignment | Edit-distance DP that minimises (cost, op-string). |
| 14 | 3-dimensional knapsack | Branch-and-bound with a suffix-value bound. |
| 15 | Polyform exact cover with anchors | Generated all 8 orientations of each piece containing its anchor, then backtracked on the most-constrained piece. |
| 16 | Four affine survey frames + beacon ranges | Solved the integer affine maps from voted calibration triples, then voted integer lattice points that satisfy the squared ranges. |
| 17 | Common intersection of 3-D rays | Hashed the lattice points along every ray. The point with the most hits is the true intersection. |
| 18 | Walk on a map with rotated/reflected directions | Brute-forced start × rotation × reflection and kept the walk with the fewest terrain mismatches (7). |
| 19 | Alias → location matching | Candidates are locations at Hamming distance exactly 11. Backtracking found the bijection. |

Solving page 19 unlocks page 20, which is just the flag.

## Flag
```
BYPASS_CTF{7h3_r04d_83nd5_70w4rd_h0m3}
```

## Files
- `scripts/00_stage0.py`: chunk parsing, chart decoding, token, page 1
- `scripts/lib.py`: notebook unlock helper
- `scripts/pageN.py`: solver for page N (unlocks page N+1)
- `scripts/run_all.sh`: runs everything in order (put the challenge PNG next to it as `Overlook_Milepost.png`)
