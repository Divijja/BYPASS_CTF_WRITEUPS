# number station — crypto (200)

**Author:** Jack Sparrow
**Flag:** `BYPASS_CTF{sm00th_ord3rs_sp1ll_th3_wh0le_s3cr3t}`

> An old transmitter still broadcasts on a dead frequency. Every cycle it repeats the same three numbers and a burst of static: a modulus, a generator, and a public value from a Diffie-Hellman exchange nobody ever finished. Whoever set up that beacon never rotated the modulus. Whoever picked it never checked what it was made of.
>
> Find the private value behind the public one. The static decodes with it.

---

## TL;DR

The modulus `p` is a 525-bit prime, but **`p - 1` is smooth**: it is 2 times sixteen primes of about 34 bits each. That makes the discrete log easy with **Pohlig–Hellman**. Solve it in each tiny subgroup, recombine with the CRT, and you have the private value `a` with `g^a ≡ A (mod p)`. The key is `SHA-256(a)[:16]`, used with AES-CTR to decrypt the "static".

---

## Recon

```json
{
  "p": 6031804512161454...,      // 525 bits
  "g": 2,
  "A": 4978999069817504...,
  "flag_ciphertext": "277587599634f885...   // 96 hex chars = 48 bytes
}
```

The hint is "never checked what it was made of". The first thing to do with a DH modulus is to factor `p - 1`:

```python
from sympy import factorint, isprime
isprime(p)                       # True
factorint(p - 1, limit=10**7)
# {2:1, 904898101:1, 2455863073:1, 3786465197:1, 3914599631:1, 4609161301:1,
#  5689296659:1, 7174665863:1, 8354868023:1, 8579525827:1, 8712499427:1,
#  10288003463:1, 12819100267:1, 14484115433:1, 15109127641:1,
#  15815676271:1, 17070904247:1}
```

Seventeen prime factors, the biggest only about 2^34. The whole group order is a product of tiny pieces, which is exactly what the DH attack exploits. A safe prime (`p = 2q + 1` with `q` prime) would not have this weakness.

## Attack: Pohlig–Hellman

For each prime factor `q` of `p - 1`:

1. Raise `g` and `A` to `(p-1)/q`. This projects the problem into the subgroup of order `q`: `g_q = g^((p-1)/q)`, `A_q = A^((p-1)/q)`.
2. Solve `g_q^x ≡ A_q (mod p)` for `x mod q`. With `q ≈ 2^34` a baby-step giant-step search needs about `2^17` steps, which is instant. (For `q = 2`, just check whether `A_q == 1`.)

Then combine the seventeen congruences `a ≡ x_q (mod q)` with the CRT. All the `q` are distinct and multiply to `p - 1`, so this gives `a mod (p - 1)`, which is all that matters. Sanity check: `pow(g, a, p) == A`.

```
a = 21780433637965628836084848596627405323855816698082972782865722890555319278921
    894231822207972962053786162564535038237524613241337666954674896953392010511879556
```

## Decrypting the static

The ciphertext is 48 bytes, so it is a stream/CTR mode and not RSA-style. As with similar challenges, the key is derived from the recovered secret. Searching the usual derivations (raw/decimal/hex bytes, MD5/SHA-1/SHA-2 truncated to 16/24/32 bytes, XOR keystream, AES in several modes) gives one hit:

```
key = SHA256( a as raw big-endian bytes )[:16]
AES-128-CTR, nonce = b"" (counter starts at 0)
```

```
$ python3 solve.py beacon.json
[+] factors of p-1: [2, 904898101, 2455863073, ...]
[+] private value a = 217804336379656288...
[+] flag: BYPASS_CTF{sm00th_ord3rs_sp1ll_th3_wh0le_s3cr3t}
```

The flag text sums it up: smooth group orders leak the whole secret.

## Files

| File | Purpose |
|---|---|
| `beacon.json` | challenge data |
| `solve.py` | Pohlig–Hellman, CRT and decryption |
| `requirements.txt` | `sympy`, `pycryptodome` |

## Takeaways

- Always factor `p - 1` for a DH modulus you did not generate yourself. If every factor is small, the discrete log falls apart into many tiny ones.
- Use a safe prime or a standardised group (RFC 7919 / RFC 3526). Never an ad-hoc modulus.
- When the ciphertext length does not fit the obvious cipher (48 bytes here), try a hashed-and-truncated key with a stream mode before assuming the cipher is exotic.
