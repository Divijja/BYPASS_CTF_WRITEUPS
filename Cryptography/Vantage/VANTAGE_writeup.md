# VANTAGE (200 pts): writeup

**Category:** Crypto
**Author:** devjr
**Flag:** `BYPASS_CTF{4ff1n3_c1ph3r_f4k3_sb0x_l1n34r_br34k_129_qu3r13s}`

## The challenge

We get `cipher.py`, the spec for a custom 128-bit block cipher, and a capture with a nonce and a ciphertext. The message starts with the 16-byte header `vantage-markets:`. The task is to recover the rest. The key was random and isn't given.

The cipher is an SPN with 10 rounds: S-box, MDS diffusion (the AES MixColumns matrix), then XOR with a round key. It is used in CTR mode, with `nonce || counter` as the block input.

## Finding the weakness

The structure looks reasonable, so I looked at the pieces one at a time. The S-box stood out:

```python
SBOX = [ _rotl8(gmul(x, 0x03), 1) for x in range(256) ]
```

It is a bijection, and the code asserts that. But a bijection isn't enough. Multiplying by a constant in GF(2^8) is linear over GF(2), and so is rotating bits, so:

```
S(a ^ b) = S(a) ^ S(b)
```

The S-box is the only part of an SPN that is supposed to be non-linear, and this one isn't. MixColumns is linear too, and the round keys are only XORed in. That makes the whole cipher affine:

```
E_k(P) = L(P) ^ c_k
```

`L` is a fixed linear map that anyone can compute from the spec. `c_k` is a 128-bit constant that depends only on the key. The number of rounds makes no difference.

I confirmed this on random keys and inputs: `E_k(a) ^ E_k(b)` always equals `E_0(a) ^ E_0(b)`, where `E_0` is the cipher with an all-zero key.

## Breaking it

I don't need the key. In CTR mode the keystream is `KS_i = E_k(nonce || i)`, so XORing two keystream blocks cancels `c_k`:

```
KS_i ^ KS_0 = E_0(nonce || i) ^ E_0(nonce || 0)
```

The known header gives the first keystream block:

```
KS_0 = C_0 ^ "vantage-markets:"
```

So every other keystream block follows, and XORing it with the ciphertext gives the plaintext.

## Solve script

Run it next to `cipher.py`.

```python
from cipher import encrypt_block

nonce = bytes.fromhex("7c7d270478f4b00bbab4afb4")
ct = bytes.fromhex(
    "f5c366776ce3985e0899f49503e30799c1fb58425ed7a23031befdca47a0635a"
    "b0fd6b327decce013a9eb295ea1543eab3da576f3ceace4717a7e48cad2f7d40"
    "b290315c7cf1ce0154cbf583"
)

xor = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
E0 = lambda i: encrypt_block(bytes(16), nonce + i.to_bytes(4, "big"))

base = xor(xor(ct[:16], b"vantage-markets:"), E0(0))   # equals c_k
pt = b"".join(xor(ct[i:i+16], xor(base, E0(i // 16))) for i in range(0, len(ct), 16))
print(pt.decode())
```

Output:

```
vantage-markets:BYPASS_CTF{4ff1n3_c1ph3r_f4k3_sb0x_l1n34r_br34k_129_qu3r13s}
```

## Takeaways

- A permutation is not automatically a good S-box. It has to be non-linear. AES gets this from inversion in GF(2^8), followed by an affine map.
- More rounds don't help, because composing affine functions gives another affine function.
- The "129 queries" in the flag refers to the black-box version of this attack: one query for the constant and 128 for the basis vectors give the whole affine map for a key. Here the spec already gives `L`, so one known block was enough.
