# Quarantine Ward Six writeup

Dec 27, 2026 · @Ashwin

## The challenge

Quarantine Ward Six (100 points, by jasuskixd) gives a single SQLite file, a terminal abandoned by FEDRA personnel. The description says the medical register versions contradict each other and some entries were rewritten. The flag format is `BYPASS_CTF{...}`.

I opened it read-only and found four tables:

| Table | Rows | Contents |
|---|---|---|
| note | 1 | A readout explaining how the register is built |
| patient | 589 | Revision records: id, generation, before, after, patch, crc |
| commits | 31 | The committed head hash for each patient |
| sealed_notes | 1 | A JSON body with a salt, a decryption rule and 22 encrypted pages |

The readout and the decryption rule together describe the whole path. Rebuild the register to get a first key, then use each page's answer as the key to the next.

## Rebuilding the medical register

The trick is to walk each chain backwards from the committed hash, not forwards from the base record. Each patient has 19 records, including forks and bad replicas, and an unused branch can still have a valid CRC.

For each of the 31 committed hashes:

1. Find the record whose `after` equals the current hash and whose CRC32 matches its patch text exactly as stored.
2. Note the patch, then move to that record's `before` hash.
3. Stop at the all-zero hash.
4. Replay forwards. `base` sets four cells and `add` applies a signed increment to one cell.
5. Check after every step that SHA-256 of the compact JSON cell array equals `after`.

```python
while cur != '0'*64:
    cand = {(r[2], r[4].strip()) for r in rows
            if r[0] == pid and r[3] == cur and zlib.crc32(r[4].encode()) == r[5]}
    assert len(cand) == 1
    before, patch = cand.pop()
    chain.append((patch, before, cur))
    cur = before
```

Every step had exactly one candidate, and every hash matched. The first key is SHA-256 of the compact JSON array of `[id, final cells]` pairs sorted by id:

```
7e4d6f02c3485cf0468c2ec8657f4e9efd3502c51119222f13454ab3791d1fbf
```

## Opening the sealed field notes

Each page is XORed with an HMAC-SHA256 keystream and then zlib-compressed underneath. The key comes from the previous answer, so the pages can't be skipped. Each page also carries a SHA-256 of its plaintext, which confirms that an answer was right.

```python
def openpage(n, prev):
    body = base64.b64decode(pages[n-1]['body'])
    key = hashlib.sha256(prev.encode() + salt).digest()
    ks, i = b'', 0
    while len(ks) < len(body):
        ks += hmac.new(key, struct.pack('>HI', n, i), 'sha256').digest()
        i += 1
    pt = zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))
    assert hashlib.sha256(pt).hexdigest() == pages[n-1]['sha256']
    return pt.decode()
```

## Solving notes 1 to 21

I wrote one solver per puzzle type and a runner that fed each answer into the next page.

### Notes 1 to 7

1. **Payment reconciliation.** I took the most common clock offset per terminal and removed duplicate records (1364 events became 1194). Payments and credits were grouped by terminal, auth code, rate and converted amount, then paired in time order. After applying refunds with integer half-up rounding, 11 balances disagreed.
2. **Split journal.** The clock offsets were -473 (amber) and +219 (obsidian). For each header I tried every amber and obsidian half within two ticks and kept pairs matching the digest. Walking back from the terminal digest gave the 42-record chain, past the valid forks.
3. **Burrows-Wheeler archive.** A majority vote over the witnesses gave the initial move-to-front table. I decoded each file, tried all 69 primary indices against its CRC32, then chained the 16 blocks by parent tag and checked the archive hash.
4. **Unknown alphabet.** This is a constraint search over the split points of 224 examples, using the prefix-free rule. It found one dictionary for all 32 symbols, and the 140-character decode matched the CRC.
5. **Chronology.** I listed the position sets for each group that met both sums and the precedence rules. A backtracking search joined the six groups, checked against the final CRC32.
6. **Damaged inscriptions.** From each copy I generated every string one indel and one substitution away. I kept the one with the right CRC32 that was within edit distance two of all nine copies.
7. **Job shop.** A memoised search over dispatch states gave makespan 33, and trying jobs in order made the sequence lexicographically smallest.

### Notes 8 to 21

| Note | Puzzle | Method |
|---|---|---|
| 8 | Seating order | Backtracking, most constrained person first |
| 9 | Arithmetic coding | Decode with exact Fraction arithmetic, check CRC32 |
| 10 | Homography with false points | Fit random 4-point samples, keep the model with at most 5 outliers |
| 11 | Quadratic channel clocks | Fit triples of tie points, take the best, solve for the tick |
| 12 | Station offsets, 6 false | Random spanning trees until at most 6 constraints fail |
| 13 | Rotated ring fragments | Undo each rotation, majority vote per cell of the 101-cell ring |
| 14 | XOR stripes | Drop bad CRCs, rebuild the lost lane by XOR |
| 15 | Journal replay | Replay xor, rename, checkpoint and rollback in sequence order |
| 16 | Permuted byte lanes | Majority vote for each column's source position and mask |
| 17 | Chained frames | Undo the XOR feedback, keep valid CRCs, follow parent links |
| 18 | Affine byte cipher | Brute force multiplier and bias, then invert the feedback |
| 19 | Binary scan image | Find marker `9d5352`, verify digests, walk parents from the terminal |
| 20 | Polynomials over F257 | Solve from 6-point subsets, keep the fit most packets agree with |
| 21 | Noisy row replicas | Try per-byte values from the five replicas until the CRC32 matches |

## Flag

The answer to note 21 opens page 22, which is the flag:

```
BYPASS_CTF{7h3_d00r5_cl053d_47_d4wn}
```

## What made it solvable

- Trust the commit, not the newest record. Walking backwards from committed hashes removes the rewritten branches.
- A valid CRC is not proof. Only the hash chain showed which records were genuine.
- Use the built-in checks. Page hashes, CRCs and digests let me catch a wrong answer at once.
