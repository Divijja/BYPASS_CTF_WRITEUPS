# Seraphite Headcount (100 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{n0_0n3_15_ju57_4_num83r}`

> A fragmented Seraphite settlement register lists its residents in unusual arrangements. The missing names and positions were recorded indirectly through witness observations and comparisons between groups.

## First look

We get one file, `Seraphite_Headcount.csv`, with three columns: `kind,index,data`. It has only a few dozen rows, but some of the JSON cells are huge.

| kind | rows | what it holds |
|---|---|---|
| `control` | 1 | how to build the starting token |
| `census` | 3 | three small puzzles |
| `notebook` | 1 | salt and decryption rule |
| `page` | 21 | SHA256 of each plaintext |
| `body` | 21 | base64 ciphertext |

So it is a chain. Solving the census gives a token, the token decrypts note 1, the answer to note 1 decrypts note 2, and so on up to note 21.

## Stage 0: the census

| # | puzzle | method |
|---|---|---|
| 1 | 5x5 Latin square from 40 pair sums | row-by-row backtracking |
| 2 | order 8 residents from distance offsets | all 8! permutations |
| 3 | 13 witness bits from exact-count groups | all 2^13 vectors |

Each had exactly one solution. The token is the SHA256 of the three answers as a compact JSON array:

```
[[[2,4,1,5,3],[3,5,2,1,4],[1,3,5,4,2],[4,1,3,2,5],[5,2,4,3,1]],[5,1,2,3,4,0,6,7],[1,0,1,0,1,1,0,1,0,1,0,1,0]]

09515f1c3c5aa28218aafb219a984771dfd48db47aefb7c889b13182fbaa50fe
```

## The decryption routine

The notebook row spells it out: the key is `SHA256(previous_answer || salt)`, the keystream is HMAC-SHA256 over `uint16be(n) || uint32be(counter)`, and the result of the XOR is zlib-compressed.

```python
def dec(n, prev_answer):
    body = base64.b64decode(bodies[n])
    key = hashlib.sha256(prev_answer.encode() + salt).digest()
    ks, c = b'', 0
    while len(ks) < len(body):
        ks += hmac.new(key, struct.pack('>HI', n, c), hashlib.sha256).digest()
        c += 1
    out = zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))
    assert hashlib.sha256(out).hexdigest() == pages[n]['sha256']
    return out.decode()
```

This is a handy oracle. A wrong answer makes zlib fail, so I always knew whether a stage was really solved.

## The 21 notes

| # | challenge | how I solved it |
|---|---|---|
| 1 | Match a star plate to a catalog (rotation, scale, shift, possible mirror) | Tried candidate star pairs for two fiducials, then least-squares refit. 42 matches, scale about 1.73, mirrored |
| 2 | 24x24 nonogram with erased run lengths | Line DP, quadrant and diagonal counts, probing and backtracking |
| 3 | 8x8 sum cages | Domain propagation and backtracking |
| 4 | 19 polyforms on a 9x9 board with holes | Exact cover search using the anchor points |
| 5 | 3-D survey frames and a beacon | See below |
| 6 | Pick a subset of 36 items matching mass, flux and class counts | Meet in the middle |
| 7 | Infer gate schedules, then route through the network | Brute force each gate, then best-first search over (node, checkpoints, colours, voucher) |
| 8 | 13x13 image from parity checks | Gaussian elimination over GF(2) |
| 9 | Recover a 25-vertex graph from noisy neighbour sums | Matched the permutation from calibration, then solved random subsets of probes until at most 6 were wrong |
| 10 | 8-bit permutation with degree-2 output bits | Solved the 37 ANF coefficients per bit from random samples, keeping the lowest-error fit |
| 11 | Balanced min cut with quotas | Enumerated all left sets |
| 12 | Align five 3-D point clouds | Tried all 48 signed axis permutations and voted on the translation |
| 13 | Minimum-cost stable matching, 9x9 | All 9! matchings |
| 14 | Cheapest route with precedence rules | Bitmask DP |
| 15 | Minimum-cost 4-colouring | Branch and bound |
| 16 | 34-bit vector with 15 ones | Meet in the middle |
| 17 | 2-D survey frames and a beacon | Same idea as note 5 |
| 18 | Rebuild a 32-leaf tree from repeated distances | Took the most common value per pair, then merged by height |
| 19 | Min-cost flow, 21 units | Successive shortest paths |
| 20 | Order 24 stations with 6 false offsets | Random spanning trees until only 6 constraints failed |
| 21 | Final note | The flag |

## Where I got stuck: note 5

There are five local coordinate frames, each related to F0 by a signed axis permutation, an integer scale and a shift. For each pair of frames I tried every permutation and scale ratio and kept the one with exactly 10 agreeing ties. That left 3 bad ties per pair, 18 in total.

With everything in global coordinates, two beacons showed up:

- `(-725,-99,-409)`, supported by 17 stations (the real one)
- `(-451,37,-91)`, supported by 15 stations (the decoy)

The description says "three readings were altered", so I submitted only those three (`S07,S16,S19`) as the corrupted ranges. zlib rejected it, even though every transform checked out.

The fix was to treat **every** station that does not support the true beacon as corrupted: the 3 altered ones plus the 15 decoys, 18 in total.

```
-725,-99,-409|01T02,01T07,01T11,03T02,03T07,03T11,12T02,12T07,12T11,14T02,14T07,14T11,23T02,23T07,23T11,34T02,34T07,34T11|S02,S05,S07,S08,S09,S13,S15,S16,S18,S19,S20,S21,S24,S25,S27,S28,S29,S31
```

Note 17 uses the same convention, and its description says so directly.

A smaller trap of my own on note 17: a Python lambda captured the loop variables late, so every frame used the last transform tried and no beacon appeared. Binding them as default arguments fixed it.

## Flag

```
BYPASS_CTF{n0_0n3_15_ju57_4_num83r}
```

## Takeaways

- The SHA256 and zlib check on every page makes guessing pointless, but it also tells you immediately when an answer is wrong.
- Most stages fall to standard tools: backtracking, meet in the middle, GF(2) elimination, DP and random sampling for noisy data. I used plain Python and NumPy, no SAT solver.
- When an answer format asks for "corrupted" records, check whether decoy data counts too.
