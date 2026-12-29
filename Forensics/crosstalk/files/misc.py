"""Hash keystreams, seeded PRNG keystreams, byte-wise ciphers and compressed payloads."""
import sys, hashlib, hmac, random, zlib
from Crypto.Cipher import AES

d = open(sys.argv[1], 'rb').read()
lo = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a'); hi = b'USE_THE_LOW_IDS!'
ids = bytes(v for p in zip(hi, lo) for v in p)
X = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
found = 0
def report(m):
    global found; found += 1; print('FOUND', m)
pre = b'BYPASS_'

def look(name, ks):
    i = d.find(X(ks[:7], pre))
    if i >= 0: report(f'{name} ct@{i}: ' + repr(X(d[i:i+80], ks)))

seeds = {'lo': lo, 'lohex': lo.hex().encode(), 'ids': ids, 'hi': hi}
for n, k in seeds.items():
    for h in ('md5', 'sha1', 'sha256', 'sha384', 'sha512', 'sha3_256', 'blake2b', 'blake2s'):
        f = lambda b: hashlib.new(h, b).digest()
        look(f'{n} {h}(k)', f(k))
        for c in (0, 1):
            for cn, cb in (('be4', c.to_bytes(4, 'big')), ('le4', c.to_bytes(4, 'little')), ('be8', c.to_bytes(8, 'big')),
                           ('le8', c.to_bytes(8, 'little')), ('asc', str(c).encode()), ('b1', bytes([c]))):
                look(f'{n} {h}(k+{cn}{c})', f(k + cb)); look(f'{n} {h}({cn}{c}+k)', f(cb + k))
                look(f'{n} hmac-{h}({cn}{c})', hmac.new(k, cb, h).digest())
    look(f'{n} shake128', hashlib.shake_128(k).digest(64)); look(f'{n} shake256', hashlib.shake_256(k).digest(64))
    for sn, s in (('bytes', k), ('int', int.from_bytes(k, 'big')), ('intLE', int.from_bytes(k, 'little'))):
        for meth in ('randbytes', 'randint', 'getrandbits'):
            r = random.Random(s)
            ks = r.randbytes(64) if meth == 'randbytes' else bytes((r.randint(0, 255) if meth == 'randint' else r.getrandbits(8)) for _ in range(64))
            look(f'{n} mt {sn} {meth}', ks)

# byte-wise transforms with repeating key
for n, k in seeds.items():
    for s in range(len(d) - 40):
        c = d[s:s+48]; prev = bytes([d[s-1] if s else 0]) + c[:-1]
        K = bytes(k[i % len(k)] for i in range(48))
        for tn, out in (('sub', bytes((a-b) & 255 for a, b in zip(c, K))), ('add', bytes((a+b) & 255 for a, b in zip(c, K))),
                        ('chain', X(X(c, K), prev)), ('idx', bytes(a ^ b ^ i for i, (a, b) in enumerate(zip(c, K))))):
            if pre in out: report(f'{n} {tn} @{s} {out}')

# compressed or archived plaintext under AES
e = AES.new(lo, AES.MODE_ECB)
for kn, k in (('lo', lo), ('sha256lo', hashlib.sha256(lo).digest())):
    for vn, iv in (('zero', bytes(16)), ('hi', hi), ('lo', lo), ('first', None)):
        body = d if iv is not None else d[16:]; iv = iv or d[:16]
        for mn, o in (('cbc', AES.new(k, AES.MODE_CBC, iv).decrypt(body)),
                      ('ctr', AES.new(k, AES.MODE_CTR, nonce=b'', initial_value=iv).decrypt(body)),
                      ('gcm12', AES.new(k, AES.MODE_GCM, nonce=d[:12]).decrypt(d[12:])),
                      ('ecb', AES.new(k, AES.MODE_ECB).decrypt(body))):
            for off in range(0, 40):
                for wbits in (-15, 15, 31):
                    try: u = zlib.decompressobj(wbits).decompress(o[off:])
                    except zlib.error: continue
                    if b'CTF{' in u: report(f'{kn} {vn} {mn} off{off} wbits{wbits} {u[:200]}')
# GCM tag check: confirms the right key even if the plaintext is unrecognisable
for kn, k in (('lo', lo), ('sha256lo', hashlib.sha256(lo).digest()), ('hi+lo', hi+lo), ('lo+hi', lo+hi)):
    for nl in (12, 16):
        for nn, nonce, body in (('first', d[:nl], d[nl:]), ('last', d[-nl:], d[:-nl]), ('hi', hi[:nl], d), ('zero', bytes(nl), d), ('lo', lo[:nl], d)):
            for tn, ct, tag in (('tail', body[:-16], body[-16:]), ('head', body[16:], body[:16])):
                try: report(f'gcm {kn} {nn}{nl} {tn} ' + repr(AES.new(k, AES.MODE_GCM, nonce=nonce).decrypt_and_verify(ct, tag)[:200]))
                except ValueError: pass
print('found', found)
