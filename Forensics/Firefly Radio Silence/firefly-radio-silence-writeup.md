# Firefly Radio Silence (150 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_57471c_l34rn3d_70_51n9}`

A radio recovered from an abandoned Firefly shelter still repeats a series of unfamiliar bursts. At first, the recording sounds like nothing more than interference and static, but someone carefully arranged the transmissions before leaving.

## Overview

The challenge is a single 5 MB WAV with several layers inside it:

- 16 modulated bursts that produce a key for a hidden second WAV
- A DTMF packet radio signal in that WAV that produces a passphrase
- A chain of 17 encrypted records, where each record's answers unlock the next

I used Python with numpy, plus matplotlib for looking at signals.

## 1. The outer WAV

The header says the file holds about 2 seconds of 16 kHz stereo audio (127,360 bytes), but the file is 5 MB. Walking the RIFF chunks showed two extra ones:

| Chunk | Size | Contents |
|---|---|---|
| data | 127,360 | the audible bursts |
| bCFG | 3,911 | JSON describing the signal and the encryption |
| bDAT | 4,924,151 | ciphertext |

So the challenge ships its own specification. The work is in following it.

### Unmixing the channels

The two channels are an unknown integer 2x2 mix of the source and an interferer. bCFG gives the pre-mix sample pairs for the first 96 frames, so least squares recovers the matrix:

```python
M = np.round(np.linalg.lstsq(X, y[:96], rcond=None)[0].T)   # [[3, -2], [1, 4]]
src = (y @ np.linalg.inv(M).T)[:, 0]
```

The leftover error was at most 8, which is just the added noise.

### Demodulating the bursts

There are 16 bursts using 8 modulations (FSK, QAM, Walsh, PPM, multi-tone, PWM, PSK, chirp), each carrying 16 symbols. The JSON gives a formula for every template, so I generated all 16 templates per mode and picked the one with the smallest squared error.

Each burst also relabels its symbols with its own affine map `a*k + b mod 16`. The first four symbols are known training values (0, 3, 5, 10), so I brute-forced a (odd) and b. Every burst had exactly one solution.

The remaining 12 symbols give 6 bytes per burst. All 96 bytes, written as lowercase hex, form the token.

### Decrypting

```python
key = hashlib.sha256(token.encode()).digest()
ks  = b''.join(hmac.new(key, nonce + i.to_bytes(4,'big'), hashlib.sha256).digest()
               for i in range(len(ct)//32 + 1))
inner = zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
```

The result matched the SHA-256 in the JSON: a second WAV.

## 2. The inner WAV: a DTMF relay

This one is 8 kHz stereo, about 53 seconds, with chunks nrly (protocol description), data, nIDX and nARC. The protocol mentions DTMF, a pilot, a sync word DABCA1, Hamming(7,4) and CRC32 packets.

Three things stopped the obvious approach from working.

**The playback speed was off.** The peaks sat at 831 and 1593 Hz instead of 852 and 1633 Hz. Everything was about 0.976x of nominal, so I resampled by that factor.

**Symbol lengths are not constant.** Fixed-length slicing gave garbage with lots of repeated symbols. I used dynamic programming: each symbol is either 480 or 600 samples, and I chose the split that left the least energy unexplained by a pair of DTMF sinusoids. The residual dropped to about 3%, and the packet symbols turned out to alternate strictly between the two lengths.

**There are two signals.** Decoding (L+R)/2 gave a "pilot" with repeated symbols, so it could not be a key for 16 hex values, and no sync word showed up. The channels also differed far more than noise would explain. Decoding (L-R)/2 gave a second, independent DTMF stream. Its first 16 symbols were all different:

```
07A439C518#2BD6*   ->   0123456789ABCDEF     (* = E, # = F)
```

After applying that mapping, every packet started with DABCA1 and a 3-digit length. The sum signal was a decoy.

### Error correction and reassembly

The Hamming codewords are interleaved by column, with bit order p1 p2 d1 p3 d2 d3 d4:

```python
N = len(bits) // 7
codewords = [[bits[c*N + r] for c in range(7)] for r in range(N)]
```

Each packet is `NR | index | total | stream CRC32 | length | data | CRC32`. All eight packets passed their own CRC, but there were only six indices: 1 and 4 appeared twice with different data. I tried every combination against the whole-stream CRC32. Only one matched, and after zlib decompression it read:

```
DISPATCH-6BF8878E29E77858F898C3F0A5BF922B5544684FA871AB5C
```

## 3. The record chain

nIDX explains the last chunk. Take the low nibble of each 16-bit sample in nARC (high nibble first) to rebuild a byte stream of 17 length-prefixed records. Each one opens like this:

```python
def open_rec(i, prev):          # i starts at 1
    ct = records[i-1]
    ks = hashlib.shake_256(b'QB' + struct.pack('>I', i) + prev).digest(len(ct))
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
```

`prev` is the dispatch string for record 1. After that it is the previous record's answers joined with `\n`. A wrong answer anywhere means the next record will not decompress, which makes a handy check.

Each of records 1 to 16 holds two puzzles, 32 in total.

| # | Puzzle | How I solved it |
|---|---|---|
| 1 | Unglossed Register | Backtracking to infer a prefix-free codebook from unsegmented examples |
| 1 | Serpentine Film | Unreversed odd rows, removed the row masks, read the indexed characters |
| 2 | Binary Lattice | Walsh-Hadamard transform over 2^20 to find each output bit's affine mask despite faults |
| 2 | Reordered Alphabet | Rebuilt the permuted base32 alphabet from examples, kept CRC-valid records |
| 3 | Lane Permutation | Majority vote for each lane's source position and XOR mask |
| 3 | Latent Channel | Viterbi with lexicographic tie-break (cost 871) |
| 4 | Projection Calc | Simulated annealing on the 6x6 grid, allowing 7 broken equations |
| 4 | Broken Directory | Parsed both block formats, then depth-first search for the 29-block chain |
| 5 | Detuned Pilot | Measured the clock stretch (1.025) from the pilot, then demodulated L-R |
| 5 | Resonance Kernel | RANSAC for the 9-tap filter and bias, then tried every rotation against the CRC |
| 6 | Feedback Alphabet | Brute-forced period and multiplier (6 and 126), majority vote for the key |
| 6 | Broken Telegraph | Tried all missing Huffman lengths and both burst positions until the CRC matched |
| 7 | Quiet Carrier | Correlated against the sync word to find chip timing, code and offset, then Hamming |
| 7 | Sequence Alignment | Weighted edit distance with lexicographic traceback (cost 136) |
| 8 | Unwritten Parities | Gaussian elimination over GF(2), 63 unknowns at full rank |
| 8 | Fractional Press | Exact integer arithmetic decoding |
| 9 | Sheared Codebook | Recovered bit permutation and polarity from calibration, searched plane orders by CRC |
| 9 | Triangular Function | Solved the 24-bit T-function one bit at a time |
| 10 | Erased Stripes | XOR parity to rebuild the missing lane |
| 10 | Stripe Morgue | Reed-Solomon style interpolation over GF(257), excluding the 2 bad shards per group |
| 11 | Circular Multiplication | Linear solve for the convolution kernel over GF(257), then deconvolved |
| 11 | Spectrum Card | Built the tone codebook from training audio, searched the timing |
| 12 | Calibration Film | Mapped red values to nibbles and undid the row shifts |
| 12 | Numbered Shares | Berlekamp-Welch (degree 11, 9 errors, p = 65537) |
| 13 | Column Cipher | Backtracking over the 7-position permutation and the substitution |
| 13 | Scarred Inscription | Undid one indel and one substitution per copy, filtered by CRC |
| 14 | Transposed Bitplanes | Expanded the RLE planes, recovered permutation and polarity |
| 14 | False Plates | Tried every valid fiducial triad and offset, kept the CRC-valid frames |
| 15 | Rotated Bit Bus | Majority vote for each bit's source and mask |
| 15 | Chirp Alphabet | Fitted each symbol's chirp slope and matched it to the pilot's slopes |
| 16 | Twin Choirs | See below |
| 16 | Textile Codec | Inverted MTF, tried every BWT primary row against the CRC, chained 16 blocks |

Two of these tripped me up:

- **Serpentine Film:** I first base32-decoded the 32 selected characters and got binary junk. The characters themselves are the answer, which the puzzle's SHA-256 confirmed.
- **Chirp Alphabet:** correlating the recording directly against the pilot waveforms scored badly on many symbols. Estimating the slope of each symbol and comparing slopes worked.

### The nicest one: Twin Choirs

There are two degree-7 polynomials, each record holds both values in no particular order, and 9 records are corrupted. Guessing which value belongs to which polynomial is hopeless, but the sum S = f+g and product P = f*g do not care about order.

1. Run Berlekamp-Welch on the sums to get S (degree 7).
2. Run it again on the products to get P (degree 14).
3. S² − 4P = (f−g)², so take the polynomial square root D.
4. f = (S+D)/2 and g = (S−D)/2.

## Record 17

Decrypting it with record 16's answers gives the flag:

```
BYPASS_CTF{7h3_57471c_l34rn3d_70_51n9}
```

## Takeaways

- Compare the declared audio length with the file size, and walk every RIFF chunk.
- With stereo, look at L+R and L-R separately. The easy-looking signal may be the decoy.
- If tones are all off by the same ratio, fix the speed before decoding anything.
- Use the hashes and CRCs as you go. They catch a wrong assumption immediately.
