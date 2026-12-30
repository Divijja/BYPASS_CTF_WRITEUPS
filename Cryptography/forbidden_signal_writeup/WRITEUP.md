# Forbidden Signal — Writeup

**Category:** Crypto (AES-GCM nonce reuse)
**Points:** 150
**Flag:** `BYPASS_CTF{053407e2800721e405e47803e978b8a6}`

## Challenge

> The checkpoint's radio authenticator signs every patrol log with AES-GCM so nobody can fake an "all clear". Whoever built it was in a hurry: every transmission from this post uses the exact same nonce.
>
> You intercepted two signed patrol logs sent under that nonce. You do not have the key, and you are not going to get it. You do not need it.
>
> Forge a valid authentication tag for the transmission in `target_aad` / `target_ct`.

Handout (`transmissions.json`):

```json
{
  "nonce": "9b923edfaf5abc4ebfcdbe5e",
  "aad1": "", "ct1": "627085b9e9348f46961cdae50e158384", "tag1": "1108326fbadd057297973b50563d8022",
  "aad2": "", "ct2": "627085b9e9348f46961cdae50e158084", "tag2": "9c5b20f3569e9896681a71f9685f8eb7",
  "target_aad": "636865636b706f696e742d636c6561722d7369676e616c",
  "target_ct": "a5a5f1c8f55daa17399f96b8f5e349e54afc20a0ec9090631b5c33da54660601e7ad60cf7a06b16e9dfe455c9a6629fb"
}
```

## The bug

Both patrol logs are authenticated under the **exact same nonce**. AES-GCM is catastrophically broken under nonce reuse — not just because the keystream repeats, but because it lets an attacker recover the **GHASH subkey `H`** outright, with no knowledge of the AES key at all. Once `H` is known, a valid tag can be forged for *any* message.

## The math

GCM's tag is:

```
tag = GHASH_H(AAD, C) XOR E(K, J0)
```

`E(K, J0)` depends only on the key and the nonce, so it is identical for both logs — call it `S`:

```
tag1 = GHASH_H(aad1, ct1) XOR S
tag2 = GHASH_H(aad2, ct2) XOR S
```

XOR-ing the two cancels `S`:

```
tag1 XOR tag2 = GHASH_H(aad1, ct1) XOR GHASH_H(aad2, ct2)
```

Both logs have empty AAD and a single 16-byte ciphertext block, so GHASH reduces to:

```
GHASH_H(ct) = C·H^2 XOR L·H
```

where `L` is the fixed length block (same for both, since both ciphertexts are the same length). The `L·H` terms cancel in the XOR:

```
(C1 XOR C2) * H^2 = tag1 XOR tag2
```

This is linear in `H^2`:

```
H^2 = (tag1 XOR tag2) * (C1 XOR C2)^-1
```

Squaring is the Frobenius endomorphism in `GF(2^128)` (characteristic 2) — linear and bijective — so **every element has a unique square root**:

```
H = (H^2)^(2^127)
```

No branching between candidate roots needed; `H` is recovered exactly.

With `H` known, recover the per-nonce mask from either log (and verify against the other):

```
S = tag1 XOR GHASH_H(aad1, ct1)
assert GHASH_H(aad2, ct2) XOR S == tag2   # confirms H and S are correct
```

## Forging the target tag

`target_aad` decodes to the ASCII string `checkpoint-clear-signal` (23 bytes → 2 padded blocks). `target_ct` is 48 bytes = exactly 3 blocks (no padding needed). Standard GHASH block chaining over `AAD || CT || length-block` gives:

```
Y = A1·H^6 + A2·H^5 + C1·H^4 + C2·H^3 + C3·H^2 + L'·H
forged_tag = Y XOR S
```

## Implementation notes

All arithmetic is in GCM's bit-reflected `GF(2^128)` (reduction polynomial `x^128 + x^7 + x^2 + x + 1`, reduction constant `R = 0xE1 << 120`). Two gotchas:

1. **The multiplicative identity is not integer `1`.** GCM maps the bit string `b0 b1 ... b127` to the polynomial `b0 + b1·x + ... + b127·x^127`, so the constant-term bit is the *first* (most-significant) bit of the block. The field's `1` element is therefore `1 << 127`, not `1`. Using plain `1` as the identity in square-and-multiply silently produces a wrong `H` that still "looks" like a valid field element — the self-consistency check against the second log (`assert ... == tag2`) is what caught it.
2. Inversion and square root are both exponentiation in the multiplicative group (order `2^128 - 1`): `x^-1 = x^(2^128-2)`, `sqrt(x) = x^(2^127)`.

## Running it

```bash
py -3 forge.py transmissions.json
```

Output:

```
Recovered H = 0xe2032769e3f7a4366054554d6d02e010
Recovered S = 0x16c50c5ddd77686e7710f2d7c3f07bf1
Cross-check against both known logs: OK

Forged tag : 053407e2800721e405e47803e978b8a6
FLAG: BYPASS_CTF{053407e2800721e405e47803e978b8a6}
```

## Flag

```
BYPASS_CTF{053407e2800721e405e47803e978b8a6}
```

## Takeaway

A GCM nonce is a one-time-pad index, not just "something unique-ish per message." Reuse it across even two authenticated messages and the GHASH key falls out algebraically via simple linear algebra over `GF(2^128)` — the AES key is irrelevant, and an attacker can forge a valid tag for a message that was never sent or signed.
