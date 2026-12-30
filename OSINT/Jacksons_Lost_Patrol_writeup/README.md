# Jackson's Lost Patrol (150), author: jasuskixd

**Flag:** `BYPASS_CTF{7h3_5n0w_k3p7_0ur_53cr37}`

## Run it

```
pip install -r requirements.txt
python solve_all.py
```

The flag is printed at the end. Intermediate files are written to `output/`.

## Files

| File | What it does |
|---|---|
| `Jacksons_Lost_Patrol.png` | Challenge file |
| `stage1_survey.py` | Undoes the panel scrambling and decrypts the hidden image |
| `stage2_atlas.py` | Places the plates on the atlas and decodes the dispatch key |
| `stage3_archive.py` | Decrypts the record chain |
| `solvers.py` | One solver per puzzle type (32 puzzles) |
| `solve_all.py` | Runs all three stages |

## Stage 1: the survey panels

The image is only 186x31 pixels: six 31x31 panels. Its `tEXt` chunk (`Survey`) describes the puzzle, and a custom `caPT` chunk holds ciphertext.

- Each panel is scrambled by its own affine map modulo 31. Five coloured anchor pixels have known logical coordinates, so `(0,0)`, `(1,0)` and `(0,1)` give the map and the other two confirm it.
- Each of the 54 sightings is a 5x5 patch, possibly rotated or reflected, with at most 2 wrong cells. Searching the unscrambled panel gives exactly one position for each.
- `token = SHA256(compact JSON of [panel,x,y] centres)`, as hex text. The key is `SHA256(token)`, the stream is `HMAC-SHA256(key, nonce || counter)`, then XOR and zlib inflate.

## Stage 2: the "Broken Trail" atlas

![atlas](images/atlas.png)

- A 96x96 grid of coloured letters, six 11x11 plates (A to F) with numbered cells, and a list of squared distances labelled "1 BAD".
- Each plate matches the grid at three places, each with 3 wrong cells. Only one choice of positions agrees with all distances except one (`AE`).
- Reading the letters under the numbers, plate by plate in number order, gives 92 base32 characters. They decode to `DISPATCH-BAB24261FF450D5F0081B4FD9ED84EE549AB4F0EDC23AD2F`.

The label positions and letters were read by eye and are written into `stage2_atlas.py`. `images/letters.png` shows the cropped letters.

![letters](images/letters.png)

## Stage 3: the encrypted record chain

The recovered image has 17 `aSTr` chunks. An `archive-record` text chunk gives the scheme:

```
keystream = SHAKE256("BT" || sequence (u32 big-endian) || previous)
record    = zlib_inflate(ciphertext XOR keystream)
```

`previous` is the dispatch string for record 1. After that it is the previous record's answers, in printed order, joined by newlines. Records 1 to 16 hold two puzzles each; record 17 is the flag.

| Record | Puzzle | Method |
|---|---|---|
| 1 | Polyform Foundry | exact-cover backtracking |
| 1 | Signed Road Register | random spanning trees, reject 6 false offsets |
| 2 | Nonogram with missing runs | CP-SAT with line automata |
| 2 | Threefold Budget | CP-SAT knapsack |
| 3 | Mutual Preference | all 9! matchings |
| 3 | Hidden Dendrite | median of measurements, then merge tree |
| 4 | Causal Order | CP-SAT, checked by CRC32 |
| 4 | Anonymous Landmarks | translation voting |
| 5 | Fracture Plane | minimum triangulation DP |
| 5 | Sable Grammar | learn affixes and stems from the corpus |
| 6 | Twofold Inventory | meet in the middle |
| 6 | Balanced Severance | all balanced partitions |
| 7 | Curfew Network | label search with time windows |
| 7 | Walking Survey | 8 orientations x all start cells |
| 8 | Single-Pass Itinerary | bitmask DP |
| 8 | Twin Plates | similarity transform fitted from fiducials |
| 9 | Drifted Clocks | exact quadratic fit, most inliers |
| 9 | Reservoir Relay | min-cost flow |
| 10 | Perspective Survey | homography from 4 points |
| 10 | Fragmented Seating | all 10! orders |
| 11 | Relative Datum | frame transforms, then beacon trilateration |
| 11 | Anonymous Scans | translation voting |
| 12 | Split Settlement | payment reconciliation |
| 12 | Coupled Placement | branch and bound |
| 13 | Sequence Alignment | DP |
| 13 | Sealed Cargo | bin-packing DP |
| 14 | Twelve Notices | fit affine clocks mod 10007 |
| 14 | Shared Rig | CP-SAT scheduling |
| 15 | Line of Sight | exact ray intersections |
| 15 | Blackout Timetable | infer gate schedules, then route search |
| 16 | Alias Notebooks | Hamming distance of exactly 11 |
| 16 | Anisotropic Survey | translation voting |

## Pitfall: record 11

"Corrupted range IDs" means every station that does not fit the true beacon: the 15 decoy readings and the 3 altered ones (18 IDs). Listing only the 3 altered ones looks right, but record 12 then fails to decrypt.
