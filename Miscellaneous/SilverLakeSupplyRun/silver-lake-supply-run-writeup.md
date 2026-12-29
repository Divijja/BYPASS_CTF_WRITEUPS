# Silver Lake Supply Run — Writeup

Dec 27, 2026 · @Ashwin

## Overview

I recovered the flag `BYPASS_CTF{0n3_m0r3_m1l3_83f0r3_d4wn}` by solving two chains of puzzles, where each answer is the decryption key for what comes next.

- **Author of the challenge:** jasuskixd
- **Points:** 150
- **Given:** one JSON file, `Silver_Lake_Supply_Run.txt` (about 200 KB)

The file has three layers:

1. A supply register of 43 optimization and counting puzzles, ending in an archive token.
2. A sealed archive holding a budgeted route problem, whose answer starts the second chain.
3. 18 encrypted records with two puzzles each, followed by the flag.

There is no shortcut through the crypto. The work is reading each specification exactly and writing a solver for it.

## Stage 1: the supply register

The register object spells out the scheme. The first puzzle is in the clear, and every later page is encrypted with the previous answer:

- **Key:** SHA-256 of the previous result as compact JSON
- **Keystream:** BLAKE2s over `nonce || counter`, 32 bytes per block, XORed with the ciphertext
- **Check:** SHA-256 of the plaintext is given, so a wrong answer shows up immediately

```python
def decrypt(page, previous_answer):
    key = hashlib.sha256(json.dumps(previous_answer, separators=(',', ':')).encode()).digest()
    ct = bytes.fromhex(page["ciphertext"])
    nonce = bytes.fromhex(page["nonce"])
    stream = b''
    i = 0
    while len(stream) < len(ct):
        stream += hashlib.blake2s(nonce + struct.pack('>I', i), key=key, digest_size=32).digest()
        i += 1
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    assert hashlib.sha256(pt).hexdigest() == page["digest"], "previous answer is wrong"
    return pt
```

I wrote a driver that decrypts until it meets a puzzle type it has no solver for, prints it, and stops. I added one solver at a time and reran.

| Family | Examples from the register | Technique |
|---|---|---|
| Grid and path | Two couriers, shelter approach, domino placement | Dynamic programming with path counting |
| Routing | Fuel voucher, departures, gate network, night tour | Dijkstra or DP over an expanded state |
| Selection and packing | Rooted stores, crew assignment, resource allocations | Knapsack, bitmask DP or brute force |
| Huge step counts | Emergency register, forbidden strings | Matrix exponentiation |
| Other | Supply game, radio route, ration flow | Grundy numbers, exact fractions, min-cost flow |

The 43rd answer unlocked a final page holding the ASCII archive token.

## Stage 2: sealed archive and dispatch route

The token opens `sealed_archive`, using the recipe in its descriptor: SHA-256 of the token as key, HMAC-SHA256 in counter mode as keystream, then zlib inflate. The result matched the stated hash at 129,686 bytes.

```python
key = hashlib.sha256(token).digest()
ct = base64.b64decode(archive["data"])
stream = b''.join(hmac.new(key, nonce + struct.pack('>I', i), hashlib.sha256).digest()
                  for i in range(len(ct) // 32 + 1))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
```

The first line of the plaintext is JSON with 57 layers of edges `[prior, dest, cost, reward]`, a budget of 228 and a glyph table. The remaining lines are 19 encrypted records.

I ran a DP over (node, cost so far), maximizing reward and breaking ties by the smallest node sequence. Reading the glyph at each layer's destination spelled:

```
DISPATCH-49B3DB2155283054E44965D0376B2853CB38D65D00662998
```

That string decrypts record 1. Each record uses `SHAKE256("WS" || sequence || previous)` as its keystream, where `previous` is the last record's answers joined by newlines.

## Stage 3: the eighteen records

Each record holds two puzzles, and both answers must match the canonical format exactly. A successful decryption of the next record is the proof.

| Record | Puzzles | How I solved them |
|---|---|---|
| 1 | Invented language; stable matching | Parsed prefixes and suffixes; tried all 9! matchings |
| 2 | Polyform tiling; ordered itinerary | Exact-cover backtracking; subset DP |
| 3 | Sequence alignment; instrument placement | DP; branch and bound |
| 4 | Unknown postfix operators; number grid with cages | Tried all operator maps; backtracking |
| 5 | Noisy pendulum sensor; crews sharing a rig | Simulated backwards from the final state; branch and bound |
| 6 | Exact subset audit; job shop | Meet in the middle; memoized search |
| 7 | Hidden trajectory; hidden-state decoding | Brute force over motion parameters; Viterbi |
| 8 | State machine output; balanced graph cut | Inverted the table; brute force |
| 9 | Scrambled registries; channel coloring | Recovered the axis transform; branch and bound |
| 10 | Corrupted polynomial shares; noisy recurrence | Berlekamp–Welch; random sampling with Gaussian elimination |
| 11 | State machine recovery; three-budget knapsack | Majority vote on traces; DP |
| 12 | Ultrametric tree; seating logic | Majority per pair then merge; all 10! orders |
| 13 | Weighted parser; nonogram with erased runs | CYK; line solver with probing |
| 14 | Hidden network; timed gates and route | Sampled linear solves; multi-constraint Dijkstra |
| 15 | Affine operators; quadratic S-box with noise | Fitted and inverted; random sampling over GF(2) |
| 16 | Polygon triangulation; locked labyrinth | Interval DP; state-space search |
| 17 | Unknown virtual machine; integer lifts | Tried all 5040 opcode maps; ran in reverse |
| 18 | Mixed radix digits; 34-bit subset | Recovered the digit permutation; meet in the middle |

The line after record 18 decrypts to the flag:

```
BYPASS_CTF{0n3_m0r3_m1l3_83f0r3_d4wn}
```

## Where I got stuck, and takeaways

Two wrong answers cost me time, and both came from reading a detail too loosely.

**Convoy grouping (register puzzle 18).** The goal was to minimize the largest group cost, then take the smallest vector of group ends. My DP kept only the best suffix at each step, which is wrong for a min-of-max objective. The fix was to find the optimal maximum first, then pick each group end greedily while staying within it.

**Pendulum sensor (record 5).** My fit matched 25 readings exactly with a clock shift of 1, yet record 6 would not decrypt. I checked the other answer in that record with an exhaustive solver, and it held. The cause was indexing: the position sampled on tick t is the state after t + 1 updates, so the shift is 0.

What I would tell someone attempting it:

- Automate the chain early, so each new puzzle only needs a solver.
- Treat the next decryption as the unit test.
- Read tie-break rules carefully, because an optimal value with the wrong witness still fails.
- A model that fits the data perfectly can still be off by one in how it is reported.
