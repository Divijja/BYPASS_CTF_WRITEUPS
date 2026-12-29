import sys, struct, hashlib, zlib, collections, math
from Crypto.Cipher import AES, ARC4, ChaCha20, Salsa20, ChaCha20_Poly1305

pc = open(sys.argv[1], 'rb').read()
d = open(sys.argv[2], 'rb').read()

def csum(b):
    if len(b) % 2: b += b'\0'
    s = sum(struct.unpack('>%dH' % (len(b)//2), b))
    while s >> 16: s = (s & 0xffff) + (s >> 16)
    return s ^ 0xffff

off = 24; pkts = []
while off < len(pc):
    incl = struct.unpack('<I', pc[off+8:off+12])[0]
    p = pc[off+16:off+16+incl]; off += 16 + incl
    ip = p[14:34]; udp = p[34:]
    pseudo = ip[12:20] + bytes([0, 17]) + udp[4:6]
    print('ipck', hex(csum(ip)), 'udpfield', udp[6:8].hex(), 'udpverify', hex(csum(pseudo + udp)), 'ulen', struct.unpack('>H', udp[4:6])[0], len(udp), 'eth', p[:14].hex())
    pkts.append(udp[8:])
print('blob entropy', -sum(c/len(d)*math.log2(c/len(d)) for c in collections.Counter(d).values()))
bl = [d[i:i+16] for i in range(0, len(d), 16)]
print('repeated blocks', len(bl) - len(set(bl)))

ids = b''.join(p[:2] for p in pkts)
lo, hi = ids[1::2], ids[::2]
H = lambda n, x: hashlib.new(n, x).digest()
base = {'lo': lo, 'hi': hi, 'ids': ids, 'lo+hi': lo+hi, 'hi+lo': hi+lo, 'lorev': lo[::-1],
        'chan': b'not_the_real_channel', 'lo^seq': bytes(c ^ i for i, c in enumerate(lo))}
keys = {}
for n, v in base.items():
    if len(v) in (16, 24, 32): keys[n] = v
    for h in ('md5', 'sha1', 'sha256'):
        keys[f'{h}({n})'] = H(h, v)[:32]
    keys[f'sha256({n})[:16]'] = H('sha256', v)[:16]
ivs = {'zero': bytes(16), 'lo': lo, 'hi': hi, 'md5lo': H('md5', lo)}

found = []
def check(name, out):
    i = out.find(b'CTF{')
    pr = sum(32 <= c < 127 or c in (10, 13) for c in out[:64]) / max(1, len(out[:64]))
    magic = out[:4] in (b'PK\x03\x04', b'\x89PNG', b'%PDF', b'\x7fELF', b'Salt') or out[:3] == b'\x1f\x8b\x08' or out[:2] in (b'x\x9c', b'x\xda')
    pad = out[-1] if out else 0
    padded = 3 < pad <= 16 and out[-pad:] == bytes([pad]) * pad
    if i >= 0 or pr > 0.85 or magic or padded:
        found.append(name); print('HIT', name, out[:200] if i < 0 else out[max(0, i-20):i+120])

for kn, k in keys.items():
    if len(k) in (16, 24, 32):
        check(kn+' ecb', AES.new(k, AES.MODE_ECB).decrypt(d))
        for s in range(0, 65):
            body = d[s:]
            for vn, iv in list(ivs.items()) + ([('prefix', d[s-16:s])] if s >= 16 else []) + ([('first', d[:16])] if s == 16 else []):
                n = f'{kn} off{s} iv={vn}'
                check(n+' ctr', AES.new(k, AES.MODE_CTR, nonce=b'', initial_value=iv).decrypt(body))
                check(n+' ofb', AES.new(k, AES.MODE_OFB, iv).decrypt(body))
                check(n+' cfb', AES.new(k, AES.MODE_CFB, iv, segment_size=128).decrypt(body))
                if len(body) % 16 == 0:
                    check(n+' cbc', AES.new(k, AES.MODE_CBC, iv).decrypt(body))
            for ln in (8, 12):
                check(f'{kn} off{s} gcm{ln}', AES.new(k, AES.MODE_GCM, nonce=d[s:s+ln]).decrypt(d[s+ln:]))
                check(f'{kn} off{s} ctrn{ln}', AES.new(k, AES.MODE_CTR, nonce=d[s:s+ln]).decrypt(d[s+ln:]))
    for s in range(0, 33):
        check(f'{kn} rc4 {s}', ARC4.new(k).decrypt(d[s:]) if len(k) >= 5 else b'')
        check(f'{kn} xor {s}', bytes(c ^ k[i % len(k)] for i, c in enumerate(d[s:])))
    if len(k) == 32:
        for ln in (8, 12, 24):
            check(f'{kn} chacha n{ln}', ChaCha20.new(key=k, nonce=d[:ln]).decrypt(d[ln:]))
        check(f'{kn} chacha n0', ChaCha20.new(key=k, nonce=bytes(12)).decrypt(d))
        check(f'{kn} salsa', Salsa20.new(key=k, nonce=d[:8]).decrypt(d[8:]))
print(len(found), 'hits')
