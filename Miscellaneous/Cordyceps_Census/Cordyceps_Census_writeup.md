# Cordyceps Census (200 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{cordyceps_census_d2cb6be32e9057854b43abc5ade69799}`

> A handwritten quarantine register was transcribed shortly before its keeper disappeared. The final entries point to an account that was deliberately buried.

## TL;DR

The CSV is a 55-layer encrypted chain. A sudoku unlocks a hidden dispatch string, which decrypts layer 1. Each layer holds two puzzles, and their exact answers form the key for the next one. After 54 layers (108 puzzles), layer 55 is the flag.

## First look

The file has three columns, `type,index,value`, and four kinds of record:

| type | count | what it is |
|---|---|---|
| `control` | 1 | JSON that describes the whole scheme |
| `grid` | 9 | rows of a sudoku |
| `glyph` | 57 | `[row, column, nine symbols]` |
| `archive` | 185 | base64 fragments, indexed `sequence:part:total` |

The `control` record is the key to everything. It gives:

- **Keystream:** `SHAKE256("CC" || sequence as u32 big-endian || previous)`
- **Decryption:** XOR with the keystream, then zlib inflate
- **`previous` for layer 1:** the "recovered dispatch"
- **`previous` afterwards:** the last layer's answers in printed order, joined by `\n`, with no trailing newline
- **Terminal layer:** the flag

## Step 1: recover the dispatch

I solved the sudoku with a short backtracker. Then, for each glyph record in numeric order, I took the digit at `(row, column)` in the solved grid and used it to pick one of the nine symbols.

```python
msg = ''.join(symbols[grid[r][c] - 1] for r, c, symbols in glyphs)
```

This gives:

```
DISPATCH-835D797EDFF39EC7FEA0C21742B17BCAF687E1686DB47A42
```

## Step 2: the layer decryptor

```python
data = base64.b64decode(''.join(parts[n][i] for i in sorted(parts[n])))
ks = hashlib.shake_256(b'CC' + n.to_bytes(4, 'big') + prev.encode()).digest(len(data))
text = zlib.decompress(bytes(a ^ b for a, b in zip(data, ks))).decode()
```

Each decrypted layer is a CSV of puzzles: a name, a specification with the exact answer format, and the observation files (JSON, BMP, PPM, WAV or binary).

There is no way to skip ahead. A single wrong character in any answer changes the keystream and zlib fails on the header. That also makes it a handy checker.

## Step 3: climb the layers

| Layer | Puzzles |
|---|---|
| 1 | Glass Orchard: False Plates, Overlapping Export |
| 2 | Feedback Alphabet, Ivory Mosaic |
| 3 | Blackout Timetable, Trajectory Forge |
| 4 | Unglossed Register, Root Register |
| 5 | Twofold Inventory, Quiet Carrier |
| 6 | Reservoir Relay, Circular Multiplication |
| 7 | Shifted Scanlines, Erased Stripes |
| 8 | Adjacent Powers, Sequence Alignment |
| 9 | Stripe Morgue, Fracture Plane |
| 10 | Causal Order, Cold Constellation |
| 11 | Column Cipher, Anonymous Scans |
| 12 | Drifted Public Clocks, Locked Circuit |
| 13 | Last Logbook, Latent Channel |
| 14 | Congruence Matrix, Resonance Kernel |
| 15 | Prism Matrix, Feedback Cell |
| 16 | Line of Sight, Factory Interlock |
| 17 | Weighted Syntax, Mutual Preference |
| 18 | Anonymous Landmarks, Unwritten Parities |
| 19 | Fractional Press, Circular Bloom |
| 20 | Exponent Ledger, Subset Transcript |
| 21 | Alias Notebooks, Differential Stream |
| 22 | Residue Mirror, Polyform Foundry |
| 23 | Projection Calc, Single-Pass Itinerary |
| 24 | Mixed Radix, Walking Survey |
| 25 | Trellis Echo, Black Pendulum |
| 26 | Relative Datum, Phase Mesh |
| 27 | Matching Vault, Scarred Inscription |
| 28 | Phantom Choir, Rotated Bit Bus |
| 29 | Composite Register, Residue Chronicle |
| 30 | Meridian Ash, Serial Operators |
| 31 | Fragmented Seating, Archive of Echoes |
| 32 | Split Codeword, Coupled Placement |
| 33 | Threefold Budget, Violet Transit |
| 34 | Spectrum Card, Drift Register |
| 35 | Lane Permutation, Cipher Cages |
| 36 | Mosaic of Salt, Sable Grammar |
| 37 | Interference Spectrum, Numbered Shares |
| 38 | Signed Road Register, Two Half-Rounds |
| 39 | Hidden Dendrite, Carry Cipher |
| 40 | Projective Alphabet, Red Dispatch |
| 41 | Balanced Severance, Triangular Function |
| 42 | Directory Rollback, State Bus |
| 43 | Copper Ledger, Reordered Alphabet |
| 44 | Ghost Instrument, State Echo |
| 45 | Interaction Ghost, Sealed Cargo |
| 46 | Serpentine Film, Network Projection |
| 47 | Anisotropic Survey, Perspective Survey |
| 48 | Spectrum Card, Phase Mesh |
| 49 | Factory Interlock, Mixed Radix |
| 50 | Latent Channel, Prism Matrix |
| 51 | Directory Rollback, Erased Stripes |
| 52 | Composite Register, Cold Constellation |
| 53 | Fragmented Seating, Carry Cipher |
| 54 | Twofold Inventory, Drift Register |

The later layers reuse earlier puzzle types with new data, so from layer 48 on it was mostly a matter of rerunning old solvers.

### Techniques that covered most of it

- **Noisy data with a hidden model** (linear, affine, polynomial, homography): pick random minimal samples, solve exactly, and keep the model whose error count matches the stated number of faults (RANSAC).
- **Constraint puzzles** (nonogram, cages, scheduling, placement, mosaic, graph recovery): OR-Tools CP-SAT.
- **Small search spaces** (gate schedules, clock parameters, sensor state, transforms): brute force.
- **Optimisation with tie-breaks** (parsing, alignment, Viterbi, routing): dynamic programming or Dijkstra, carrying the lexicographic key along with the cost.
- **Audio** (spread spectrum, dual tone): calibrate timing from the pilot or training file, correlate, and confirm with the sync word and CRC32.

## Things that tripped me up

1. **Black Pendulum (layer 25).** My first fit used clock shift `k = 3`, matching every reading, but layer 26 would not decrypt. I had indexed physical ticks off by one against the intended convention. The right answer was `k = 2`.
2. **Relative Datum (layer 26).** "Corrupted range IDs" means all 18 stations that don't match the true beacon, including the 15 that agree on the false one. Listing only the 3 random errors fails.
3. **Cold Constellation (layer 10).** Estimating the transform from two nearby fiducials amplified rounding error so much that nothing matched. Using the two fiducials farthest apart fixed it.

## Flag

```
BYPASS_CTF{cordyceps_census_d2cb6be32e9057854b43abc5ade69799}
```
