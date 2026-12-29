# Boston Ash Archive

**Author:** jasuskixd · **File:** `Boston_Ash_Archive.sqlite` (675,840 bytes)

**Flag:** `BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}`

> A fire destroyed a FEDRA administrative wing in Boston, leaving behind a storage archive that appeared beyond recovery. Its remaining data contains damaged fragments, competing revisions and references to records that no longer seem to exist.

## Overview

The challenge is a stack of layers. Each one hands you exactly what you need for the next.

1. A damaged RAID-like sector volume
2. A damaged page journal
3. A chain of 32 encoded objects that yields a token
4. A sealed evidence archive opened with that token
5. Twenty locked records, where each record's answers are the key to the next

Almost every layer includes false calibration data or decoy revisions, plus a hash or checksum to test a candidate against. My approach throughout was to fit by consensus, then accept a result only once it verified.

## Layer 1: the sector volume

The `volume` table describes the format. 2,520 sectors are spread over 12 stations, forming 234 stripes of 8 data lanes, with 3 stations missing per stripe.

**Address map.** `tag = a*logical + b mod 65521`, with 6 of 27 probes false. I solved `(a, b)` from every pair of probes and took the majority: `a = 52780`, `b = 49756`, which matches the 21 good probes.

**Field points.** Each station is an evaluation point `x` in GF(256) (polynomial `0x11b`), and probe power `j` records `x^j`. There are only 255 candidates per station, so I picked the one matching the most probes.

**Bus scrambling.** Within each 8-byte word:

```
physical[i] = logical[perm[i]] ^ mask[i] ^ ((tag*17 + station*11 + word_offset + i) & 255)
```

The calibration probes are at `tag = station = 0`. For each output byte I voted on the `(perm, mask)` pair.

**Decoding.** For each stripe I dropped sectors with a bad CRC32, descrambled the rest, and tried combinations of 8 stations and their competing copies. I interpolated each byte column and kept the combination whose 1,024 bytes matched `stripe_hash`. All 234 stripes resolved. Truncating and inflating gave a 286,720-byte SQLite database with a matching SHA-256.

## Layer 2: the page journal

The inner database has `page_map`, `journal` and `calibration` tables.

- The address map is affine again (`a = 12588`, `b = 26115`, 6 false rows).
- Revision 0 is a full page. Later payloads are XOR deltas against a parent identified by digest.
- Starting from the all-zero parent, I applied every CRC-valid delta whose result matched its 12-byte digest, then kept the generation named in `page_map`.

All 116 pages resolved. The concatenation inflates to a third database.

## Layer 3: 32 encoded objects

This database has a `catalog` of 32 objects, each with its own encoding, and a `fragments` table. Every object decodes to a 192-byte block:

```
"RBL7" | sequence:u16 | next_object_id:12 | share_len:u8 | share | padding | CRC32
```

That header and CRC give a test for each decoder. The encodings included erasure coding, BWT, Huffman, Hamming-corrected nibbles, NRZI with bit stuffing, Merkle-selected generations, prime-field polynomial sectors, fixed bus permutations and affine word transforms. The decoders are all in `solve/v.py`.

Following the chain from the entry object and XORing all 32 shares gives a 64-character token:

```
45d7a76f213668f23547840b8f8f473bd12a51839ba4e7f2dcfa395645d51eb0
```

## Layer 4: the sealed evidence

Back in the original file, `sealed_evidence` describes its own cipher:

```python
key = sha256(token).digest()
ks  = b"".join(hmac.new(key, nonce + i.to_bytes(4, "big"), "sha256").digest() for i in count)
plaintext = zlib.decompress(xor(ciphertext, ks))
```

The token is used as ASCII text. The result is a 159,744-byte SQLite database whose SHA-256 matches.

It holds one more journal. Walking it from the trusted terminal digest back to the zero parent gives 10 frames:

```
DISPATCH-7F28A63F4593D42F905D8196743FA30CE3D93266E8DAFF88
```

This dispatch string, not the token, is the key for the first record.

## Layer 5: the twenty records

Each record is reassembled from CRC-valid fragments and decrypted with:

```python
ks = shake_256(b"BI" + seq.to_bytes(4, "big") + previous.encode()).digest(len(ct))
plaintext = zlib.decompress(xor(ct, ks))
```

`previous` is the dispatch for record 1, and afterwards the previous record's answers.

**The catch:** records 1 to 19 each contain *two* puzzles, and the next key is both answers joined by a newline. I first parsed only one puzzle from record 1. I solved it, got exactly the stated 260 faults, and record 2 still would not decrypt. The payload was about 2.6 KB longer than the file I had extracted, which led me to the second puzzle.

| # | Puzzle | Method |
|---|--------|--------|
| 1 | Phase Mesh | Randomised restarts and majority refinement until exactly 260 faults |
| 1 | Fragment Pool | Reassemble CRC-valid fragments, follow the BLAKE2s chain |
| 2 | Causal Order | Exact-cover backtracking over the group constraints |
| 2 | Twofold Inventory | Meet-in-the-middle split by class |
| 3 | Scarred Inscription | Undo one indel and one substitution, filter by CRC32 |
| 3 | Lane Permutation | Vote on lane permutation and mask |
| 4 | Perspective Survey | Fit the homography from 4-point subsets with exact fractions |
| 4 | Unglossed Register | Backtracking over a prefix-free code |
| 5 | Shared Rig | Branch and bound with a DP lower bound |
| 5 | Trellis Echo | Brute-force the masks, then Viterbi |
| 6 | Fragmented Seating | Try all 10! permutations |
| 6 | Hidden Dendrite | Median of replicates, then single linkage |
| 7 | Affine Transport | Brute-force `(a, b)`, undo the feedback |
| 7 | Composite Register | RANSAC linear solve mod 257 |
| 8 | Sheared Codebook | Vote on bit positions and polarity, then Hamming correction |
| 8 | Binary Lattice | Walsh-Hadamard transform to recover each parity mask |
| 9 | Broken Directory | Parse both header layouts, DFS the parent chain |
| 9 | Factory Interlock | Branch and bound job shop |
| 10 | Directory Rollback | Replay the journal in sequence order |
| 10 | Redundant Delta Log | Per-byte candidates checked against CRC32 |
| 11 | Circular Bloom | DFS over k-mers, pruned by read pairs |
| 11 | Sequence Alignment | Suffix DP with D < I < M tie-break |
| 12 | Drifted Public Clocks | Fit quadratics from 3 points, take integer roots |
| 12 | Residue Chronicle | RANSAC each channel, CRT on random subsets |
| 13 | Differential Stream | Undo the XOR delta, follow CRC parent links |
| 13 | Adjacent Powers | The probes give `p` directly; invert it |
| 14 | Sable Grammar | Strip affixes, share stems across subject and object roles |
| 14 | Numbered Shares | Recover `x`, then RANSAC a degree-11 polynomial |
| 15 | Carved Record Trail | Carve by marker, follow the digest chain |
| 15 | Anonymous Erasure Rows | Interpolation mod 257 |
| 16 | Masked Parity Volume | Recover the bus map, fill erasures by XOR parity |
| 16 | Drift Register | Brute-force gain, bias and period |
| 17 | Rational Refraction | Linearise `y*D(x) = N(x)` and RANSAC |
| 17 | Sealed Cargo | Exhaustive bin packing |
| 18 | Unwritten Parities | Gaussian elimination over GF(2) |
| 18 | Textile Codec | Undo the runs and MTF, try every BWT row against CRC32 |
| 19 | Fractional Press | Arithmetic decoding with exact fractions |
| 19 | Stripe Morgue | Find the 8-shard subset with exactly two bad shards |

Record 20 is not a puzzle. Decrypting it with the answers from record 19 gives 37 bytes:

```
BYPASS_CTF{c1nd3r5_c4nn07_8ury_7ru7h}
```

## Takeaways

- Read the format descriptions closely. They are stored next to the data at every layer.
- With corrupted calibration data, consensus fitting plus a hash check is enough. There is no need to identify the bad rows first.
- When a correct-looking answer fails to unlock the next stage, check that you parsed the whole payload.

## Solver scripts

These are in `solve/`, as used during the solve. They are working scripts rather than a one-command pipeline: they take or assume local paths, and `L.py` expects an `out/` folder next to the script folder.

| Stage | Script |
|-------|--------|
| Sector volume | `s.py` |
| Page journal | `t.py` |
| 32-object chain | `v.py` |
| Sealed evidence | `w.py` |
| Evidence journal | `x.py` |
| Record loader and helpers | `L.py`, `lib.py` |
| Records 1 to 19 | `s1.py`, `s1b.py`, `s2.py` to `s19.py` |

The remaining files are inspection helpers.
