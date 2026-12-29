#!/usr/bin/env python3
"""Half a key - RSA-1024 with the top bits of p leaked.
Stage 1: Coppersmith (Howgrave-Graham) small-root attack -> factor N.
Stage 2: derive AES key from the leaked high bits and decrypt the flag.
Deps: pip install fpylll sympy pycryptodome cysignals
"""
import json, sys
from fpylll import IntegerMatrix, LLL
from sympy import symbols, Poly, ZZ
from Crypto.Cipher import AES

path = sys.argv[1] if len(sys.argv) > 1 else "leak.json"
d = json.load(open(path))
N, a, B = d["N"], d["p_high_bits_known"], d["unknown_bits"]
X = 1 << B                      # bound on the unknown low part
x = symbols("x")

def coppersmith(m=4, t=4):
    """Find x0 < X with gcd(a + x0, N) = p, using f(x) = x + a (beta = 1/2)."""
    f = Poly(x + a, x, domain=ZZ)
    polys  = [Poly(N ** (m - i), x, domain=ZZ) * f ** i for i in range(m)]      # N^(m-i) f^i
    polys += [Poly(x ** i, x, domain=ZZ) * f ** m for i in range(t)]            # x^i f^m
    n = len(polys)
    M = IntegerMatrix(n, n)
    for r, p in enumerate(polys):
        for c, v in enumerate(p.all_coeffs()[::-1]):
            M[r, c] = int(v) * X ** c                                           # scale x -> X*x
    LLL.reduction(M)
    for r in range(n):
        g = Poly(sum((M[r, c] // X ** c) * x ** c for c in range(n)), x)
        try:
            for rt in g.real_roots():
                cand = a + int(round(rt))
                if 1 < cand < N and N % cand == 0:
                    return cand
        except Exception:
            pass
    return None

p = None
for m, t in [(4, 4), (6, 6), (8, 8)]:
    p = coppersmith(m, t)
    if p: break
assert p, "Coppersmith failed"
q = N // p
print(f"[+] p = {p}\n[+] q = {q}")
assert p * q == N

# --- Stage 2: decrypt -------------------------------------------------------
ct = bytes.fromhex(d["flag_ciphertext"])
hi = p >> B                                         # the 312 leaked high bits of p
raw = hi.to_bytes((hi.bit_length() + 7) // 8, "big")
key = raw[:16]                                       # AES-128 key = first 16 bytes, no hashing
pt = AES.new(key, AES.MODE_CTR, nonce=b"").decrypt(ct)
print("[+] flag:", pt.decode())
