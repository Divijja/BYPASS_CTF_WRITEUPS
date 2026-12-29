# tweaked (200 pts): writeup

**Category:** Reverse engineering
**Author:** devjr
**Flag:** `BYPASS_CTF{tw34k3d_sb0x_n0t_4es_tr4c3_m3_1f_u_c4n}`

> A cracked licensing server left one binary behind. It validates keys with what the vendor swears is industry-standard crypto — symbols and all. One binary, one flag: recover the key it actually accepts. Don't trust everything you see.

## The challenge

We get a single 64-bit Linux ELF called `tweaked`. It reads a key from the command line or from a `flag:` prompt and says whether it is correct. I solved it statically, with `objdump` and a short Python script, without running the binary.

## First look

The binary isn't stripped, so the symbol table gives a map of it:

```
objdump -t tweaked
```

The interesting names are `main`, `boot` and `verify_license`, the read-only tables `DKEY`, `DCT`, `eSBOX`, `eK1`, `eK2`, `eR` and `eTGT`, and the writable buffers `SBOX`, `K1`, `K2`, `R` and `TGT`.

## The fake verifier

`verify_license` looks like the obvious target. It wants 44 bytes and checks `input[i] ^ DKEY[i] == DCT[i]`. XORing the two tables gives:

```
BYPASS_CTF{d3c0y_v3r1f13r_n0t_th3_r34l_fl4g}
```

The text says what it is, and `main` confirms it. The call to `verify_license` sits behind this test, where `x` is the input length plus `0x9e3779b9`:

```
imul  rdx, rcx        ; x * x
sub   rdx, rax        ; x * x - x
and   edx, 0x1
jne   <call verify_license>
```

`x * x - x` is `x * (x - 1)`, a product of two consecutive integers, so it is always even. The branch is never taken and `verify_license` is dead code.

## The hidden setup

`boot` is listed in `.init_array`, so it runs before `main`. It decrypts the five `e*` tables into the writable buffers by XORing every byte with one value, and that value depends on `ptrace`:

```
call  ptrace                    ; ptrace(PTRACE_TRACEME, ...)
mov   ecx, 0x3c
cmp   rax, 0xffffffffffffffff
mov   eax, 0xffffffc3
cmove ecx, eax                  ; traced: key byte becomes 0xC3
```

Run normally, the XOR byte is `0x3c`. Under a debugger, `ptrace` fails and the byte silently becomes `0xC3`. Nothing crashes, but every table is wrong. Dumping the buffers from GDB without patching this would give garbage.

## The real check

It is inline in `main`. The input must be 50 bytes, and each byte has to satisfy:

```
rol8((K1[i] + SBOX[input[i]]) & 0xFF, R[i]) ^ K2[i] == TGT[i]
```

Every byte is checked on its own, and `SBOX` is a permutation, so each step reverses:

```
input[i] = SBOX_inv[(ror8(TGT[i] ^ K2[i], R[i]) - K1[i]) & 0xFF]
```

`rol al, cl` on an 8-bit register effectively rotates by `R[i] % 8`.

## The "tweaked" S-box

The decrypted S-box starts like the AES one, but it isn't the same. I generated the real AES S-box and compared them: 10 entries differ, which is five swapped pairs.

| Swapped indices | AES values | Binary values |
|---|---|---|
| 16, 74 | `ca`, `d6` | `d6`, `ca` |
| 32, 140 | `b7`, `64` | `64`, `b7` |
| 51, 241 | `c3`, `a1` | `a1`, `c3` |
| 85, 102 | `fc`, `33` | `33`, `fc` |
| 126, 196 | `f3`, `1c` | `1c`, `f3` |

Using a textbook AES table would get any byte that lands on one of these wrong, so the S-box has to come from the binary.

## Solve script

It needs `pyelftools`. Run it as `python solve.py tweaked`.

```python
import sys
from elftools.elf.elffile import ELFFile

with open(sys.argv[1], "rb") as f:
    ro = ELFFile(f).get_section_by_name(".rodata")
    data, base = ro.data(), ro["sh_addr"]

def table(addr, n):
    # 0x3c is the XOR byte boot() uses when no debugger is attached
    return bytes(b ^ 0x3c for b in data[addr - base:addr - base + n])

SBOX = table(0x21e0, 256)
K1 = table(0x21a0, 50)
K2 = table(0x2160, 50)
R = table(0x2120, 50)
TGT = table(0x20e0, 50)

def rol(v, n):
    n %= 8
    return ((v << n) | (v >> (8 - n))) & 0xff

inverse = {v: i for i, v in enumerate(SBOX)}
assert len(inverse) == 256

flag = bytes(
    inverse[(rol(TGT[i] ^ K2[i], -R[i]) - K1[i]) & 0xff]
    for i in range(50)
)

# run the check forwards as well
assert all(rol((K1[i] + SBOX[flag[i]]) & 0xff, R[i]) ^ K2[i] == TGT[i] for i in range(50))

print(flag.decode())
```

Output:

```
BYPASS_CTF{tw34k3d_sb0x_n0t_4es_tr4c3_m3_1f_u_c4n}
```

## Takeaways

- A function with a promising name isn't necessarily called. Follow the control flow from `main`.
- Check `.init_array` for code that runs before `main`.
- An anti-debug check doesn't have to exit. It can quietly corrupt the data instead.
- Don't assume a familiar-looking constant table is the standard one. Compare it.
