# WLF Roll Call (150 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{3v3ry_m1551n9_f4c3_m4773r3d}`

## Overview

The challenge ships one file, `WLF_Roll_Call.csv`. It turned out to be a two-stage chain: each solved puzzle (or pair of puzzles) produces the key that decrypts the next, so nothing can be skipped.

## Recon

The CSV has columns `type,number,data` and these row types:

| Type | Contents |
|---|---|
| `register` | Describes the encryption scheme |
| `district` | One plaintext puzzle (page 1) |
| `sealed` | Pages 2 to 36, encrypted |
| `archive`, `archive_data` | An encrypted, compressed file |

The `register` row gives everything needed:

- key = SHA256 of the previous answer as compact JSON
- keystream = BLAKE2b(nonce || counter as u32 big-endian, key), 32-byte blocks
- plaintext = ciphertext XOR keystream, checked against a SHA256 digest

The digest is useful: a wrong answer is detected immediately.

## Stage 1: district records

```python
def dec(page, answer):
    d = json.loads(pages[page][2])
    key = hashlib.sha256(json.dumps(answer, separators=(',', ':'),
                         ensure_ascii=True, sort_keys=True).encode()).digest()
    nonce, ct = bytes.fromhex(d['nonce']), bytes.fromhex(d['ciphertext'])
    stream = b''.join(hashlib.blake2b(nonce + i.to_bytes(4, 'big'), key=key,
                      digest_size=32).digest() for i in range(len(ct)//32 + 1))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    return pt if hashlib.sha256(pt).hexdigest() == d['digest'] else None
```

One mistake to avoid: `archive_data` rows reuse the numbers 0 to 6, so indexing every row by `number` overwrites the real pages. I filtered to `district` and `sealed` first.

Pages 1 to 35 are logic puzzles. I wrote a small solver for each, mostly backtracking or brute force:

- **Grid puzzles:** skyscrapers, inequality Latin square, binary puzzle, star battle, rectangle partition, minesweeper, tents, nonogram, Sudoku variants, cages, loop, bridges, mirrors, lamps, queens, dominoes, number path, battleships.
- **Deduction and arithmetic:** truth-tellers and liars, digit guessing, base-8 cryptarithm, identity matching, modular colouring, orderings, parity groups.

The battleship page was too slow as a plain search until I pruned on row and column counts.

Page 36 decrypts to a 64-character hex token.

## The hidden archive

The `archive` row describes the second layer:

- key = SHA256(token as ASCII text)
- keystream = HMAC-SHA256(key, nonce || counter)
- join `archive_data` in order, base64 decode, XOR, then zlib inflate

The output matched the stored SHA256 and was a new file, `WLF Roll Call.csv`.

## Stage 2: recovered dispatch

The new file has:

- 9 `grid` rows forming a Sudoku
- 57 `glyph` rows, each `[row, col, nine symbols]`
- `archive` fragments making up 19 encrypted records

Solving the Sudoku and, for each glyph, taking the symbol at the position of the solved digit gives:

```
DISPATCH-401A2A1E84018525306FDEF2CA79570BDF68DC09BB695500
```

That string is the key for record 1:

```python
def open_record(seq, previous):
    blob = base64.b64decode(''.join(parts[seq][p] for p in sorted(parts[seq])))
    stream = hashlib.shake_256(b'WC' + seq.to_bytes(4, 'big')
                               + previous.encode()).digest(len(blob))
    return zlib.decompress(bytes(a ^ b for a, b in zip(blob, stream))).decode()
```

For every later record, `previous` is the canonical answers of the record before it, joined with a newline. Each of records 1 to 18 holds two puzzles:

| Record | Puzzles | Technique |
|---|---|---|
| 1 | State machine, damaged inscriptions | Inverse transitions; edit candidates filtered by CRC32 |
| 2 | Bin packing, sum cages | Backtracking |
| 3 | Seating, itinerary | Backtracking; bitmask DP |
| 4 | Walking survey, gated route | Exhaustive fit; infer gate periods, then priority search |
| 5 | Two-attribute subset, alias matching | Meet in the middle; Hamming distance |
| 6 | Channel assignment, graph partition | Branch and bound; brute force |
| 7 | Job shop, register matching | Branch and bound; infer the axis transform by majority |
| 8 | 24x24 nonogram, 49 image tiles | Line propagation; edge matching with backtracking |
| 9 | Payment reconciliation, 3-cost knapsack | Correct clocks and match; branch and bound |
| 10 | Unknown code dictionary, drifting clocks | Constraint propagation; parameter search |
| 11 | Star plate matching, invented grammar | Similarity transform fit; segment affixes and stems |
| 12 | Stable matching, event chronology | Brute force; constrained topological search |
| 13 | Labyrinth, crew scheduling | State-space search; DP |
| 14 | Hierarchy, survey datum | Mode of replicates; majority transform and circle intersection |
| 15 | Permutation powers, plate landmarks | Direct inversion; offset voting |
| 16 | Min-cost flow, instrument placement | Successive shortest paths; branch and bound |
| 17 | Polyform exact cover, weighted parsing | Backtracking; CYK |
| 18 | 3D frames and beacon, sequence alignment | Frame propagation and trilateration; DP |

One bug cost me some time on record 14: my Python lambdas captured the loop variables late, so every control point looked corrupted. Binding them as default arguments fixed it.

## Flag

Record 19 decrypts straight to the flag:

```
BYPASS_CTF{3v3ry_m1551n9_f4c3_m4773r3d}
```

## Takeaways

- Check every answer against a digest or a successful inflate before moving on.
- Where several solutions are possible, follow the stated tie-break exactly, since one wrong character changes the key.
- Most "damaged" data falls to majority voting: fit the model the most records agree on, and the rest are the corrupted ones.
