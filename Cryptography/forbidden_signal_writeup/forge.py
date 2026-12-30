"""
Forbidden Signal - AES-GCM nonce-reuse forgery.

Given two AES-GCM authenticated messages sent under the SAME nonce, recover
the GHASH subkey H (and the per-nonce keystream mask S) without ever
touching the AES key, then forge a valid authentication tag for an
arbitrary target (aad, ciphertext) pair.

Usage:
    py -3 forge.py transmissions.json
"""

import json
import sys

R = 0xE1 << 120            # GCM reduction constant (x^128 + x^7 + x^2 + x + 1)
MASK = (1 << 128) - 1
FIELD_ONE = 1 << 127        # multiplicative identity in GCM's bit-reflected GF(2^128)


def gf_mult(x, y):
    """Multiply two 128-bit field elements in GCM's bit-reflected GF(2^128)."""
    z, v = 0, y
    for i in range(128):
        if (x >> (127 - i)) & 1:
            z ^= v
        v = (v >> 1) ^ R if v & 1 else v >> 1
    return z


def gf_pow(x, e):
    result, base = FIELD_ONE, x
    while e > 0:
        if e & 1:
            result = gf_mult(result, base)
        base = gf_mult(base, base)
        e >>= 1
    return result


def gf_inv(x):
    # multiplicative group has order 2^128 - 1
    return gf_pow(x, (1 << 128) - 2)


def gf_sqrt(x):
    # Frobenius endomorphism (squaring) is linear + bijective in char 2,
    # so every element has a UNIQUE square root: sqrt(x) = x^(2^127)
    return gf_pow(x, 1 << 127)


def b2i(b):
    return int.from_bytes(b, "big")


def i2b(i):
    return (i & MASK).to_bytes(16, "big")


def pad16(b):
    if not b:
        return b""
    pad_len = (16 - len(b) % 16) % 16
    return b + b"\x00" * pad_len


def ghash(H, aad, ct):
    """Standard GCM GHASH over AAD || ciphertext || length-block."""
    blocks = []
    a_pad, c_pad = pad16(aad), pad16(ct)
    for i in range(0, len(a_pad), 16):
        blocks.append(a_pad[i:i + 16])
    for i in range(0, len(c_pad), 16):
        blocks.append(c_pad[i:i + 16])
    blocks.append((len(aad) * 8).to_bytes(8, "big") + (len(ct) * 8).to_bytes(8, "big"))

    Y = 0
    for blk in blocks:
        Y = gf_mult(Y ^ b2i(blk), H)
    return Y


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "transmissions.json"
    d = json.load(open(path))

    aad1, ct1, tag1 = bytes.fromhex(d["aad1"]), bytes.fromhex(d["ct1"]), b2i(bytes.fromhex(d["tag1"]))
    aad2, ct2, tag2 = bytes.fromhex(d["aad2"]), bytes.fromhex(d["ct2"]), b2i(bytes.fromhex(d["tag2"]))
    target_aad = bytes.fromhex(d["target_aad"])
    target_ct = bytes.fromhex(d["target_ct"])

    assert aad1 == b"" and aad2 == b"", "this derivation assumes empty AAD on both known logs"
    assert len(ct1) == 16 and len(ct2) == 16, "this derivation assumes single-block ciphertexts"

    c1, c2 = b2i(ct1), b2i(ct2)

    # Nonce reuse cancels the length-block terms and the keystream mask S:
    #   tag1 ^ tag2 = GHASH_H(aad1,ct1) ^ GHASH_H(aad2,ct2) = (C1 ^ C2) * H^2
    H2 = gf_mult(tag1 ^ tag2, gf_inv(c1 ^ c2))
    H = gf_sqrt(H2)
    assert gf_mult(H, H) == H2, "sqrt check failed"

    # Recover the per-nonce mask S from log 1, verify against log 2.
    S = tag1 ^ ghash(H, aad1, ct1)
    assert (ghash(H, aad2, ct2) ^ S) == tag2, "verification against log 2 failed"

    print("Recovered H =", hex(H))
    print("Recovered S =", hex(S))
    print("Cross-check against both known logs: OK")

    forged_tag = ghash(H, target_aad, target_ct) ^ S
    forged_hex = i2b(forged_tag).hex()

    print("\nForged tag :", forged_hex)
    print("FLAG: BYPASS_CTF{" + forged_hex + "}")


if __name__ == "__main__":
    main()
