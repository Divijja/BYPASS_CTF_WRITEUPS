import sys, zlib, gzip, hashlib, re
from Crypto.Cipher import AES, ARC4
from Crypto.Util import Counter

d = open(sys.argv[1], 'rb').read()
k = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a')
keys = {'low': k, 'sha256(low)': hashlib.sha256(k).digest(), 'md5(low)': hashlib.md5(k).digest()}
Z = bytes(16)

def show(name, out):
    printable = sum(32 <= c < 127 or c in (9, 10, 13) for c in out) / len(out)
    hit = b'BYPASS' in out or printable > 0.85 or out[:2] in (b'PK', b'\x1f\x8b', b'x\x9c') or out[:4] in (b'\x89PNG', b'%PDF', b'\x7fELF', b'Sali')
    pad = out[-1]
    padded = 1 < pad <= 16 and out[-pad:] == bytes([pad]) * pad
    if hit or padded:
        print(name, 'pad=%s printable=%.2f' % (pad if padded else None, printable), out[:200])

for kn, key in keys.items():
    show(kn + ' ecb', AES.new(key, AES.MODE_ECB).decrypt(d))
    show(kn + ' cbc iv0', AES.new(key, AES.MODE_CBC, Z).decrypt(d))
    show(kn + ' cbc iv=first', AES.new(key, AES.MODE_CBC, d[:16]).decrypt(d[16:]))
    show(kn + ' cbc iv=key', AES.new(key, AES.MODE_CBC, k).decrypt(d))
    for iv_n, iv, body in (('zero', Z, d), ('first', d[:16], d[16:])):
        show(f'{kn} ctr {iv_n}', AES.new(key, AES.MODE_CTR, counter=Counter.new(128, initial_value=int.from_bytes(iv, 'big'))).decrypt(body))
        show(f'{kn} cfb128 {iv_n}', AES.new(key, AES.MODE_CFB, iv, segment_size=128).decrypt(body))
        show(f'{kn} cfb8 {iv_n}', AES.new(key, AES.MODE_CFB, iv).decrypt(body))
        show(f'{kn} ofb {iv_n}', AES.new(key, AES.MODE_OFB, iv).decrypt(body))
    show(kn + ' rc4', ARC4.new(key).decrypt(d))
    show(kn + ' xor', bytes(c ^ key[i % len(key)] for i, c in enumerate(d)))
    for n in (8, 12):
        show(f'{kn} ctr nonce{n}', AES.new(key, AES.MODE_CTR, nonce=d[:n]).decrypt(d[n:]))
    # GCM: decrypt without verification to look for plaintext
    for n in (12, 16):
        show(f'{kn} gcm n{n}', AES.new(key, AES.MODE_GCM, nonce=d[:n]).decrypt(d[n:-16]))
