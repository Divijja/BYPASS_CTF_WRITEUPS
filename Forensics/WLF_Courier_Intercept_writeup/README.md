# WLF Courier Intercept (BYPASS CTF, 100 points)

**Author of the challenge:** jasuskixd
**Flag:** `BYPASS_CTF{7h3_3mp7y_ch4nn3l_r3m41n5}`

> A field unit near a Seattle roadblock recorded fragments of a WLF courier's last communication. Several copies of the transmissions survived, including messages from earlier sessions and material that arrived out of sequence. Follow the genuine exchange until the courier's concealed dispatch can be reconstructed.

## TL;DR

The capture describes its own format. After reassembling the IP fragments and throwing out bad and old frames, nine data streams give a token. That token decrypts the first page of a 17-page encrypted notebook. Each page is a puzzle whose answer is the key to the next one, and page 17 is the flag.

## 1. First look

I had no tshark or scapy on this machine, so I parsed the pcap with `struct`.

My first flow summary was full of nonsense port numbers like 8289 and 8759. Those were not real flows. They were non-first IP fragments, and I was reading payload bytes as UDP headers. After reassembling by (source, destination, IP ID, protocol) and byte offset, the picture was clean:

| Source | Datagrams | Content |
|---|---|---|
| 192.0.2.1 | 1 | `WLCCTRL`, a JSON description of the format |
| 192.0.2.2 to .10 | 162 | `WLC4` data frames, one source per stream |
| 192.0.2.100 | 58 | `NOTE` notebook fragments |

That is 712 packets and 221 UDP datagrams, all sent to 198.51.100.20.

## 2. The token

A `WLC4` frame is 14 bytes:

```
"WLC4" | stream u8 | sequence u16be | epoch u8 | 2 data bytes | CRC32be
```

The control record gives each stream a start sequence, an epoch, a length of 20 bytes, a few calibration pairs and a SHA-256.

- **Messages from earlier sessions** have the wrong epoch. I dropped 36 of these.
- **Damaged frames** fail the CRC. I dropped another 36.
- **Out-of-order delivery** is handled by the index, `(sequence - start) % 65536`. The modulo matters because the sequence numbers start just below 65535 and wrap.
- **Masking** is a repeating 4-byte XOR, used from offset `2 * index`. XORing any calibration pair gives the mask.

The remaining 90 frames are exactly 9 streams of 10 frames. All nine hashes matched, and joining the streams in ID order as lowercase hex gives the token.

## 3. The notebook

`NOTE` datagrams are `"NOTE" | index u32be | JSON piece | CRC32be`. Joining all 58 in index order gives JSON that matches the hash in the control record. It holds a salt, 17 encrypted pages and this rule:

```python
key       = sha256(previous_answer + salt)
keystream = HMAC-SHA256(key, u16be(page_no) || u32be(counter))   # counter = 0, 1, 2, ...
plaintext = zlib.decompress(body XOR keystream)
```

The first "previous answer" is the token. Every page also has a SHA-256 of its plaintext, so a wrong answer is caught immediately.

## 4. The puzzle chain

### Page 1: two polynomials, no labels
Two degree-7 polynomials over GF(65537), evaluated at 40 points. Each point gives an unordered pair, 4 points are erased and 9 are corrupted.

The trick is that the order of a pair does not matter if you only look at its sum and product. `S = P + Q` has degree 7 and `M = PQ` has degree 14, so both are ordinary Reed-Solomon codewords. I ran Berlekamp-Welch on each, took the polynomial square root of `S² - 4M` to get `P - Q`, and solved for `P` and `Q`.

### Page 2: broken Huffman telegraph
Canonical Huffman with four code lengths missing, the bits split into four lanes, and one burst of flipped bits in each of two windows. The search space is tiny (24 length permutations times every burst pair), so I brute forced it and kept what matched the length (86) and CRC32. Exactly one candidate survived. Bursts: `44:2,250:2`.

### Page 3: shard rack
Reed-Solomon over GF(257), degree 7. Shards group by their 10-byte tag into 8 groups of 12, each with one missing and two corrupt. Berlekamp-Welch per column rebuilds the frames and also names the 16 bad shards.

### Page 4: BWT and move-to-front
56 block replicas, some damaged. The initial MTF table comes from a majority vote over the witness observations. The BWT primary index was thrown away, so I tried every one against the block CRC. Each block stores the low CRC byte of its parent, which let me walk the 16 genuine blocks backwards from the terminal CRC.

### Page 5: drifting clocks
`raw = gain*t + bias + floor(t/period)`, with five bad readings per clock. For each gain and period I took the most common implied bias, and only one choice per device left exactly five mismatches. The function is monotonic, so a binary search turns each event's raw value back into `t`.

### Page 6: convolutional code
Rate 1/3, memory 4, unknown masks and polarities. Each output channel can be solved on its own: 31 masks times 2 polarities against the training data. The right choice had 43 to 64 errors and the runner-up about 800, so there was no doubt. Masks were `19,21,29` with polarity `111`. A 16-state Viterbi decoder then recovered the message, correcting 39 bit errors.

### Page 7: hidden states
Minimum-cost path over 8 states and 180 observations. I ran the DP backwards and then walked forwards picking the lowest state on ties, which gives the lexicographically smallest path. Cost: 963.

### Page 8: damaged inscriptions
Twelve 23-character strings, nine copies each, every copy with one substitution and one insertion or deletion. I hill-climbed to a consensus string, then checked it and its neighbours against the CRC32 and the "within edit distance 2" rule.

### Page 9: sequence alignment
Weighted edit distance with custom costs, ties broken as `D < I < M`. Cost: 120.

### Page 10: circular convolution
An unknown kernel over GF(257), size 17. Instead of finding the kernel and inverting it, I solved directly for the inverse `h` with `h * output = input`. It agreed with all 25 probes. Answer: `9YR3UVHNLSJHZQM22F36DCUT6H4S42EP`.

### Page 11: hidden x coordinates
Each share's x is disguised as `(x² + 17x + 9, x³ + 3x)` mod 65537. Since x is between 1 and 100, a lookup table undoes it. Then Berlekamp-Welch for degree 11 with 9 errors.

### Page 12: permutation
Each row `(a, p^k(a), p^(k+1)(a))` says that `p` sends the second value to the third. The 43 rows cover every label, so `p` is fully known without ever finding `k`.

### Page 13: custom base32
The examples give the character mapping. I kept the CRC-valid records, joined them, decoded and took 48 bytes at offset 256.

### Page 14: scrambled bit planes
Bit permutation and polarity recovered by consensus over the calibration pairs, then the eight run-length encoded planes were stacked back into bytes. Same slice: 48 bytes at offset 256.

### Page 15: the genuine chain
This is where "follow the genuine exchange" really applies. There are 16 records with a valid digest and CRC, but only 8 are on the chain from the zero parent to the trusted terminal digest. The other 8 are convincing decoys, so checksums alone are not enough. I walked backwards from the terminal digest.

### Page 16: fragmented frames
The same idea one layer down: CRC-check the pieces, reassemble by frame ID, verify BLAKE2s-96, then walk the parent chain.

### Page 17
```
BYPASS_CTF{7h3_3mp7y_ch4nn3l_r3m41n5}
```

## Running the solver

Python 3 standard library only (I used 3.13). It takes about 6 minutes.

```powershell
python solve\run_all.py WLF_Courier_Intercept.pcap
```

| File | Purpose |
|---|---|
| `solve/pcap.py` | pcap parsing and IP reassembly |
| `solve/chain.py` | page decryption |
| `solve/decode.py` | token and notebook |
| `solve/q1.py` to `solve/q16.py` | one solver per page |
| `solve/run_all.py` | runs everything in order |

Intermediate files, including every decrypted page, land in `solve/work/`.

## Takeaways

- If a flow table shows impossible ports, check for IP fragmentation first.
- A valid CRC does not make a message genuine. Epochs and hash chains decide that.
- Look for symmetric quantities (sum and product) when data loses its labels.
