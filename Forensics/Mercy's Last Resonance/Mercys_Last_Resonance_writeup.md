# Mercy's Last Resonance (150 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_r3pl4y_4w4k35_wh47_7h3_w0rld_f0r907}`

> In the ruined corridors of Saint Mary's Hospital, a Firefly recorder preserves a sequence of damaged diagnostic sweeps. Its technicians recorded an experiment in the relationships between their original signals before sealing a final message. The surviving recording is all that remains. Recover what the waves remember.

The challenge is four layers deep: a custom modem, a blind-looking source separation that is really an exact inversion, a constraint puzzle, and a subset-sum. Every layer ends in a hash-checked envelope, so each step confirms itself.

## 1. First look

The file is a 24 kHz, 16-bit stereo WAV, about 21 MB and 220 s long. Listening and spectrograms show nothing readable. Between the `fmt ` and `data` chunks there is an unusual `MRCY` chunk holding JSON, which specifies the first stage completely.

The recording has two parts:

| Frames | Content |
|---|---|
| 0 to 3,292,799 | modem signal: 980 pages × 35 symbols × 96 frames |
| 3,292,800 to the end | 240 receiver passes × 8,369 frames |

## 2. Stage 1: the modem

Left and right are I and Q. Each 96-frame symbol is one of 257 chirps: `symbol = 17a + b`, start frequency `700 + 320a` Hz, sweep `250b` Hz. Matched filtering against all 257 templates reads them. A whole page may be conjugated, so both orientations are tried and the better one kept.

Each page is `pilot, index low, index high, 32 values`. The 32 values are a degree-23 polynomial over F257 evaluated at x = 1..32, with at most 4 altered, so **Berlekamp-Welch** repairs it. Joining the coefficients in page order, trimming to 23,514 bytes and inflating gives a JSON archive with the rules for everything else.

## 3. Stage 2a: separating the sources

There are 24 banks, each with 10 receivers hearing 8 sources. For every pass:

- **Wiring and lag:** try 8 wirings (axis swap and two signs) × 32 lags, and keep the best match of the 11-frame sync word.
- **Address:** the next two IQ frames give bank and receiver.
- **Calibration:** three replicas per source and receiver. At most one is damaged, so take two that agree. This gives the 3-tap mixing matrices `M0, M1, M2`.

The model is `Y[n] = M0 S[n] + M1 S[n-1] + M2 S[n-2]` with integer sources. So it can be solved forward one frame at a time: subtract the two known past terms, apply the pseudo-inverse of `M0` on the receivers that are not erased, and round. All 24 banks reproduce the observations exactly. No statistical method such as ICA is needed.

## 4. Stage 2b: the frequency laws

Each source is `A[n]·exp(i·phi[n])` with instantaneous frequency

```
f(u) = P(u) / (1 + rho*u/4),   u = x + clock*x(1-x)/16,   x = n/8192
```

Frequency comes from the phase step between neighbouring samples. For a fixed `clock` and `rho` the problem is linear least squares, so try all values per bank and keep the smallest residual. The coefficients then snap to the given lattice (multiples of 1, 16, 256, 4096).

**Intersections.** In each bank exactly four pairs of numerators differ by `±g·∏(16u − r)` with small integer roots. Each such pair is an edge of a graph: source, destination, tag, `g` and an area value.

**Route.** Pick one edge per bank so that consecutive edges connect (start 2, finish 1) and two checksums match. There are 4^24 choices, so meet in the middle. The route is unique, and the SHA-256 of its JSON is the key to the first envelope.

The envelopes all work the same way:

- `key = SHA256(compact JSON of the material)`
- keystream = `HMAC-SHA256(key, counter_be32)`, counter from 0
- XOR, then check the plaintext SHA-256

## 5. Stage 3: the phase audit

The first envelope holds 113 weighted observations. Each bank must choose one of its 8 numerators, and each row tests a modular combination of two banks' choices. The goal is to minimise the weight of rows that disagree; the stated minimum is 48.

Rows only link banks at most 2 apart, so a dynamic program over the last two choices solves it exactly. The chosen vectors and their partners open the second envelope.

## 6. Stage 4: the polarity ledger

This gives 56 edge records. Each has a 192-bit weight (from its hash), and each gets a bit `b`, with `sum(b_e·w_e)` equal to a given target. That is a low-density subset sum (56 weights of 192 bits), which **LLL** solves at once.

Swapping the two coefficient vectors wherever `b = 1` gives the material for the final envelope, which decrypts to the flag.

## Running the script

```
pip install -r requirements.txt
python3 solve.py Mercys_Last_Resonance.wav
```

It runs the whole chain from the WAV to the flag, in about 10 seconds on 2 cores.

```
[1] demodulating and repairing 980 pages
[2] separating sources and fitting frequency laws
  bank  0 separated exactly
  ...
[3] solving the cross-bank phase audit
[4] solving the 56-bit polarity ledger with LLL

FLAG: BYPASS_CTF{7h3_r3pl4y_4w4k35_wh47_7h3_w0rld_f0r907}
```

## Takeaways

- Check the WAV chunk list before doing any signal analysis. The whole specification was sitting in `MRCY`.
- Integer sources with known mixing matrices can be inverted exactly. Rounding at each step stops errors from building up.
- The puzzle sizes point to the tools: Berlekamp-Welch for bounded errors, meet in the middle for 4^24, DP for a banded constraint graph, LLL for a sparse subset sum.
