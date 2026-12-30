# Nocturne Relay (250)

**Challenge author:** `jasuskixd`
**File:** `Nocturne_Relay.wav`
**Flag:** `BYPASS_CTF{nocturne_relay_155faf4e66694bf62f8d6094d2c275e6}`

> An abandoned radio station breaks years of silence. Its final transmission carries a message from someone long presumed dead.

## Summary

The audio plays a DTMF decoy in both channels. Subtracting the channels reveals a second DTMF signal, which decodes to a key. That key opens the first of 61 encrypted records stored in a custom RIFF chunk. Each of the first 60 records holds two puzzles, and their answers are the key to the next record. Record 61 is the flag.

```
WAV -> L-R -> DTMF -> Hamming(7,4) -> packets -> zlib -> dispatch key
    -> record 1 -> answers -> record 2 -> ... -> record 61 = flag
```

## 1. The file

The WAV is 8.5 MB, but only 1.7 MB of that is audio: 16-bit stereo at 8 kHz. Walking the RIFF chunks shows where the rest is:

| Chunk | Size (bytes) | Contents |
|---|---|---|
| `fmt` | 16 | normal header |
| `nrly` | 256 | JSON spec for the radio link |
| `data` | 1,686,780 | audio |
| `nIDX` | 497 | JSON spec for the archive |
| `nARC` | 6,861,744 | encrypted archive |

`nrly` describes the transmission:

```json
{"model":"NR2","pilot":"0123456789ABCDEF","nominal_samples":600,
 "packet_samples":[480,600],"sync":"DABCA1","length_digits":3,"line":"DTMF",
 "fec":"Hamming(7,4)/column/MSB",
 "packet":"NR|idx:u8|total:u8|stream_crc:u32be|len:u8|data|crc:u32be",
 "stream":"zlib"}
```

`nIDX` describes the archive cipher, and says the initial key is the "recovered dispatch". So the audio had to come first.

## 2. Finding the hidden signal

Decoding either channel directly gives clean DTMF, but it never produces the pilot or the sync word. The two channels are almost identical, so I looked at the difference. L−R removes everything they share and leaves a second DTMF signal.

![L+R and L-R spectrograms](nocturne_spectrogram.png)

The hidden signal starts with 16 tones, all different:

```
1A57BC032*4#8D96
```

That matches the 16-symbol pilot in the spec, so it is a substitution table: `1` is hex 0, `A` is 1, `5` is 2, and so on up to `6` for F.

**The detuning.** My first pass at the packets gave almost-correct sync words and weak tone margins. Measuring the pilot explained it: each symbol lasts 615 samples instead of 600, and every tone sits at 600/615 of its standard frequency, like a tape running 2.5% slow. After scaling the DTMF table by that factor, every sync word decoded as `DABCA1`.

## 3. Packets to key

Silent gaps in L−R separate eight packets. Each has its own symbol rate, so for each one I tried every plausible symbol count and kept the one with the best sync match and tone margin.

To decode a packet:

1. Map the keys to hex using the pilot.
2. Skip the sync word and read the 3-digit length.
3. Undo the column interleaving. With `r` codewords, bit `c` of codeword `i` is at position `c*r + i`.
4. Correct each codeword with Hamming(7,4), then check the packet CRC32.

All eight packets pass their CRC, but there are only six indices (0 to 5). Packets 1 and 4 were each sent twice with **different** contents. The `stream_crc` field settles it: only one of the four combinations matches. Inflating that stream gives the key:

```
DISPATCH-8BCA4C20891185CEC89E713653528083E810976A49B54148
```

## 4. Opening the archive

From `nIDX`:

- `nARC` is a list of little-endian u16 samples. Only the low nibble of each one matters, with the high nibble of each byte first.
- The rebuilt stream is a series of `u32le length | ciphertext` records, 61 in total.
- Each record is XORed with a SHAKE256 keystream and then inflated:

```python
ks = shake_256(b"NR" + struct.pack(">I", n) + previous).digest(len(blob))
plaintext = zlib.decompress(xor(blob, ks))
```

For record 1, `previous` is the dispatch key. After that it is the previous record's answers, joined with a newline.

This makes the chain self-checking. One wrong character gives a wrong keystream and zlib fails, so there is no way to skip ahead, but there is also never any doubt about whether an answer is right.

## 5. The 60 puzzle records

Each record contains two JSON puzzles with a specification, the data and a "canonical answer" format. There are 120 puzzles of 73 types. Everything new appears by record 37, and the rest reuse earlier types with fresh data, so I wrote one solver per type and let a driver run the chain.

Most of them fall into a few families:

| Family | Examples | Approach |
|---|---|---|
| Linear systems with false rows | Frozen Recurrence, Composite Register, Resonance Kernel, Prism Matrix | Solve from a random minimal subset, then keep the model that disagrees with no more rows than the stated fault count |
| GF(2) and boolean functions | Unwritten Parities, Nonlinear Parity, Binary Lattice, Triangular Function | Gaussian elimination, with quadratic terms as extra columns |
| Polynomials and residues | Residue Chronicle, Stripe Morgue, Twin Choirs, Rational Refraction | CRT, interpolation and consistency voting |
| Codes and archives | Trellis Echo, Textile Codec, Sheared Codebook, Broken Directory | Viterbi, inverse BWT/MTF/RLE, Hamming, CRC-linked path search |
| Constraint puzzles | Ivory Mosaic (nonogram), Cipher Cages, Projection Calc, Polyform Foundry | OR-Tools CP-SAT or exact cover |
| Signals and geometry | Phantom Choir, Quiet Carrier, Spectrum Card, Relative Datum | Tone correlation, despreading, signed-permutation voting |
| Dynamic programming | Sequence Alignment, Latent Channel, Weighted Syntax | Suffix DP or CKY, with lexicographic tie-breaking |

Four worth describing:

**Parity Cathedral: Twin Choirs.** Two degree-7 polynomials P and Q are sampled at the same points, but each pair of values is unordered and some pairs are corrupted. The sum and product do not depend on order. I recovered S = P+Q by sampling subsets, which also exposed the corrupted points, then fitted R = PQ on the clean ones. Since S² − 4R = (P − Q)², taking a polynomial square root over the field gives P − Q, and from there both polynomials.

**Black Pendulum: Phantom Clock.** The initial state, divisor, clock shift, gain and bias are all unknown. The final position is trusted and the update rule is reversible, so I ran every possible final velocity and divisor *backwards*, kept those landing inside the initial bounds, and scored the rest against the sensor readings.

**Quiet Carrier: Overlapping Frames.** Two spread-spectrum frames overlap, and the sample clock inserts an extra sample at regular intervals. The pilot gives that interval. I then despread with every candidate code at every start offset and ranked them by correlation with the sync word. The CRC confirms the real frame.

**Relative Datum.** The ranges contain a second, coherent false beacon. Solving every set of four stations and counting exact matches gives 17 stations for one point and 15 for the other. The specification says 17 are genuine, which identifies the real one.

Two specifications were ambiguous. *Reversible Loom* does not say which direction counts as "rotated left", and *Weighted Syntax* does not say whether a leaf prints the terminal or its index. For cases like these the solver returns every reading, and the driver keeps whichever one makes the next record inflate.

## 6. Flag

Record 60's answers open record 61, which is plain text:

```
BYPASS_CTF{nocturne_relay_155faf4e66694bf62f8d6094d2c275e6}
```

## Running the solver

```bash
pip install numpy ortools
python3 nocturne_solve.py Nocturne_Relay.wav
```

It starts from the original WAV, uses no saved answers, and takes about 12 seconds. Add `-v` to see each solver's intermediate output.

```
[+] pilot 1A57BC032*4#8D96 -> 0123456789ABCDEF
[+] dispatch: DISPATCH-8BCA4C20891185CEC89E713653528083E810976A49B54148
[+] archive: 61 records
[ 1/60]    0.0s  Unwritten Parities + Carry Cipher
...
[60/60]    0.1s  Parity Cathedral: Twin Choirs + Quiet Carrier: Overlapping Frames
[+] FLAG: BYPASS_CTF{nocturne_relay_155faf4e66694bf62f8d6094d2c275e6}
```

## Takeaways

- Compare stereo channels early. The decoy was loud and decoded cleanly, and that made it easy to trust.
- Use the pilot to measure the channel. It gave both the symbol mapping and the 2.5% detune.
- A valid CRC only proves a packet is intact, not that it belongs. The duplicates passed their own checks and failed only the stream-wide one.
