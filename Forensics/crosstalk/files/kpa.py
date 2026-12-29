"""Known-plaintext search: find any placement of IV/nonce and ciphertext that yields the flag prefix."""
import sys, hashlib
from Crypto.Cipher import AES, ChaCha20, Salsa20, Blowfish
from Crypto.Protocol.KDF import PBKDF2

d = open(sys.argv[1], 'rb').read()
lo = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a'); hi = b'USE_THE_LOW_IDS!'; ch = b'not_the_real_channel'
X = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
H = lambda n, x: hashlib.new(n, x).digest()
seq = bytes(range(16)); sport = bytes(range(0x40, 0x50))
base = {'lo': lo, 'hi': hi, 'lohex': lo.hex().encode(), 'chan': ch, 'lo^hi': X(lo, hi), 'lo^seq': X(lo, seq),
        'lo^sport': X(lo, sport), 'seq': seq, 'lo+hi': lo+hi, 'hi+lo': hi+lo, 'lorev': lo[::-1]}
keys = {}
for n, v in base.items():
    for kn, k in ((n, v), (f'md5({n})', H('md5', v)), (f'sha256({n})', H('sha256', v)), (f'sha256({n})16', H('sha256', v)[:16])):
        if len(k) in (16, 24, 32): keys[kn] = k

# OpenSSL "enc -pass" derivations
extra = []
for n in ('lo', 'hi', 'lohex', 'chan'):
    pw = base[n]
    for salted, salt, body in ((False, b'', d), (True, d[8:16], d[16:]) , (True, d[:8], d[8:])):
        for md in ('md5', 'sha256'):
            for klen in (16, 32):
                buf, prev = b'', b''
                while len(buf) < klen + 16:
                    prev = H(md, prev + pw + salt); buf += prev
                extra.append((f'evp {n} {md} {klen} salted={salted}', buf[:klen], buf[klen:klen+16]))
        for klen in (16, 32):
            buf = hashlib.pbkdf2_hmac('sha256', pw, salt, 10000, klen + 16)
            extra.append((f'pbkdf2 {n} {klen} salted={salted}', buf[:klen], buf[klen:]))
for name, k, iv in extra:
    keys[name] = k

fixed = {'zero': bytes(16), 'lo': lo, 'hi': hi, 'seq': seq, 'ch': ch[:16]}
fixed.update({f'iv:{n}': iv for n, k, iv in extra})

found = 0
def report(msg):
    global found
    found += 1; print('FOUND', msg)

for prefix in (b'BYPASS_', b'bypass_'):
    for kn, k in keys.items():
        e = AES.new(k, AES.MODE_ECB)
        # block ciphers in ECB/CBC: every ciphertext position, IV anywhere or fixed
        for j in range(len(d) - 15):
            p = e.decrypt(d[j:j+16])
            if p.startswith(prefix): report(f'{kn} ecb ct@{j}')
            want = X(p, prefix)
            i = d.find(want)
            if i >= 0: report(f'{kn} cbc ct@{j} iv@{i}')
            for vn, v in fixed.items():
                if X(p, v).startswith(prefix): report(f'{kn} cbc ct@{j} iv={vn}')
        # keystream modes: every IV/nonce position, ciphertext anywhere
        ivs = [(f'fixed {vn}', v) for vn, v in fixed.items()] + [(f'iv16@{i}', d[i:i+16]) for i in range(len(d) - 15)]
        for nl in (8, 12):
            ivs += [(f'n{nl}@{i} ctr{c}', d[i:i+nl] + c.to_bytes(16 - nl, 'big')) for i in range(len(d) - nl + 1) for c in (0, 1, 2)]
            ivs += [(f'n{nl} zero ctr{c}', bytes(nl) + c.to_bytes(16 - nl, 'big')) for c in (0, 1, 2)]
        ks = e.encrypt(b''.join(v for _, v in ivs))
        for x, (vn, _) in enumerate(ivs):
            i = d.find(X(ks[16*x:16*x+7], prefix))
            if i >= 0: report(f'{kn} stream {vn} ct@{i}')
        if len(k) == 32:
            for nl in (8, 12):
                for n_at in [None] + list(range(len(d) - nl + 1)):
                    nonce = bytes(nl) if n_at is None else d[n_at:n_at+nl]
                    s = ChaCha20.new(key=k, nonce=nonce).encrypt(bytes(128))
                    for c in (0, 1):
                        i = d.find(X(s[64*c:64*c+7], prefix))
                        if i >= 0: report(f'{kn} chacha n{nl}@{n_at} ctr{c} ct@{i}')
print(len(keys), 'keys;', found, 'found')
