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
