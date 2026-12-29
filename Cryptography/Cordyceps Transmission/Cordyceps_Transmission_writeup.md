# Cordyceps Transmission — misc/crypto (150)

> A terminal recovered from an abandoned Cordyceps research site contains fragments of a Firefly dispatch that never reached its destination. The communication channel suffered repeated failures, leaving damaged symbols and incomplete records throughout the transmission. The sender anticipated some of these failures and built protective measures into the dispatch. Enough of the original information may still survive to recover the report.

**Flag:** `BYPASS_CTF{4_wh15p3r_5urv1v3d_7h3_5p0r35}`

---

## TL;DR

A single `.dat` file turned out to be a **23-stage onion**: an outer container holding 11 differently
error-corrected records (Hamming, cyclic/GF(2) codes, a linear vector-space code, a rate-1/2
convolutional code, Reed–Solomon over `F257`, a repetition code, a 2-D parity grid, Huffman coding, and
a row-parity puzzle), whose concatenated, corrected bytes form a key that XOR-stream-decrypts an
attached archive. That archive held another Reed–Solomon-protected "dispatch" plus 20 further
XOR-encrypted **folios**, each sealed with a key derived (`SHAKE-256`) from the *answers to the
previous folio*. Every folio contained two small, self-contained puzzles (classical coding theory,
linear algebra, number theory, combinatorics, DP, ML-style robust regression, etc.) whose answers
(joined with `\n`) were the KDF input for the next folio. Folio 20 decrypted straight to the flag in
plaintext.

There was no network service and no memory corruption here — purely **structured-data forensics**:
read the spec embedded in each record, pick the matching classical algorithm, and get an uncorrupted
answer out of noisy/erased data.

---

## Recon

```
$ file Cordyceps_Transmission.dat
Cordyceps_Transmission.dat: data

$ xxd Cordyceps_Transmission.dat | head
00000000  ???????? ........                         # 4-byte magic + 4-byte LE length
00000008  7b22 7265 636f 7264 7322 3a5b ...          # '{"records":[...'  — JSON header
```

The file is **not** a known container format: 8 bytes of header, then a JSON blob (`json.JSONDecoder().raw_decode`
on everything after byte 8), then raw ciphertext bytes appended after the JSON ends. The JSON has:

```json
{
  "records": [ {"mode": "...", ...11 of these... } ],
  "archive": {"nonce": "hex", "sha256": "...", ...}
}
```

Each `records[i]` is one "channel" of a transmission, each corrupted/encoded in its own way and
described well enough (field names, parameters) to reverse-engineer the exact code in use. The
`archive` block is a keystream-XOR + zlib-compressed blob whose key is **derived from the corrected
record bytes**, not given directly — so step one is "survive" all 11 channels.

---

## Stage 0 — the 11-channel outer transmission (`s.py`)

Each record carries a `mode` describing its code; the fields differ per mode. The 11 records, in
order, used:

| # | Code | Recovery technique |
|---|------|---------------------|
| 0 | Hamming(8,4)-style (parity bits at 1,2,4,8, data at 3,5,6,7) | Build the codebook for all `2^k` messages, pick nearest-Hamming-distance codeword per received word |
| 1–2 | GF(2) "carry-less multiply" cyclic code (`clmul(v, generator)`) | Same nearest-codeword search, generic over any `enc()` |
| 3 | A 32-value code keyed on parity of `(v&31)` XOR high bit | Same generic nearest-codeword search |
| 4 | Linear code over a supplied `basis` (XOR of basis vectors selected by message bits) | Same generic nearest-codeword search |
| 5 | Rate-1/2 convolutional code, 3-bit shift register, two parity taps (`z&7`, `z&5`) | Viterbi-style dynamic program over the 8 states, minimizing bit-error count, recovering the message plus a 2-bit flush tail |
| 6 | Reed–Solomon over `F257`, errors spread across the codeword | **Berlekamp–Welch** decoder (solve the linear system for error-locator `E(x)` and `E(x)·Q(x)=y·E(x)`, divide out) |
| 7 | Simple repetition code, several noisy copies per nibble | Per-position majority vote |
| 8 | 5×5 blocks with row/column parity (Hamming-code-on-a-grid / SECDED) | Find the single row+column whose parity is wrong and flip that one cell, then unpack the 4×4 data bits |
| 9 | Canonical Huffman code with supplied code **lengths** (no explicit codes) | Rebuild the canonical assignment (`sorted by (length, symbol)`, standard "first code = 0, shift on length increase") and decode bit-by-bit |
| 10 | A set of **parity-only observations**: each row says "XOR of these masked bits = `b`" | For each byte position, brute-force the unique `0..255` value consistent with *all* its parity constraints |

All corrected bytes are concatenated into one **token**. The archive's symmetric key is
`SHA256(token)` *or* `SHA256(hex(token).encode())` — both are tried, the right one makes the
`HMAC-SHA256(key, nonce‖counter)`-keystream XOR decrypt into something that `zlib.decompress`s cleanly
and whose SHA-256 matches `archive.sha256`. That gives `out.bin` (JSON again).

```python
# s.py (trimmed) — generic nearest-codeword decode used for modes 0–4
cw = [enc(v) for v in range(1 << k)]
for w in words:
    v = min(range(1 << k), key=lambda v: bin(cw[v] ^ w).count('1'))
```

---

## Stage 1 — the dispatch and the folio chain (`t.py`)

`out.bin` contains:

* `blocks` — more Reed–Solomon shares (`k=8`, Berlekamp–Welch again) that reconstruct a 57-byte
  "dispatch" string; its CRC32 is checked against `configuration.dispatch_crc`.
* `archive` — a list of **20 base64 ciphertexts**, one per "folio".
* `configuration.dispatch_crc` — the integrity check for the dispatch.

Each folio `i` is decrypted with a keystream from `SHAKE-256(b"SC" + counter_be32(i) + prev_answer)`,
where `prev_answer` for folio 1 is the dispatch bytes, and for every later folio is
`answer_A + b"\n" + answer_B` from the *previous* folio's two puzzles:

```python
def dec(i, prev):
    ct = base64.b64decode(archive[i-1])
    ks = hashlib.shake_256(b'SC' + struct.pack('>I', i) + prev).digest(len(ct))
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
```

Decrypting folio `i` yields a JSON object with two `cryptograms`, each a small, self-contained puzzle
with its own `specification` and `observations`, and (usually) an `answer_sha256` to self-check against.
Solve both, concatenate the two canonical answers with `\n`, and that's the key for folio `i+1`.
`lib.py` holds the shared helpers (`load`, `ob`, `nxt`) used by every per-folio script below.

---

## Stage 2 — the 20 folios

Short version of what each folio actually was (full detail in the scripts):

| Folio | Puzzle A | Puzzle B |
|---|---|---|
| 1 | Recover an unknown Möbius transform `S(x)=(ax+b)/(cx+e)` over `F257` from noisy probes (projective point included via `∞=257`), then invert it on the target | Noisy real-valued regression with an unknown pairwise cross-term; RANSAC over small subsets to find an exact integer model, then flag the 14 outlier rows |
| 2 | Reconstruct an unknown variable-length "glyph" code from example `(gloss, encoded)` pairs via constrained backtracking, then decode a longer ciphertext | Unknown bit-permutation + bit-flip channel feeding a Hamming(7,4) code; brute-force the per-bit mapping, then syndrome-correct and unpack nibbles |
| 3 | "Every output bit = one input bit XOR a shared linear parity XOR a fixed bit" — recover the parity mask per bit via linear algebra over noisy samples, then invert | Unknown affine LCG-like byte cipher (`y=(μx+b) mod 256`), calibrate `(μ,b)` against a small calibration set, run it in reverse |
| 4 | Bit-plane-tagged, permuted, polarity-flipped Hamming(7,4) code — brute-force the permutation/polarity per lane from training pairs, then syndrome-correct | A digit-grid reconstruction (0–3 per cell) under row/col sums and a bounded number of faulty linear "mask" readings — modeled and solved as a **MILP** (`scipy.optimize.milp`) |
| 5 | Discrete log in `(Z/65537)*` via a **baby-step giant-step** style precomputed table (generator `3`), inverting a modular-exponentiation obfuscation | Same bit-permutation/bit-flip channel style as folio 2B, 32-bit this time |
| 6 | **Textile Codec**: undo a Burrows–Wheeler Transform + move-to-front-like "weave", reconstructing candidate primary indices and checking CRC32, chained across 16 fragments by parent/CRC pointers | **Archive of Echoes**: XOR-keyed, RLE-packed, ambiguous-endianness fragments chained by parent pointers into a second archive, verified by CRC32 + final SHA-256 |
| 7 | "Parity-Coupled Permutation": every output bit is one XOR'd input bit plus a shared linear parity of lower bits plus a constant — recovered via randomized linear-algebra sampling tolerant of up to 17 noisy probes | **Latent Channel**: a textbook hidden-Markov/Viterbi minimum-cost state-path problem with explicit transition/emission cost matrices |
| 8 | **Feedback Alphabet**: a self-referential affine stream cipher `c[i] = m[i] + k[i%period] + a·c[i-1] mod 251`; brute-force `(a, period)` against a calibration set, then invert | **Column Cipher**: fixed 7-symbol substitution + fixed positional permutation; solved by brute-forcing the 7! permutations until the ciphertext↔plaintext substitution is self-consistent |
| 9 | **Prism Matrix**: an affine map over `F31`/custom alphabet, chained with a feedback accumulator across blocks, channel-permuted outputs and corrupted calibration labels — solved via random-sample linear regression + majority consensus | **Root Register**: brute-force roots of a monic degree-9 polynomial over a prime field (small enough to just test every `x`) |
| 10 | **Anonymous Erasure Rows**: polynomial evaluations at `F257` points via Lagrange interpolation per stripe, lane positions resolved through a small calibration table | **Phase Mesh**: hundreds of directed modular phase-difference edges reconstructed into consistent node potentials by BFS + majority voting, with the faulty edges identified afterward |
| 11 | **Carry Cipher**: an affine stream cipher with a self-updating state (`S ← 3S+5x+y`), unknown `(a,b,S₀)`, brute-forced then run in reverse | **Field of Mirrors**: lost a prime modulus (search the stated interval against noisy register tests), recovered two degree-8 polynomials sharing only their pairwise sum+product via a **symmetric-functions + Berlekamp–Welch** approach |
| 12 | **Lost Codebook**: canonical Huffman with 4 missing code lengths (search all permutations of the surviving length multiset) + a 4-lane bit interleave + a repaired bit-flip burst window, validated by CRC32 | **Extension Field Bus**: an unknown affine map over `GF(2^8)` (AES's field, `x^8+x^4+x^3+x+1`), solved with Gaussian elimination over `GF(2^8)` tolerant of noisy probes |
| 13 | **Residue Chronicle**: a ~150-bit integer reconstructed via **CRT** across many prime "channels", each itself needing its own affine calibration recovered from damaged test vectors, plus outlier channel detection | **Circular Multiplication**: inverting an unknown circular-convolution kernel over `F257` via a per-shift linear system |
| 14 | **Weighted Syntax**: classic **CKY-style weighted parsing** — find the minimum-cost full binary parse tree under a weighted grammar | **Unwritten Parities**: reconstruct a 13×13 binary image from row-parity observations via linear algebra over `GF(2)` |
| 15 | **Triangular Function**: output bit `i` = input bit `i` XOR constant XOR a quadratic term of two *lower* bits — solved bit-by-bit via Gaussian elimination, guessing which lower-bit pair participates | **Scarred Inscription**: noisy copies of fixed-length strings, each one substitution + one insertion/deletion away from the truth — recovered by local-search edit-distance minimization constrained to match a known CRC32 |
| 16 | **Stripe Morgue**: Reed–Solomon-coded (`F257`, degree 7) shards grouped by tag, Lagrange-interpolated per group to recover framed chunks (index + length + CRC32), reassembled in logical order, flagging corrupt shards | **Sequence Alignment**: classic weighted edit-distance DP (distinct substitution/insertion/deletion costs) to recover the minimum-cost alignment operation string |
| 17 | **Twin Choirs**: two degree-7 polynomials sharing the same evaluation points but with pairwise-unordered, partly-erased, partly-corrupted outputs — recovered via the same **symmetric-functions + Berlekamp–Welch** trick as folio 11B | **Fractional Press**: a weighted **arithmetic-coding** compressor — decode its final tag (an exact fraction, kept as a `Fraction` to avoid precision loss) back into symbols |
| 18 | **Resonance Kernel**: a 9-tap FIR filter with unknown integer coefficients/bias recovered via exact linear solves over noisy calibration trials, applied in reverse to a circularly-rotated recording to recover an ASCII message (validated by CRC32) | **Frozen Recurrence**: an order-11 linear recurrence over `F65537` recovered from corrupted traces, then used to forecast 32 future terms for a new seed |
| 19 | **Numbered Shares**: Shamir-like shares tied to two auxiliary polynomial fields (`x²+17x+9`, `x³+3x`), recovering a degree-11 polynomial via Berlekamp–Welch | **Mixed Radix**: a mixed-radix integer with digits of each vector permuted by a fixed unknown export permutation, recovered by matching digit vectors against the known bases |
| 20 | — the decrypted payload is no longer JSON; it's the flag itself, in plaintext. | |

The two heaviest ideas reused across many folios:

* **Berlekamp–Welch** (recover a degree-`k` polynomial from `N` points with up to `e` errors, via a
  linear system for the error-locator polynomial) shows up directly or as a building block in folios
  1, 6 (CRC-chained variant), 11, 16, 17, 19.
* **"Recover symmetric functions, split via the discriminant"** — when two distinct polynomials are
  observed only as an *unordered pair* per point (`{P(x), Q(x)}` with no label), you can still recover
  `S = P+Q` and `Π = P·Q` with Berlekamp–Welch (since sum and product are each single-valued functions
  of `x`), then solve the quadratic `t² − S·t + Π = 0` coefficient-wise via `(P−Q)² = S² − 4Π` and a
  modular square root. Used in folios 11B and 17A.

---

## Running it

```
$ python3 s.py        # -> out.bin                 (defeats the 11-channel outer transmission)
$ python3 t.py        # -> r1.json                 (recovers the dispatch, opens folio 1)
$ python3 f1.py        # -> r2.json  (solves folio 1, opens folio 2)
$ python3 f2.py        # -> r3.json  (solves folio 2, opens folio 3)
$ python3 f3.py        # -> r4.json  (solves folio 3, opens folio 4)
   ...
$ python3 f16.py       # -> writes a16.txt, prints folio 16 puzzle B spec
$ python3 f16b.py      # -> r17.json (solves folio 16's second puzzle using a16.txt, opens folio 17)
$ python3 f17.py        # -> r18.json
$ python3 f18.py        # -> r19.json
$ python3 f19.py        # -> r20.json  ==  the flag
$ cat r20.json
BYPASS_CTF{4_wh15p3r_5urv1v3d_7h3_5p0r35}
```

(`lib.py` is imported by `f3.py` onward and provides `load()`/`ob()`/`nxt()` — the common
"load this folio's cryptograms, grab an observation, decrypt and open the next folio" plumbing that
got factored out once the pattern was clear.)

---

## Takeaways

- The challenge is really a **survey of classical coding/crypto/CS primitives** wrapped in a layered
  decrypt-to-unlock-next chain — the actual "exploit" is just reading each record's `specification`
  carefully and matching it to the textbook algorithm (Hamming/BCH-style codes, convolutional codes +
  Viterbi, Reed–Solomon + Berlekamp–Welch, Huffman, CRT, FIR filters, HMM/Viterbi, CKY parsing,
  arithmetic coding, MILP, edit distance, discrete log, GF(2^8) linear algebra, ...).
- Several "damaged" observations were actually **noisy-but-overdetermined linear systems**: sampling
  small random subsets and checking consistency against the rest (RANSAC-style) turned "N equations, a
  few wrong" into an exact solve almost every time, without needing to know in advance *which* rows
  were bad.
- The unordered-pair-of-polynomials trick (recover sum & product, split via a discriminant / modular
  square root) was the single most reused "aha" — it appears twice under different dressing (folio 11
  "Field of Mirrors", folio 17 "Twin Choirs").
- Treat every "answer" as **structured, not just a string** — several folios wanted the canonical
  answer formatted as `value|value|sorted,list,of,bad,ids`, and the keystream for the next folio is
  derived from the exact bytes of that string, so a formatting slip (ordering, separators, padding)
  silently breaks everything downstream with no useful error message beyond "decompression failed."
