# Half a key — crypto (150)

**Author:** Jack Sparrow
**Flag:** `BYPASS_CTF{c0ppersm1th_sees_th3_h4lf_y0u_h1d}`

> A courier's keybox uses RSA-1024 to wrap a radio key. During a supply raid you recovered the public modulus, the public exponent, the wrapped (encrypted) key material, and a damaged copy of the private prime `p` -- the top bits survived, the bottom bits did not.
>
> You do not have the whole prime. You do not need the whole prime.
> Factor the modulus, recover the key, and read what it protects.

---

## TL;DR

`leak.json` gives `N` (1023 bits), `e = 65537`, the **high 312 bits of `p`** and says 200 bits are unknown. That is a textbook **Coppersmith small-root** setup: `f(x) = p_high + x` has a root `x < 2^200` modulo a divisor of `N`. An LLL lattice finds `x`, which gives `p` and `q`. The flag ciphertext is *not* an RSA block, though. It is 45 bytes and is encrypted with **AES-128-CTR**, keyed with the first 16 bytes of the leaked high bits of `p`.

---

## Recon

```json
{
  "N": 6922224301617595...,          // 1023 bits
  "e": 65537,
  "p_high_bits_known": 7212671156148854...,   // 512-bit number, low 200 bits zeroed
  "unknown_bits": 200,
  "flag_ciphertext": "d43f54a229109eba...a"   // 90 hex chars = 45 bytes
}
```

- `p` is 512 bits and 312 of them are known, so the unknown part is `X = 2^200`.
- `p_high_bits_known % 2^200 == 0`, so the leak is `p` with the low 200 bits zeroed, and `p = leak + x`.
- One thing is worth noticing up front. The task says "wrapped key material", yet the ciphertext is only 45 bytes. A 1024-bit RSA ciphertext would be 128. So RSA only helps us get *something* we then use as a key.

## Stage 1: factoring N with Coppersmith

Let `f(x) = x + a` where `a` is the leaked value. We want `x0 < X` such that `f(x0) = p` divides `N`. Coppersmith's theorem (Howgrave-Graham's formulation) finds such roots whenever

```
X  <  N^(beta^2 / deg f)        with p >= N^beta
```

Here `beta = 1/2` and `deg f = 1`, so the bound is `N^(1/4) ≈ 2^256`. We only need `2^200`, so there is plenty of slack and a tiny lattice is enough.

Build the lattice from shifted copies of `f`:

```
g_i(x) = N^(m-i) * f(x)^i           i = 0 .. m-1
h_i(x) = x^i * f(x)^m               i = 0 .. t-1
```

Every polynomial in the span has the root `x0` modulo `p^m`. Write each polynomial's coefficients scaled by `X^k` as a row, LLL-reduce, and the shortest vectors correspond to polynomials small enough that the root also satisfies them **over the integers**. A real-root search on those polynomials then gives `x0`.

`m = t = 4` (an 8×8 lattice) works on the first try:

```
p = 7212671156148854390667666473692023028287141217499783485378228203843011996401424340187910658974795104993055376879863324909536799760528032372841936910161523
q = N // p
```

and `p * q == N` checks out.

## Stage 2: what the "wrapped key" really is

I first tried the obvious thing, plain RSA decryption with `d = e^-1 mod phi(N)`. The output was random bytes, as expected for a 45-byte value.

So the ciphertext is symmetric. I searched for the key derivation over the values we now know (`p`, `q`, `d`, `phi`, `p >> 200`, ...), each encoded as raw bytes, decimal and hex, with and without hashes (MD5/SHA-1/SHA-2), and tried AES and a few stream constructions. The hit:

```
hi  = p >> 200                       # the 312 leaked high bits (39 bytes)
key = hi.to_bytes(39, "big")[:16]    # first 16 bytes, no hashing
AES-128-CTR, nonce = b"" (counter starts at 0)
```

The key length matters. The first 16 bytes give the flag, while the first 24 or 32 bytes decrypt to garbage. That is why the challenge says you do not need the whole prime: the *surviving half* is the key material.

```
$ python3 solve.py leak.json
[+] p = 7212671156148854...
[+] q = 9597310277644294...
[+] flag: BYPASS_CTF{c0ppersm1th_sees_th3_h4lf_y0u_h1d}
```

## Files

| File | Purpose |
|---|---|
| `leak.json` | challenge data |
| `solve.py` | full solve: Coppersmith, factor, decrypt |
| `requirements.txt` | `fpylll`, `cysignals`, `sympy`, `pycryptodome` |

## Takeaways

- Knowing more than about half of a prime's high bits (here 312 of 512) breaks RSA. The bound is roughly `N^(1/4)` unknown bits, and the lattice involved is tiny.
- Check the sizes. A 45-byte "RSA ciphertext" cannot be a raw RSA block, so the real cipher is something symmetric keyed from the leak.
- When a key is a *slice* of a larger value, try several slice lengths. Only one of 16, 24 or 32 bytes was right here.
