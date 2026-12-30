# FEDRA Blackout Logs (150 pts)

Author: jasuskixd
Flag: `BYPASS_CTF{7h3_c17y_n3v3r_w0k3}`

> When Boston's quarantine zone lost power, FEDRA personnel abandoned a storage device containing their final operational records. Parts of the device are unreadable, while other sections contain overlapping copies of the same information. A surviving record of the last completed operation may still exist among the damaged blocks.

The challenge gives you one disk image. I expected a quick carve-and-grep. It turned out to be three layers deep, and the last layer is a chain of 32 small puzzles where every answer unlocks the next stage. Here's how it went.

## Layer 1: the BLKCAP7 image

`file` had no idea what it was, and grepping for the flag found nothing. The first bytes read `BLKCAP7`, followed by a length and a big JSON blob. That JSON turned out to be the format spec, which helped a lot. After it come 1,383 fixed-size records, 1,040 bytes each:

```
'BSEC' | u16 tag | u16 generation | u8 kind | u8 | u16 size | 1024-byte body | crc32
```

Three things make this layer annoying.

The tags are scrambled. A block's physical tag is the logical address pushed through a hidden XOR wiring: one mask (`0x8420`) plus a per-bit image for each address bit. The spec includes a calibration table of logical/physical pairs. The power-of-two entries give most of the bit images for free. The few that were missing I brute-forced until every calibration pair checked out. With the wiring known, I inverted all 65,536 tags in one go.

Old copies are still on the disk. Several generations of the same block have perfectly valid CRCs, so CRC alone can't tell you which one is current. The spec names a trusted root (`7095`, generation 19). From there I walked the index blocks downward by SHA-256 and only accepted a child whose hash its parent commits to. That cleanly ignores all the stale generations.

Data lanes are missing. Each of the 205 extents lists its data lanes, a parity lane and a digest, and every single extent had exactly one lane gone. XORing the parity block with the surviving lanes rebuilds it, and the extent digest confirms the result.

Joining the extents and inflating gave me a 1 MB archive whose hash matched the one in the spec. One layer done.

## Layer 2: the inner BLKT2 disk

The archive is another disk: 512-byte sectors tagged `CLK2`, `HIX2`, `PLF2` and `PLX4`, with plenty of junk mixed in.

The key is in sector 0. Bytes 6 to 37 hold the SHA-256 digest of the newest `HIX2` index entry. Each entry stores `seq | tick | id | prev_digest`, so starting from that digest and following `prev` backwards gives the 24 real entries. The decoy forks never connect to the anchor, so they drop out without any special handling.

Each index entry describes a 32-byte payload stored as two 16-byte halves on two different media (the `PLF2` sectors), XORed with the previous entry's digest. I didn't try to be clever. For each entry I tried every A×B pair of halves and kept the one where

```
SHA256(seq | tick | id | prev | (A‖B XOR prev)) == digest
```

Most payloads were just notes. The three starting with `D` were zlib chunks numbered 0 to 2. Stitched together and inflated, they gave:

```
DISPATCH-6B135D94C2FF86ABE173F6AAD456048318C448D4A7F0D180
```

That looked like a flag and isn't one. It's the key to the next layer.

## Layer 3: the PLX4 vault

There were 435 `PLX4` sectors left that I hadn't used. Sectors 1339 and 1340 stood out because they were low-entropy text, and they explain the vault:

```
stage_n = zlib( ciphertext XOR SHAKE256("BA" || u32be(n) || previous_answers) )
```

There are 17 stages. Stage 1 is keyed with the dispatch string. Every later stage is keyed with the two answers from the stage before, joined by a newline. Stage 17 holds the flag.

Each stage unpacks to two "records". A record is a title, a spec saying exactly what the canonical answer looks like, and a handful of evidence files. The puzzles are all over the place: data carving, codecs, scheduling, geometry, a made-up language, even a small genome assembly.

The nice part is that the vault checks your work. A wrong answer means the next stage won't inflate, and some records also include an `answer_sha256`. So I never had to wonder whether a solution was right. I wrote a small driver that decrypts a stage, unpacks its records into folders, runs the matching solver on each, and feeds the joined answers into the next stage.

### The puzzles

| Stage | Puzzle | What I did |
|---|---|---|
| 1 | Carved Record Trail | Scan for the `9d5352` magic, keep records whose CRC and truncated SHA-256 both check, then walk the `prev` links back from the terminal digest. |
| 1 | Last Logbook: Anonymous Media | Each entry is split across two media. I try every amber×obsidian pair against each header digest, follow parents from the terminal, and hash the joined text. |
| 2 | Red Dispatch: Shared Rig | Assign two jobs per crew with a shared-rig time constraint: branch and bound with a memoised lower bound, lexicographic tie-break. |
| 2 | Archive of Echoes: Broken Directory | Blocks come in two header layouts with XOR+RLE encoding. I decode both and keep the CRC-valid ones, then backtrack the CRC-linked order to the archive SHA-256. |
| 3 | Matching Vault | Learn the signature transform (each target column = ±source column + offset) from calibration pairs, then match. |
| 3 | Scarred Inscription | Find the string within edit distance 2 of all its noisy copies by local search over a median string, checked by CRC. |
| 4 | Factory Interlock | Job shop: iterative deepening on makespan with DFS and memoised dead states; returns the lexicographically first schedule. |
| 4 | Drifted Public Clocks | Quadratic clock fits through exact rational triples, then invert the targets. |
| 5 | Reordered Alphabet | Build the scrambled-Base32 alphabet from examples, join the CRC-valid records in order, Base32-decode. |
| 5 | Calibration Film | Map pixel colour to nibble through calibration, undo each row's shift, pack the nibbles. |
| 6 | Causal Order | CP-SAT with precedence and group sum constraints, enumerating solutions until the order CRC matches. |
| 6 | Textile Codec | Majority-vote the MTF table, then run inverse MTF → inverse BWT (trying every primary index against the CRC) and order the blocks by their CRC links. |
| 7 | Transposed Bitplanes | Run-length decode the 8 planes, vote each plane's source bit and polarity from samples, rebuild the bytes, check the SHA-256. |
| 7 | Masked Parity Volume | Vote each column's permutation and XOR mask from probes, fill the one erased cell per row from parity. |
| 8 | Trajectory Forge | Constant acceleration from an anchored start: enumerate per-axis (v, a) that hit frame 1 and check every frame. |
| 8 | Erased Stripes | RAID-style stripes: rebuild the one missing lane per stripe with XOR parity, then check the archive SHA-256. |
| 9 | Twofold Inventory | Meet-in-the-middle over (mass, flux, class-count vector). |
| 9 | Signed Road Register | Signed distance constraints with false edges: random spanning trees, keep the one with the fewest violations. |
| 10 | Sable Grammar: Fractured Dialects | Parse word order and affixes by tense (`um`/`es`/`ak`) and number (`or`/`il`), vote the roots from glosses, translate the queries. |
| 10 | Overlapping Export | Rotated, overlapping windows of a 101-cell ring. Undo each record's rotation and merge. |
| 11 | Fragment Pool | Group pages by id, check their CRCs, try every page combination per frame against CRC32 + BLAKE2s, then follow the chain. |
| 11 | Fragmented Seating | Backtracking over seat assignments. |
| 12 | Anonymous Erasure Rows | Lanes map to x coordinates through calibration. Interpolate a degree-5 polynomial per stripe over F_p; its coefficients are the bytes. |
| 12 | Mosaic of Salt: Damaged Tesserae | Edge-matching jigsaw: all rotations, border-darkness masks, backtracking from the anchor tile. |
| 13 | Drift Register | Per-device `raw = g·t + b + ⌊t/q⌋`, voted over (g, q); invert events, sort. |
| 13 | Redundant Delta Log | Several noisy copies of each XOR-delta row. Try the observed value set at each position until the CRC matches. |
| 14 | Circular Bloom: Repeated Islands | De Bruijn assembly of a circular genome from canonical k-mer counts, Eulerian-circuit enumeration, paired bridges to disambiguate. |
| 14 | Threefold Budget | 3-D knapsack with CP-SAT: optimum first, then fix items in id order to get the lexicographic selection. |
| 15 | Unglossed Register | Segment compounds by constraint propagation over lexeme lengths 2–4 with a prefix-free check, then decode the long inscription. |
| 15 | Stripe Morgue | Reed–Solomon over the card's field. In each group, find the degree-k fit that exactly 2 shards disagree with; those are the corrupt shard IDs. Then decode the length-prefixed, CRC-framed chunks. |
| 16 | Affine Transport | Vote `y = a·x + b mod 256` (a odd) from calibration, then invert the feedback stream `x = a⁻¹(y−b) ^ prev`. |
| 16 | Differential Stream | The chunk key is `(prev_crc ^ seq·41) & 255`. Undo the XOR-delta, check the CRC, follow the CRC chain to the terminal. |


Three of these took the most time.

Red Dispatch is crews and jobs where every crew shares one rig, so rig time windows can't overlap. Branch and bound with a memoised lower bound finds the optimum fast. The fiddly part was the lexicographic tie-break between assignments with equal cost.

Textile Codec is a reverse pipeline. The MTF table comes from noisy witnesses, so I took the majority value for each entry. Then inverse MTF, then inverse BWT. The BWT primary index isn't given, so I tried every possible index against each block's CRC. A last backtrack over the CRC links puts the blocks in order.

Circular Bloom is genome assembly on a circular sequence with repeats. I turned k-mer counts into copy numbers by dividing by the sequencing depth, enumerated Eulerian circuits from the anchor k-mer, and used the paired-read bridges to rule out every circuit except the real one.

Matching Vault (stage 3) tripped me up briefly. My first attempt voted the signature transform over all left/right record pairs, which is mostly noise. Switching to the provided calibration pairs, and counting how often each offset appears rather than picking the largest one, fixed it.

## Getting the flag

Once all 32 answers were in place, stage 17 decrypted and inflated to:

```
BYPASS_CTF{7h3_c17y_n3v3r_w0k3}
```

## Running the solver

Everything is in `fedra_solve.py`, which covers all three layers and the 32 puzzle solvers.

```
pip install numpy ortools
python3 fedra_solve.py FEDRA_Blackout_Logs.img
```

It takes about 40 seconds and writes the unpacked stage files to `./work_fedra/` so you can poke at them.
