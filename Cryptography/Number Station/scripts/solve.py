#!/usr/bin/env python3
"""Number station - Diffie-Hellman over a prime p whose p-1 is smooth.
Pohlig-Hellman: solve the discrete log in each small prime-order subgroup,
then recombine with the CRT. Key = SHA256(a as raw big-endian)[:16], AES-CTR.
Deps: pip install sympy pycryptodome
"""
import json, sys, hashlib
from sympy import factorint, isprime
from sympy.ntheory import discrete_log
from sympy.ntheory.modular import crt
from Crypto.Cipher import AES

path = sys.argv[1] if len(sys.argv) > 1 else "beacon.json"
d = json.load(open(path))
p, g, A = d["p"], d["g"], d["A"]
assert isprime(p)

fs = factorint(p - 1, limit=10**7)          # p-1 = 2 * (sixteen ~34-bit primes)
print("[+] factors of p-1:", sorted(fs))
assert all(q < 10**11 for q in fs), "p-1 is not smooth enough"

residues, moduli = [], []
for q in fs:
    e = (p - 1) // q
    gi, Ai = pow(g, e, p), pow(A, e, p)     # project into the subgroup of order q
    x = discrete_log(p, Ai, gi, order=q) if q > 2 else (0 if Ai == 1 else 1)
    residues.append(x); moduli.append(q)

a = int(crt(moduli, residues)[0])            # private exponent, a mod (p-1)
assert pow(g, a, p) == A
print("[+] private value a =", a)

raw = a.to_bytes((a.bit_length() + 7) // 8, "big")
key = hashlib.sha256(raw).digest()[:16]
ct = bytes.fromhex(d["flag_ciphertext"])
print("[+] flag:", AES.new(key, AES.MODE_CTR, nonce=b"").decrypt(ct).decode())
