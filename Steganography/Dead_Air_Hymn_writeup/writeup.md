# Dead Air Hymn (200 pts)

**Author:** jasuskixd
**Flag:** `BYPASS_CTF{dead_air_hymn_1d946854842a069aa56e4dec90da72fb}`

> A damaged radio in an abandoned safehouse plays a final transmission from the night the evacuation failed.

## Overview

The challenge is a single 6 MB WAV (8 kHz, 16-bit mono, about 105 s) with these layers:

1. A slowed-down DTMF packet radio signal, hidden under a decoy
2. A dispatch code carried in those packets
3. A chain of 55 encrypted records inside the file, where each record's answers unlock the next
4. The flag, as the last record

I used Python with numpy, matplotlib for looking at the signal, and a small C++ program for one puzzle.

---

## 1. Looking at the file

Walking the RIFF chunks showed three extra ones besides `fmt ` and `data`:

| Chunk | Size | Contents |
|---|---|---|
| `nrly` | 256 | JSON describing the radio protocol |
| `data` | 1,685,396 | the audio |
| `nIDX` | 497 | JSON describing the encryption |
| `nARC` | 4,704,852 | the encrypted archive |

`nrly` mentions DTMF, a pilot `0123456789ABCDEF`, a sync word `DABCA1`, Hamming(7,4) with column interleaving, CRC32 packets and a zlib stream. So the file documents itself, and the work is in following it.

## 2. The radio signal

The spectrogram shows tone pairs in two places: a loud set below 850 Hz and a quieter set between 3.2 and 3.7 kHz. The upper set is a mirror image around 4 kHz, so it is spectrally inverted.

### Wrong speed

The low tones sit at 340, 376, 416, 459, 592, 651, 722 and 798 Hz. That is the DTMF table divided by **2.048**. Treating the samples as 16,384 Hz audio gives standard DTMF. The nominal symbol length of 600 samples then becomes 1228.8 samples, and the first burst is exactly 16 symbols long: the pilot.

Silent gaps split the audio into nine bursts: the pilot and eight packets. Symbol length differs slightly between packets (about 540 original samples), so for each burst I tried every symbol count in range and kept the one with the clearest tone decisions.

### Which band is real

The loud band was my first choice, but its pilot reads `A7A5C8#C8D649334`. It repeats symbols, so it cannot be a key for 16 hex values. It is a decoy.

To read the quiet band I filtered 3100-3750 Hz and flipped the spectrum by multiplying every other sample by -1. Its pilot reads:

```
*02C67#341BA58D9
```

All 16 DTMF keys appear once, so position in the pilot gives the hex value of each key. With that mapping, all eight packets start with `DABCA1`.

## 3. Unpacking the packets

After the sync come three hex digits of length, then the Hamming-coded bytes. The interleaving is by column: all first bits of every codeword, then all second bits, and so on. Each codeword has parity at positions 1, 2 and 4 and data at 3, 5, 6 and 7.

```python
cw = [''.join(bits[c*N + r] for c in range(7)) for r in range(N)]
syn = 0
for p, bit in enumerate(word, 1):
    if bit: syn ^= p
if syn: word[syn-1] ^= 1
```

Each packet is `NR | idx | total | stream_crc | len | data | crc`. All eight passed their CRC32. There are only six indices, because 1 and 4 each appear twice with different data. Taking the later copy of each gives a stream that matches the stream CRC32. It inflates to:

```
DISPATCH-E02E116A84FBD5D1175F53FBC32DDDEB1A55AD55EF66B762
```

## 4. The record chain

`nARC` hides a byte stream in the low nibble of each 16-bit sample, high nibble first. That stream is 55 records, each stored as `u32 length | ciphertext`. `nIDX` gives the cipher:

```python
ks = hashlib.shake_256(b'DH' + struct.pack('>I', seq) + previous.encode()).digest(len(ct))
record = zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
```

`previous` is the dispatch code for record 1. For every later record it is the previous record's answers, joined by newlines. A wrong answer, even in formatting, means the next record will not decompress, which makes a good check.

Records 1 to 54 each hold two puzzles: **108 puzzles of 94 different types**. Record 55 is the flag.

I wrote a runner (`run.py`) that decrypts a record, passes each puzzle to the solver registered under its name, and moves on. When it met an unknown type it stopped, I wrote that solver, and ran it again. Some puzzles include an `answer_sha256`, which the runner checks.

### Techniques that covered most of them

| Technique | Examples |
|---|---|
| Random sampling to fit a model through bad data | Interaction Ghost, Frozen Recurrence, Relative Datum, Ghost Instrument |
| Berlekamp-Welch over a prime field | Numbered Shares, Rational Refraction, Field of Mirrors, Parity Cathedral |
| Linear algebra mod p or over GF(2) | Unwritten Parities, Circular Multiplication, Composite Register, Binary Lattice |
| Majority vote to recover a bit or lane permutation | Lane Permutation, Rotated Bit Bus, Packed Oracle, Sheared Codebook |
| Exact cover, constraint search and branch and bound | Polyform Foundry, Mosaic of Salt, Ivory Mosaic (nonogram), Coupled Placement |
| Dynamic programming | Weighted Syntax, Latent Channel, Threefold Budget, Trellis Echo (Viterbi) |
| Signal processing | Phantom Choir, Spectrum Card, Chirp Alphabet, Differential Phase |
| Brute force over a small key or operator space | Reversible Loom, Carry Cipher, Postfix Scriptorium, Projection-bus VMs |
| Language inference | Sable Grammar, Unglossed Register |
| Graph and sequence assembly | Circular Bloom (Eulerian cycle with paired reads), Hidden Dendrite |

### Where I got stuck

- **Fragmented Seating:** the `before` constraints carry `value: 0`. I read that as "not before". The puzzle still had a unique solution, but record 27 would not decrypt. `before` always means `a` comes first.
- **Chirp Alphabet:** matching each symbol against the pilot waveform failed because the starting phase is random. Fitting the chirp slope with a free phase fixed it.
- **Projection Calc:** the only puzzle I moved to C++. It uses simulated annealing over swaps that keep row and column totals fixed. My first starting grid did not meet the totals, so I switched to a randomised fill.
- **Interaction Ghost:** the intercept and coefficients go in one comma-separated list. Putting a `|` after the intercept broke the chain at record 2.

## 5. The flag

Record 55 is not a puzzle. It decrypts straight to text:

```
BYPASS_CTF{dead_air_hymn_1d946854842a069aa56e4dec90da72fb}
```

## Reproducing it

Put `Dead_Air_Hymn.wav` in the `solve` folder. You need Python with numpy, and g++.

```bash
cd solve
g++ -O3 -march=native -static -o proj.exe proj.cpp
python hi.py      # demodulate, writes sym.json
python pk.py      # packets, writes stage1.txt (the dispatch code)
python run.py     # solve the chain and print the flag
```

The chain itself takes about a minute. `run.py` saves progress in `answers.json`. On Windows, set `PYTHONIOENCODING=utf-8` first.

## Takeaways

- Check the absolute tone frequencies early. A constant ratio to a known table means the playback rate is wrong.
- A pilot with repeated symbols cannot define a 16-symbol alphabet, which exposes the decoy band.
- In a chained challenge, the next decryption is the real test of an answer. A unique solution under the wrong reading of a rule is still wrong.
