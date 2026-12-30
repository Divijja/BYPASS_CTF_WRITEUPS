# Joel's Tuning Fork — writeup

**Flag:** `BYPASS_CTF{qu137_57r1n95_571ll_51n9}`

## Run

Needs Python 3 and NumPy.

```powershell
python -I solve.py path\to\Joels_Tuning_Fork.wav
```

## Path to the flag

1. **Hidden data.** The WAV's `data` chunk is short. Most of the file is an extra `qCFG` chunk: JSON with the signal format and an encrypted 19-page notebook.
2. **Undo the echo.** The calibration impulse reads `400, 0, -100, 0, 200`, so `x[t] = (y[t] + x[t-2] - 2*x[t-4]) / 4`.
3. **Demodulate.** Six bursts (two-tone, phase, chirp, position, amplitude, parallel) are matched against their 16 templates. Each uses `k = (a*x + b) mod 16`, solved from the known labels `1, 4, 10`. The result is a 48-byte token.
4. **Open the notebook.** For page `n`, `key = SHA256(previous_answer || salt)`; XOR the body with an `HMAC-SHA256(key, n || counter)` keystream, then zlib-inflate. The token opens page 1, and each answer opens the next page.
5. **Solve pages 1–18** (table below). Page 19 is the flag.

| Page | Puzzle | Method |
|---|---|---|
| 1 | Spread spectrum | Recover chip timing from the pilot, correlate codes, Hamming(7,4), CRC32 |
| 2 | Biased FIR filter | RANSAC for the taps, try rotations, invert |
| 3 | Dual-tone terminal | Learn tone pairs and clock factor, search timing |
| 4 | Faulty serializer | Majority vote for bit order and polarity |
| 5 | Affine model with interaction | RANSAC over 15 feature pairs |
| 6 | Convolutional code | Fit masks, Viterbi decode |
| 7 | Affine map over F257 | RANSAC on probes, invert |
| 8 | Circular convolution | Solve for the kernel, deconvolve |
| 9 | Substitution + permutation | Try all 7! orders |
| 10 | Bit permutation + XOR | Match each output bit to an input bit |
| 11 | Serial lanes | Recover lane order and masks |
| 12 | Custom base32 | Learn the alphabet, keep CRC-valid records |
| 13 | Phase increments | Differential demodulation using the pilot |
| 14 | Chirp slopes | Matched filter |
| 15 | Binary fragments | Parse both layouts, search the CRC chain |
| 16 | Huffman with burst errors | Brute force lengths and bursts |
| 17 | Polynomial shards | Interpolate, reject corrupt shards |
| 18 | PPM film | Undo row shifts, map colours to nibbles |
