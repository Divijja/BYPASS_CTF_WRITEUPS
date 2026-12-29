# Firefly Pager: Writeup

**Category:** Reverse engineering (ARM Cortex-M0 firmware), 150 points
**Flag:** `BYPASS_CTF{F0LLOW_THE_C4LL_GR4PH}`

## The challenge

I was given `handout/firefly_pager.bin`, a raw Thumb firmware image with no OS and no symbols, loaded at address `0x0`. The device "sends" data by writing bytes to `0x40000000`. The description warned that a second routine produces something that looks like the answer but is never sent, so my goal was to follow execution from reset and not trust any string just because it decrypted.

## Step 1: Look at the image

The file is only 417 bytes, small enough to read the whole hex dump and disassemble by hand.

A Cortex-M image starts with the vector table:

| Offset | Value | Meaning |
|---|---|---|
| `0x00` | `0x20004000` | Initial stack pointer |
| `0x04` | `0x00000009` | Reset handler (`0x08`, low bit set for Thumb) |

At `0x08` the reset handler is just `bl 0xF8` followed by an infinite loop. So `0xF8` is `main`.

## Step 2: Map the functions

| Address | What it does |
|---|---|
| `0x10` | Rotate left (implemented with `rors` by `32 - n`) |
| `0x18` | ChaCha-style quarter round (rotations 16, 12, 8, 7) |
| `0x6E` | Returns `x ^ 0x5A5A5A5A` |
| `0x78` | Single-byte XOR decryption of 28 bytes at `0x164` |
| `0x98` | Generates a 33-byte keystream from a seed |
| `0xF8` | `main` |

## Step 3: Recover the seed

`main` builds a 4-byte value on the stack, starting at `0xDE` and subtracting each time:

```
movs r3, #0xDE      ; byte 0 = DE
subs r3, #0x1E      ; byte 1 = C0
subs r3, #0x13      ; byte 2 = AD
subs r3, #0x6B      ; byte 3 = 42
```

It then reassembles those bytes big-endian, so the seed is `0xDEC0AD42`.

Be careful with the last instruction. The bytes are `6B 3B`, which is `subs r3, #0x6B`. The `0x6B` is the amount subtracted, not the last byte of the seed. I got this wrong at first and the output was garbage.

## Step 4: Follow what `main` calls

`main` makes two calls with the same seed:

1. `bl 0x78` writes its result to a buffer at `sp+4`.
2. `bl 0x98` writes a keystream to a buffer at `sp+0x20`.

It then XORs the keystream with 33 bytes of ciphertext at `0x180` into a third buffer at `sp+0x44`, and writes that buffer byte by byte to `0x40000000` (built as `0x80 << 23`). After that it sits in a `wfi` loop.

The buffer from `0x78` is **never read again**. It is called from reset, but its output goes nowhere. That is the decoy. "Is it called?" is not enough; the question is "does its output reach the output address?"

## Step 5: Understand the keystream generator

The state is four 32-bit words:

| Word | Value |
|---|---|
| a | seed |
| b | `0x6F707265` (from `0xEC`) |
| c | `0x9E3779B9 ^ seed` (constant from `0xF0`) |
| d | `0x61746F72` (from `0xF4`) |

It runs 4 quarter rounds to mix the state. Then, for each byte `i` from 0 to 32:

- take word `i & 3` of the state,
- extract byte `(i >> 2) & 3` of that word,
- after every fourth byte, run one more quarter round.

## Step 6: Solve

I reimplemented the logic in Python, so no emulator was needed.

```python
import sys, struct

fw = open(sys.argv[1], "rb").read()
M = 0xFFFFFFFF

def rol(x, n):
    return ((x << n) | (x >> (32 - n))) & M

def quarter_round(s):
    a, b, c, d = s
    a = (a + b) & M; d = rol(d ^ a, 16)
    c = (c + d) & M; b = rol(b ^ c, 12)
    a = (a + b) & M; d = rol(d ^ a, 8)
    c = (c + d) & M; b = rol(b ^ c, 7)
    s[:] = a, b, c, d

def word(off):
    return struct.unpack_from("<I", fw, off)[0]

seed = 0xDEC0AD42
state = [seed, word(0xEC), word(0xF0) ^ seed, word(0xF4)]

for _ in range(4):
    quarter_round(state)

keystream = []
for i in range(33):
    keystream.append((state[i & 3] >> (((i >> 2) & 3) * 8)) & 0xFF)
    if i & 3 == 3:
        quarter_round(state)

sent = bytes(c ^ k for c, k in zip(fw[0x180:0x1A1], keystream))
key = (seed ^ 0x5A5A5A5A) & 0xFF
decoy = bytes(c ^ key for c in fw[0x164:0x180])

print("sent :", sent.decode())
print("decoy:", decoy.decode())
```

Running it:

```
python solve.py handout/firefly_pager.bin
sent : BYPASS_CTF{F0LLOW_THE_C4LL_GR4PH}
decoy: BYPASS_CTF{WR0NG_D3C0Y_PATH}
```

## Flag

```
BYPASS_CTF{F0LLOW_THE_C4LL_GR4PH}
```

## Takeaways

- Start at the reset vector and follow the calls.
- A function being called does not mean its result matters. Trace the data to the output.
- A flag-shaped string is not proof. The decoy was made to be found first.
