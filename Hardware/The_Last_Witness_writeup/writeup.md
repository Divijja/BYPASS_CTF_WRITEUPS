# The Last Witness (250) - writeup

**Author:** jasuskixd

> Twenty years after the outbreak, a recorder recovered from a sealed FEDRA research station still holds its final testimony. Its battered 8051 controller has outlasted its creators. Recover the last surviving record.

**Flag:** `BYPASS_CTF{9a549df95f703b1ba88fcc1f1137edc48697ca629dc99dc12a2ce4c726b2729f}`

## What we get

| File | What it is |
|---|---|
| `board.net` | Netlist: 8051, 27C256 ROM, battery-backed SRAM, ADC, two PCF8574 expanders on an 8x8 diode matrix |
| `reader.bin` | 32 KB ROM dump, taken with scrambled wiring |
| `continuity.csv` | Which ROM pin went to which reader pin, partly missing |
| `code-probe.csv` | Ten known address/byte pairs |
| `scope-1.vcd`, `scope-2.vcd` | Three-channel logic captures |
| `submission.txt` | How to build the flag |

There is no SRAM image. Whatever the recorder stored has to come out of the captures.

## 1. Unscrambling the ROM

`continuity.csv` gives 9 of the 15 address lines and 2 of the 8 data lines. That leaves 6! x 6! = 518,400 wirings, small enough to brute-force against `code-probe.csv`.

The data lines come out unique. The address lines leave six candidates, because the probes say nothing about A12, A13 and A14. The reset vector already reads `LJMP 0100h`, so the code is fine. The problem is that there are three look-alike sets of tables above `0x1000`, and those three lines decide which set sits where. I came back to this after reading the firmware: the reader polls offset 6 of each SRAM slot for a commit marker, so the recorder's slot table at `0x16A0` has to start with `06`. One set starts with `09` and is a decoy.

## 2. Reading the firmware

I wrote a small 8051 disassembler for this. `P1.0` picks between two modes.

**Record mode** (timer 0 interrupt):

- Each record goes into slot `(29*seq + 19) mod 64`, 16 bytes per slot, starting at SRAM `0x3000`.
- It holds the sequence number, a one-hot mask from `seq & 7`, four ADC samples, the timer 1 count, a CRC-8 (poly `07`, init `A5`) and a generation byte.
- The bytes are written in the order given by the table at `0x16A0`. The commit marker `5C` goes in last.
- Samples are delta-coded in groups of 8, then pushed through an S-box:

```
lo = S[dlo + seq_lo + 0x11*ch]
hi = S[(dhi ^ lo ^ seq_hi) + 0x11*ch + carry]
```

One detail cost me some time: the CRC is computed **before** encryption, over the plain samples. That makes it useless as a constraint on SRAM bytes, but a very good check that decryption is right.

**Replay mode:**

- Reads the diode matrix over I2C. These 8 bytes act as a key.
- Sends serial frames: `B7` with the 9th bit set, then 13 bytes, then a CRC-16/CCITT.
- First a header with a bitmap of committed slots, then a second header with a 6-byte check value, then 128 data frames.

The important part is that the data frames are not a plain dump. Each of the 8 payload bytes is the XOR of three rotated SRAM bytes, with addresses chosen by a table, the frame number and the matrix key. `P1.1` selects one of two tables and the baud rate, so the two captures are two different views of the same memory.

## 3. Decoding the captures

The channel order differs between the files, and some lines are inverted:

| Capture | Serial TX | SCL | SDA | Baud |
|---|---|---|---|---|
| scope-1 | ch0 (inverted) | ch1 | ch2 (inverted) | 187500 |
| scope-2 | ch1 (inverted) | ch2 | ch0 | 375000 |

My first UART decoder used the nominal bit time and produced garbage. The clock drifts: in scope-1 a bit lasts anywhere from about 4.6 to 6.0 µs against a nominal 5.33. Re-estimating the bit period from every edge fixed it, with no framing errors left.

Each capture then gives 94 frames with a valid CRC-16: 2 headers and 92 data frames.

## 4. Solving for the SRAM

Rotation and XOR are both linear over GF(2). So every payload byte is 8 linear equations in the 8192 unknown SRAM bits, and Gaussian elimination does the rest. The reader also does two odd things that have to be modelled:

- three "dead" addresses per mode always read as 0;
- six pairs of addresses read as `x ^ rl(y)` instead of the real byte.

**The trap:** 7 frame numbers in each capture appear twice with different payloads, and both copies pass the CRC. I built the system from the unique frames first (no contradictions), then tested each copy against it. In all 14 cases exactly one copy fits.

Adding what the record format guarantees (commit marker, low 6 bits of the sequence number from the slot index, and the mask) brings the rank to 8144 of 8192. The missing 48 bits are the six paired cells, where only `x ^ rl(y)` is ever visible.

## 5. Picking the right records

The generation byte runs `FE`, `FF`, `00` as it wraps, so `00` is the latest. Within it the sequence number also wraps, from `FFFF` to `0000`. The complete groups of 8, in time order, are `FFF8`, `0000`, `0008` and `0010`. The group at `0018` has only three records, so it is left out.

29 of the 32 records decrypt straight away and all pass their CRC-8.

The other three (`FFFF`, `0007`, `000F`) are the last record of their group, and each contains two of the paired cells. That is 16 unknown bits per record:

1. Try all 65,536 values and keep those whose decrypted samples match the CRC-8. That leaves 249, 256 and 235 candidates.
2. The second header frame's check value is computed from exactly those 12 cells. Only one combination of candidates matches all 6 bytes.

## 6. The flag

For each of the 32 records, pack `serial, ADC0, ADC1, ADC2, ADC3, T1` as little-endian 16-bit words. That is 384 bytes, and the flag is their SHA-256. I used the T1 counter as stored, including where it wraps.

```
python solve.py The_Last_Witness.zip
```

[`solve.py`](solve.py) does everything from the original zip using only the Python standard library.

```
BYPASS_CTF{9a549df95f703b1ba88fcc1f1137edc48697ca629dc99dc12a2ce4c726b2729f}
```
