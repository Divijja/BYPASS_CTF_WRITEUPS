# WLF Midnight Dispatch — forensics (150)

> A WLF field recorder recovered from an abandoned Seattle outpost captured the final exchange between two isolated stations. The transmissions arrived in fragments, and the record contains traces of earlier exchanges mixed with the last conversation. Everything stopped shortly after midnight. The surviving capture may reveal what the stations were trying to communicate before contact was lost.
>
> Author: `jasuskixd` · File: `WLF_Midnight_Dispatch.pcap`

**Flag:** `BYPASS_CTF{4_fr3qu3ncy_c4rr13d_h0p3}`

---

## TL;DR

The capture is three layers deep. Fragmented UDP hides a **control manifest** that explains how to rebuild seven XOR-masked streams. Those streams interleave and inflate into a **second pcap**. That inner capture holds an initial "dispatch" key and **18 encrypted sections**. Each of the first 17 sections contains two puzzles, and their answers are the key to the next section. Section 18 is the flag.

---

## Recon

```
size      : 875,632 bytes
packets   : 4,066 (IPv4 / UDP)
datagrams : 1,011  (1,010 split into 4 fragments, 1 split into 26)
```

Parsing each packet on its own gives nonsense port numbers, because only the first IP fragment carries the UDP header. **Reassemble first**, keyed on source, destination, protocol and IP ID.

The odd one out, the 26-fragment datagram from `192.0.2.1`, reassembles to a payload that starts with `SRCTRL9\0` followed by JSON.

## Stage 1: the outer capture

### The manifest

It spells out the whole recipe:

- Application frame: `"SR9" | stream:u8 | seq:u16be | epoch:u8 | len:u16be | body | crc32be`
- Keep only frames with a valid CRC and the stream's accepted epoch.
- `logical_index = (seq - first_seq) mod 65536` (sequence numbers wrap).
- Each body is XORed with a repeating 8-byte mask, starting at `mask[logical_index % 8]`.
- Interleave streams 0..6 byte by byte, then zlib inflate.

### Recovering the masks

The manifest gives nine "calibration" pairs per stream but never the mask. XORing the two halves of any pair gives the same 8 bytes for the whole stream, so that is the mask.

All seven stream SHA-256 values match. The inflated output is a 536,835-byte pcap, and it matches the manifest's `archive_sha256`. (That hash is of the inflated data, not the compressed bytes.)

## Stage 2: the inner capture

The same fragmentation trick applies. After reassembly there are two useful packet types:

| Magic | Contents |
|---|---|
| `LDA3` | `section:u16, index:u16, total:u16, len:u16, data, crc32` |
| `LDP3` | `part:u32, u16, len:u16, data` (pieces of one zlib stream, with decoys) |

There is also an `LDC3` record describing the encryption, and some `FILL` noise.

- **LDA3:** 616 chunks pass CRC (43 are damaged), which exactly completes all 18 sections.
- **LDP3:** some part numbers appear twice. Only one combination inflates:

```
DISPATCH-E5B241C50A25B46745FF3982A11009449B701063650A22E0
```

### The section cipher

```
keystream = SHAKE256("SR" || section as u32be || previous)
plain     = zlib_inflate(ciphertext XOR keystream)
```

`previous` is the dispatch string for section 1. After that it is the previous section's two canonical answers joined by `\n`. The plaintext is `LNP3` followed by length-prefixed JSON records, each with its own specification and data.

One wrong character in any answer means the next section will not inflate, so every step checks itself.

## Stage 3: the puzzle chain

| # | Puzzle | How it was solved |
|---|---|---|
| 1 | Drift Register | Brute-force each clock's gain, bias and period, allowing 5 bad readings |
| 1 | Numbered Shares | Berlekamp–Welch over GF(p), degree 11 |
| 2 | Trellis Echo | Brute-force masks and polarities, then Viterbi decode |
| 2 | Differential Stream | Undo the XOR feedback, follow the CRC parent links |
| 3 | Latent Channel | Dynamic programming with lexicographic tie-break |
| 3 | Redundant Delta Log | Mix bytes from the replicas until the CRC32 matches |
| 4 | Circular Multiplication | Solve linearly for the kernel over F257, then invert |
| 4 | Phantom Choir | Take L−R, calibrate the clock from the pilot, correlate tones |
| 5 | Last Logbook | Correct clock offsets, match SHA-256 headers, walk the chain back |
| 5 | Anonymous Erasure Rows | Interpolate from the surviving lanes |
| 6 | Spectrum Card | Learn the tone codebook from training audio, search the timing |
| 6 | Lane Permutation | Majority vote for each column's source and XOR mask |
| 7 | Erased Stripes | XOR parity rebuild |
| 7 | Broken Directory | Try both header revisions, DFS over CRC-linked blocks |
| 8 | Eight-Lane Stegogram | Recover the bit permutation and mask, Hamming(7,4) correct |
| 8 | Sequence Alignment | Edit-distance DP, lexicographically smallest path |
| 9 | Textile Codec | Vote the MTF table, then undo RLE, MTF and BWT |
| 9 | Residue Chronicle | Recover each channel's affine map, CRT with 5 outliers |
| 10 | Resonance Kernel | RANSAC for the filter taps, find the rotation, invert |
| 10 | Broken Telegraph | Brute-force code lengths and both error bursts, check CRC32 |
| 11 | Postfix Scriptorium | Try all 720 operator assignments |
| 11 | Adjacent Powers | The probes reveal `p` directly, so invert it |
| 12 | Sheared Codebook | Learn the bit order and polarity, Hamming correct |
| 12 | Fragment Pool | Reassemble frames, follow the BLAKE2s chain |
| 13 | Transposed Bitplanes | Expand the RLE planes, recover permutation and mask |
| 13 | Twin Choirs | Decode `P+Q` and `PQ`, then take a polynomial square root |
| 14 | Carved Record Trail | Carve on marker `9d5352`, verify, walk the parents |
| 14 | Affine Transport | Brute-force multiplier and bias, undo the feedback |
| 15 | Binary Lattice | Walsh–Hadamard transform over all 2²⁰ masks |
| 15 | Stripe Morgue | Exclude the 2 bad shards per group, interpolate |
| 16 | Overlapping Export | Un-rotate the fragments and overlay them |
| 16 | Drifted Public Clocks | Fit integer quadratics, then solve for the tick |
| 17 | Causal Order | Backtracking over the position groups, check CRC32 |
| 17 | Feedback Alphabet | Brute-force period and `a`, vote for the key |

### A few worth explaining

**Twin Choirs (13).** Each record holds `{P(x), Q(x)}` in unknown order, so neither polynomial can be decoded alone. The sum and product don't care about order: `S = P+Q` has degree 7 and `R = PQ` has degree 14. Both can be error-corrected with Berlekamp–Welch. Then `S² − 4R = (P−Q)²`, and its square root gives `P` and `Q`.

**Binary Lattice (15).** Each output bit is `parity(x & mask) ^ c` with sparse errors. A Walsh–Hadamard transform scores all 1,048,576 masks at once, and the largest peak is the answer.

**Phantom Choir (4).** The strong tones are identical in both channels (decoys), while the message is in opposite phase. Subtracting right from left removes the decoys. The pilot bursts measure 656 and 820 samples against nominal 640 and 800, a clock stretch of 1.025.

## Running it

```
pip install numpy
python3 solve.py WLF_Midnight_Dispatch.pcap
...
FLAG: BYPASS_CTF{4_fr3qu3ncy_c4rr13d_h0p3}
```

A full run took about 11 seconds here. Intermediate files (including the inner pcap, `work/out.bin`) are written to `work/`.

| File | Purpose |
|---|---|
| `solve.py` | Runs everything in order |
| `scripts/stage1_outer.py` | Outer capture to inner pcap |
| `scripts/stage2_inner.py` | Sections and dispatch key |
| `scripts/common.py` | Section decryption and helpers |
| `scripts/set01.py` … `set17.py` | One script per section, each unlocking the next |

The scripts are CTF solve code, tuned to this capture, and are not a general-purpose tool.

## Takeaways

- Reassemble IP fragments before reading any ports or payloads.
- "Calibration" data usually leaks the key: here a single XOR gave each stream mask.
- Order-free data still has invariants (sum and product) that error correction can work on.
- Hash-chained stages verify themselves, so a wrong answer shows up immediately.
