"""Passwords salted with bytes from the blob (salt | nonce/iv | ciphertext | tag and similar)."""
import sys, hashlib, hmac, zlib
from multiprocessing import Pool
from Crypto.Cipher import AES

lo = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a'); hi = b'USE_THE_LOW_IDS!'
PW = {'lo': lo, 'lohex': lo.hex().encode(), 'hi': hi, 'chan': b'not_the_real_channel'}

def hkdf(pw, salt, info, n=48):
    prk = hmac.new(salt or bytes(32), pw, 'sha256').digest(); t = out = b''; i = 1
    while len(out) < n:
        t = hmac.new(prk, t + info + bytes([i]), 'sha256').digest(); out += t; i += 1
    return out[:n]

def readable(o):
    w = o[:48]
    return b'CTF{' in o or (len(w) >= 16 and sum(32 <= c < 127 or c in (10, 13) for c in w) >= 0.9 * len(w))

def run(job):
    d, pn, slen, sname, salt, rest = job
    pw = PW[pn]; hits = []
    derived = []
    for it in (1, 1000, 4096, 10000, 65536, 100000, 200000, 480000, 600000):
        for h in ('sha1', 'sha256'):
            derived.append((f'pbkdf2-{h}-{it}', hashlib.pbkdf2_hmac(h, pw, salt, it, 48)))
    for nn in (2**14, 2**15):
        derived.append((f'scrypt-{nn}', hashlib.scrypt(pw, salt=salt, n=nn, r=8, p=1, dklen=48, maxmem=2**27)))
    for info in (b'', b'crosstalk', b'aes', b'encryption', b'key'):
        derived.append((f'hkdf-{info}', hkdf(pw, salt, info)))
    derived += [('sha256(pw+salt)', hashlib.sha256(pw + salt).digest()), ('sha256(salt+pw)', hashlib.sha256(salt + pw).digest()),
                ('hmac', hmac.new(pw, salt, 'sha256').digest()), ('hmac-r', hmac.new(salt, pw, 'sha256').digest())]
    for dn, km in derived:
        for klen in (16, 32):
            if len(km) < klen: continue
            k = km[:klen]; tag = f'{pn} {sname}{slen} {dn} k{klen}'
            for nl in (12, 16):
                n, body = rest[:nl], rest[nl:]
                for tn, ct, t in (('tail', body[:-16], body[-16:]), ('head', body[16:], body[:16])):
                    try: hits.append(f'{tag} gcm n{nl} {tn} {AES.new(k, AES.MODE_GCM, nonce=n).decrypt_and_verify(ct, t)[:200]}')
                    except ValueError: pass
                o = AES.new(k, AES.MODE_GCM, nonce=n).decrypt(body)
                if readable(o): hits.append(f'{tag} gcm-noverify n{nl} {o[:200]}')
            iv, body = rest[:16], rest[16:]
            body16 = body[:len(body) // 16 * 16]
            for mn, o in (('cbc', AES.new(k, AES.MODE_CBC, iv).decrypt(body16)),
                          ('ctr', AES.new(k, AES.MODE_CTR, nonce=b'', initial_value=iv).decrypt(body)),
                          ('ctr8', AES.new(k, AES.MODE_CTR, nonce=rest[:8]).decrypt(rest[8:])),
                          ('cfb', AES.new(k, AES.MODE_CFB, iv, segment_size=128).decrypt(body))):
                if readable(o): hits.append(f'{tag} {mn} {o[:200]}')
            if len(km) >= klen + 16:  # IV derived alongside the key
                body16 = rest[:len(rest) // 16 * 16]
                o = AES.new(k, AES.MODE_CBC, km[klen:klen+16]).decrypt(body16)
                if readable(o): hits.append(f'{tag} cbc-derived-iv {o[:200]}')
    return hits

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    jobs = [(d, pn, sl, sn, salt, rest) for pn in PW for sl in (8, 16)
            for sn, salt, rest in (('head', d[:sl], d[sl:]), ('tail', d[-sl:], d[:-sl]))]
    jobs += [(d, pn, 0, sn, s, d) for pn in PW for sn, s in (('empty', b''), ('chan', b'not_the_real_channel'), ('dom', b'example.com'), ('hi', hi), ('name', b'crosstalk'))]
    with Pool() as p:
        hits = [h for r in p.map(run, jobs) for h in r]
    print('\n'.join(hits[:30])); print(len(jobs), 'jobs,', len(hits), 'hits')
