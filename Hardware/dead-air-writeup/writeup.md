# dead air (150 pts), author: Jack Sparrow

**Flag:** `BYPASS_CTF{B4UD_R4T3_1S_NOT_G1V3N}`

## Challenge

We get one file, `capture.vcd`, a logic capture with two channels. The description says one is "the wire that matters" and the other is noise, and that the speed, packet size and scrambling are all unknown.

## Step 1: Look at the capture

A VCD file is plain text. `#<number>` is a timestamp and the lines after it are signal changes. The header shows a 1 ps timescale and two signals:

```
$timescale 1ps $end
$var wire 1 d DATA $end
$var wire 1 n NOISE $end
```

`DATA` idles high and has 783 recorded values (including the initial one). `NOISE` has 3851.

## Step 2: Find the bit time

A real serial line only changes on bit boundaries, so every interval between edges should be a multiple of one bit time. I took the GCD of all the intervals on each channel:

| Channel | GCD of intervals |
|---|---|
| DATA | 42,633,015 ps |
| NOISE | 1 ps |

`DATA` has a clean clock and `NOISE` does not, so `DATA` is the wire. One bit is about 42.63 µs, which is **23,456 baud**. That is not a standard rate, so guessing the usual ones would not have worked.

## Step 3: Turn edges into bits and find the framing

I expanded each interval into `duration / bit_time` copies of the line level. The line idles high and each burst begins by going low, which looks like UART.

I tried several formats (7, 8 and 9 data bits, with and without a parity bit, 1 or 2 stop bits, normal and inverted), sending the least significant bit first.

**8N1, not inverted,** decoded 144 bytes with no framing errors. 7E1 also had no errors, since its frame is the same length, but the parity came out random (67 of 144 frames odd), so the eighth bit is data.

## Step 4: Find the packet structure

The extra idle time between bytes followed a repeating pattern: `0, 0, gap, 0, 0, gap, ...`. So bytes arrive in groups of three, giving 48 packets. The first few were:

```
20 b3 93
07 0a 0d
03 2e 2d
1d 47 5a
```

The first byte is always small and looks like a sequence number. The third byte is the XOR of the other two (`07 ^ 0a = 0d`, `03 ^ 2e = 2d`). The format is:

```
[ index ] [ data ] [ index XOR data ]
```

## Step 5: Throw out the decoys

Only **34 of the 48** packets pass the checksum. Their indices are exactly 0 to 33, with no gaps or repeats, sent out of order. The other 14 are decoys. Sorting the valid packets by index gives 34 data bytes:

```
13 ad 3c 2e 0e 09 c8 0a 7a 24 f6 66 00 11 01 b3 62
0b 0c 79 be 5f 78 bb ab a4 14 a7 27 47 30 65 b3 8f
```

## Step 6: Break the scrambling

The flag must start with `BYPASS_CTF{` and end with `}`, which gives 12 known bytes to test against.

Plain XOR with the known text gave a key with no visible pattern, and looking for an LFSR or a self-synchronizing scrambler led nowhere. I then tried simple byte transforms before the XOR. **Swapping the two nibbles** of each data byte made the key obvious:

```
swap(c) ^ plain = 73 83 93 a3 b3 c3 d3 e3 f3 04 14
```

Swapping the nibbles of that key gives:

```
37 38 39 3a 3b 3c 3d 3e 3f 40 41
```

It is just a counter starting at `0x37`. So each byte decodes as:

```
plain[i] = swap(cipher[i] ^ (0x37 + i))
```

## Step 7: Solve script

```bash
python solve.py capture.vcd
```

```python
import sys
from functools import reduce
from math import gcd

# Read the DATA edges from the VCD
d, t = [], 0
for line in open(sys.argv[1]):
    line = line.strip()
    if line.startswith('#'):
        t = int(line[1:])
    elif len(line) == 2 and line[1] == 'd' and line[0] in '01':
        d.append((t, line[0]))

# Recover the bit time and rebuild the bit stream
T = reduce(gcd, [b[0] - a[0] for a, b in zip(d, d[1:])])
bits = ''.join(v * ((n - t) // T) for (t, v), (n, _) in zip(d, d[1:])) + '1' * 20

# Decode UART 8N1
data, i = [], 0
while (i := bits.find('0', i)) >= 0 and i + 10 <= len(bits):
    assert bits[i + 9] == '1', 'framing error'
    data.append(int(bits[i + 1:i + 9][::-1], 2))
    i += 10

# Keep packets with a good checksum, keyed by index
packets = [data[k:k + 3] for k in range(0, len(data), 3)]
good = {idx: val for idx, val, chk in packets if idx ^ val == chk}

# Descramble: XOR with the counter, then swap nibbles
def swap(x):
    return ((x << 4) | (x >> 4)) & 0xFF

print(bytes(swap(good[i] ^ (0x37 + i)) for i in range(len(good))).decode())
```

Output:

```
BYPASS_CTF{B4UD_R4T3_1S_NOT_G1V3N}
```

## Takeaways

- The GCD of edge intervals recovers an unknown baud rate, and also separates a real serial line from noise.
- Regular idle gaps reveal packet boundaries.
- A known flag prefix is a strong crib for working out a simple scrambler.
