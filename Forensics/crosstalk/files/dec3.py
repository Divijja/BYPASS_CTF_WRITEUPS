import sys, struct, hashlib, hmac, zlib
from Crypto.Cipher import AES, ARC4, ChaCha20, Blowfish, DES3, ChaCha20_Poly1305

d = open(sys.argv[1], 'rb').read()
lo = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a'); hi = b'USE_THE_LOW_IDS!'
ch = b'not_the_real_channel'
X = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
H = lambda n, x: hashlib.new(n, x).digest()
base = {'lo': lo, 'hi': hi, 'lo^hi': X(lo, hi), 'lo^ch': X(lo, ch), 'lo^sha_ch': X(lo, H('sha256', ch)),
        'lo+hi': lo+hi, 'hi+lo': hi+lo, 'lo+lo': lo+lo, 'lohex': lo.hex().encode(), 'loHEX': lo.hex().upper().encode(),
        'interleave': bytes(v for p in zip(hi, lo) for v in p)}
keys = {}
for n, v in base.items():
    keys[n] = v
    keys[f'md5({n})'] = H('md5', v); keys[f'sha256({n})'] = H('sha256', v); keys[f'sha1({n})16'] = H('sha1', v)[:16]
    for salt in (b'', ch, hi):
        for it in (1000, 10000, 100000):
            if n in ('lo', 'hi'):
                keys[f'pbkdf2({n},{salt},{it})'] = hashlib.pbkdf2_hmac('sha256', v, salt, it, 32)

hits = []
def check(name, out):
    i = out.find(b'CTF{')
    head = out[:48]
    pr = sum(32 <= c < 127 or c in (10, 13) for c in head) / max(1, len(head))
    ok = i >= 0 or pr > 0.9 or out[:4] in (b'PK\x03\x04', b'\x89PNG', b'%PDF', b'\x7fELF', b'Salt') or out[:3] == b'\x1f\x8b\x08'
    if not ok and out[:1] == b'x' and out[:2] in (b'x\x9c', b'x\xda', b'x\x01'):
        try: ok = len(zlib.decompressobj().decompress(out)) > 8
        except zlib.error: pass
    if ok:
        hits.append(name); print('HIT', name, out[max(0, i-20):i+160] if i >= 0 else out[:160])

def gfmul(t):
    n = int.from_bytes(t, 'little') << 1
    if n >> 128: n = (n & ((1 << 128) - 1)) ^ 0x87
    return n.to_bytes(16, 'little')

def xts(k, data, sector, be=False):
    h = len(k) // 2
    e1, e2 = AES.new(k[:h], AES.MODE_ECB), AES.new(k[h:], AES.MODE_ECB)
    t = e2.encrypt(sector.to_bytes(16, 'big' if be else 'little'))
    out = b''
    for i in range(0, len(data) // 16 * 16, 16):
        out += X(e1.decrypt(X(data[i:i+16], t)), t); t = gfmul(t)
    return out

def xtea(k, data, le):
    f = '<' if le else '>'
    K = struct.unpack(f + '4I', k); out = b''
    for i in range(0, len(data) // 8 * 8, 8):
        a, b = struct.unpack(f + '2I', data[i:i+8]); s = (0x9E3779B9 * 32) & 0xffffffff
        for _ in range(32):
            b = (b - ((((a << 4) ^ (a >> 5)) + a) ^ (s + K[(s >> 11) & 3]))) & 0xffffffff
            s = (s - 0x9E3779B9) & 0xffffffff
            a = (a - ((((b << 4) ^ (b >> 5)) + b) ^ (s + K[s & 3]))) & 0xffffffff
        out += struct.pack(f + '2I', a, b)
    return out

for n, k in keys.items():
    L = len(k)
    if L >= 32 and L % 16 == 0 and L in (32, 64):
        for sec in range(0, 4):
            check(f'{n} xts {sec}', xts(k, d, sec))
        check(f'{n} xts be1', xts(k, d, 1, True))
    if L in (16, 24, 32):
        e = AES.new(k, AES.MODE_ECB)
        for s in range(16):
            body = d[s:]; body = body[:len(body)//16*16]
            raw = e.decrypt(body)
            check(f'{n} ecb {s}', raw)
            check(f'{n} cbc-any {s}', X(raw[16:], body))
        for iv_n, iv, body in (('zero', bytes(16), d), ('first', d[:16], d[16:]), ('hi', hi, d), ('lo', lo, d)):
            check(f'{n} cfb8 {iv_n}', AES.new(k, AES.MODE_CFB, iv).decrypt(body))
            check(f'{n} ctrLE {iv_n}', X(body, b''.join(e.encrypt(((int.from_bytes(iv, 'little') + c) % 2**128).to_bytes(16, 'little')) for c in range(32))))
        for nl in (8, 12, 15):
            for mode in (AES.MODE_EAX, AES.MODE_OCB):
                for s in (nl, nl + 16):
                    try: check(f'{n} aead{mode} n{nl} s{s}', AES.new(k, mode, nonce=d[:nl]).decrypt(d[s:-16] if s == nl else d[s:]))
                    except (ValueError, TypeError): pass
        check(f'{n} gcm tagfirst', AES.new(k, AES.MODE_GCM, nonce=d[:12]).decrypt(d[28:]))
    if L == 16:
        check(f'{n} xtea be', xtea(k, d, False)); check(f'{n} xtea le', xtea(k, d, True))
    if L == 32:
        for nl in (8, 12):
            c = ChaCha20.new(key=k, nonce=d[:nl]); c.seek(64)
            check(f'{n} chacha ctr1 n{nl}', c.decrypt(d[nl:]))
    if 16 <= L <= 24:
        try: check(f'{n} 3des', DES3.new(k, DES3.MODE_ECB).decrypt(d))
        except ValueError: pass
    if 4 <= L <= 56:
        bf = Blowfish.new(k, Blowfish.MODE_ECB).decrypt(d); check(f'{n} bf ecb', bf); check(f'{n} bf cbc', X(bf[8:], d))
    ks_a = b''.join(H('sha256', k + i.to_bytes(4, 'big')) for i in range(16))
    check(f'{n} shactr', X(d, ks_a))
    for s in range(len(d) - 40):
        x = bytes(c ^ k[i % L] for i, c in enumerate(d[s:s+48]))
        if b'CTF{' in x or b'BYPASS' in x: hits.append(n); print('HIT', n, 'xor', s, x)
    r = ARC4.new(k).encrypt(bytes(600)) if L >= 5 else None
    if r:
        for s in range(len(d) - 40):
            x = X(d[s:s+48], r[:48])
            if b'BYPASS' in x: hits.append(n); print('HIT', n, 'rc4@', s, x)
        check(f'{n} rc4drop', X(d, ARC4.new(k, drop=768).encrypt(bytes(512))) if hasattr(ARC4, 'new') else b'')
print(len(keys), 'keys,', len(hits), 'hits')
