#!/usr/bin/env python3
"""Verify the recovered mechanism on all traffic, then decrypt the flag.

pip install cryptography
python3 scripts/solve.py
"""
import base64
import hashlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from machine import load, run

records = load("short_records.json")["records"]
for r in records:
    ct, trace, _ = run(r["start_windows"], r["plaintext"])
    assert ct == r["ciphertext"] and trace == r["windows_after_each_press"], r["id"]

messages = load("samples.json")["messages"]
for m in messages:
    ct, trace, _ = run(m["start_windows"], m["plaintext"])
    ends, t = [], 0
    for length in m["word_lengths"]:
        t += length
        ends.append(trace[t - 1])
    assert ct == m["ciphertext"] and ends == m["word_end_windows"], m["id"]
print(f"[+] {len(records)}/{len(records)} traces and {len(messages)}/{len(messages)} samples reproduced")

final, box = load("final.json"), load("flag.enc")
plain, trace, _ = run(final["start_windows"], final["ciphertext"], decrypt=True)
end = ",".join(map(str, trace[-1]))
key = hashlib.sha256(f"PALIMPSEST-v1|{plain}|{end}".encode()).digest()
b64 = base64.b64decode
flag = AESGCM(key).decrypt(b64(box["nonce_b64"]), b64(box["ciphertext_b64"]) + b64(box["tag_b64"]), None)
print("[+] plaintext  :", plain)
print("[+] end windows:", end)
print("[+] key        :", key.hex())
print("[+] flag       :", flag.decode())
