# Seattle Subway Echo (150) — BYPASS CTF

**Category:** Forensics / Signal processing / Misc
**Flag:** `BYPASS_CTF{7h3_w4ll5_wh15p3r_84ck}`

## TL;DR
The WAV has two custom RIFF chunks: `bCFG` (JSON config) and `bDAT` (an encrypted archive). The stereo audio is two hidden source streams mixed through a 2×2 echo (FIR) channel. I deconvolved it to get a token, decrypted `bDAT`, and found a second WAV inside. That WAV carries an FSK "dispatch" string, which unlocks a chain of 19 encrypted records. Each record is a pair of puzzles, and record 19 is the flag.

## 1. Recon
Walking the RIFF chunks (`i.py`) showed `fmt `, `data`, plus `bCFG` and `bDAT`. `bCFG` is JSON:
- `capture.segments[]`: `start_frame` and `frames` for each recorded segment
- `archive`: `nonce` and the metadata for `bDAT`

## 2. Undoing the echo (`s.py`)
Each segment looks like this:
- **Frames 0–13 and 20–33**: the channel impulse response, 14 taps of a 2×2 matrix (mic × source), all multiples of 100. Frames 14–19 and 34–39 are silent separators, which I confirmed.
- **Frames 40+**: the mic signal `y[t] = Σ_k H[k] · x[t−k]`.

I built the block-Toeplitz convolution matrix (2N × 2N) and solved `M·x = y` with an SVD pseudo-inverse. The system was full rank with a residual of about 0. Every 4th recovered source sample divided by 70 is an integer in [−8, 7]. Adding 8 gives a nibble, and the two sources give the high and low nibble of each byte. Joining the segments gives the token (hex).

**Archive decryption:**
```
key = SHA256(token_hex)
keystream = HMAC-SHA256(key, nonce || u32be(i))
arc = zlib.decompress(bDAT XOR keystream)
```
`arc` is another RIFF file (split with `t.py`) holding `data` (PCM), `ecOR` (a JSON with `dispatch_crc`) and `ecAR` (19 length-prefixed encrypted records).

## 3. FSK dispatch (`dm.py`)
The inner PCM is framed in 384-sample symbols. Each symbol is two tones, one in FFT bins 12–19 and one in bins 32–39 (8×8 = 64 pairs). The first 32 symbols are a pilot that sends the base32 alphabet in order, which gives the tone-pair → letter map. I decoded the rest as base32 and checked it against the CRC:
```
DISPATCH-056C3A5BCCB80AF4F448202B60023B0B7C2BD61C4EA6D1E6
```

## 4. Record chain
```
key_n = SHAKE256(b"EC" || u32be(n) || answer_A + "\n" + answer_B of record n−1)   # record 1 uses the dispatch string
record_n = zlib.decompress(ecAR[n] XOR key_n)
```
Each record is an `LNP3` container with two JSON puzzles. Each has a specification, observations and a strict canonical answer, and many include an `answer_sha256` for self-checking.

| # | Puzzle A | Puzzle B | Technique |
|---|---|---|---|
| 1 | Rational Refraction | Rotated Bit Bus | Berlekamp–Welch-style rational interpolation mod p with error locator, then gcd reduction · per-bit majority vote for the permutation and XOR mask |
| 2 | Prism Matrix | Broken Telegraph: Lost Codebook | Voted the output permutation, RANSAC-solved the affine encoder over F_p, decoded with feedback · brute-forced erased Huffman lengths and burst positions with a CRC check |
| 3 | Resonance Kernel | Fractional Press | RANSAC integer fit of the 9 taps + bias (≤9 bad trials), then ran the filter backwards over every rotation of the samples until the CRC matched · exact arithmetic decoding with `Fraction` |
| 4 | Differential Phase | Unwritten Parities | Phase-increment demodulation, tried the 4! symbol permutations · GF(2) linear solve of missing cells |
| 5 | Numbered Shares | State Echo | Berlekamp–Welch decoding of the degree-11 polynomial with 9 errors · rebuilt the FSM table from examples |
| 6 | Chirp Alphabet | Reordered Alphabet | Matched-filter bank over chirp slopes and symbol lengths, pilot gives the order · learned the base32 permutation from the calibration examples |
| 7 | Lane Permutation | Black Pendulum: Phantom Clock | Voted lane position + XOR mask from the calibration, then re-interleaved and checked the SHA-256 · vectorised brute force over (x0, v0, divisor), filtered on final state and sensor readings |
| 8 | Binary Lattice | Textile Codec | Fault-tolerant GF(2) elimination per output bit (random restarts), then inverted the affine map · tried every BWT primary index and validated by checksum |
| 9 | Eight-Lane Stegogram | Circular Multiplication | Bit permutation and mask by vote, then Hamming(7,4) correction · recovered the circulant kernel over F257 by majority, then deconvolved |
| 10 | Residue Chronicle | Field of Mirrors | Voted (gain, bias) per prime channel, inverted the captures, then CRT over all choices of 5 faulty channels with the result < 2^150 · scanned primes in the stated interval for the one that satisfies the register tests |
| 11 | Differential Stream | Quadrature Watermark | Chained frames by previous-plaintext CRC · FFT bin pairs mapped to symbols |
| 12 | Frozen Recurrence | Phase Mesh | Solved the linear recurrence mod p from the seeds · least-violations potential fit on the mesh |
| 13 | Column Cipher | Quiet Carrier: Overlapping Frames | Backtracked the column permutation while keeping the substitution a consistent bijection over all probes · searched chip repetition and offset, then despread both overlapping frames |
| 14 | Unglossed Register | Trellis Echo | Least-squares solve of per-symbol code lengths from the examples, sliced out the codewords, prefix-decoded the target · fitted each output's parity tap mask from training (min errors), then decoded the capture |
| 15 | Carry Cipher | Sheared Codebook | Solved a, b, S over F257 from known plaintext, then decrypted · undid the bit shear, then Hamming(7,4) |
| 16 | Nonlinear Parity | Interaction Ghost | Fault-tolerant GF(2) solve over the 37 monomials of degree ≤ 2 per output bit, built the 256-entry permutation and inverted it · enumerated the interacting feature pair with an integer least-squares fit |
| 17 | Archive of Echoes: Broken Directory | Parity Cathedral: Twin Choirs | Parsed each fragment under both header layouts, XOR-unmasked and run-length decoded, kept CRC-valid blocks, then DP/backtracking over the CRC-linked chain to the archive SHA-256 · separated the two degree-7 polynomials by interpolation and consistency |
| 18 | Scarred Inscription | Spectrum Card | Intersected the edit-distance-2 neighbourhoods of copies and checked the CRC · dual-tone codebook from training, then timing search on the recording (CRC-verified) |

Record 19 decrypts to the flag.

## Flag
```
BYPASS_CTF{7h3_w4ll5_wh15p3r_84ck}
```

## Files
- `i.py` (RIFF parse + PCM dump), `s.py` (deconvolution, token, archive), `t.py` (chunk split), `dm.py` (FSK demod)
- `el.py` (record unlock/parse helpers), `la.py` (modular linear algebra and polynomial helpers)
- `1.py` unlocks record 1, and `Nb.py` solves record N (unlocking N+1)
- `run_all.sh` runs the whole chain (put the WAV next to it as `Seattle_Subway_Echo.wav`)
