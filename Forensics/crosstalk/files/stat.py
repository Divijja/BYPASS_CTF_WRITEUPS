"""Flag any decryption that looks non-random, whatever its format."""
import sys, hashlib, subprocess
from Crypto.Cipher import AES, ARC4, CAST, ARC2, Blowfish, ChaCha20, Salsa20

d = open(sys.argv[1], 'rb').read()
lo = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a'); hi = b'USE_THE_LOW_IDS!'
ids = bytes(v for p in zip(hi, lo) for v in p)

def score(o):
    worst = 0
    for s in range(0, max(1, len(o) - 47), 8):
        w = o[s:s+48]
        if len(w) < 48: break
        worst = max(worst, sum(32 <= c < 127 or c in (10, 13) for c in w), 4 * w.count(0))
    return worst

def check(name, o):
    s = score(o)
    if s >= 37: print('ODD', s, name, o[:128])

keys = {'lo': lo, 'lo+0': lo + bytes(16), '0+lo': bytes(16) + lo, 'ids': ids, 'sha256lo': hashlib.sha256(lo).digest(), 'hi': hi, 'hi+lo': hi+lo}
ivs = {'zero': bytes(16), 'hi': hi, 'lo': lo, 'first': None}
for kn, k in keys.items():
    for vn, iv in ivs.items():
        body = d if iv is not None else d[16:]; v = iv or d[:16]
        if len(k) in (16, 24, 32):
            for mn, m in (('cbc', AES.MODE_CBC), ('ofb', AES.MODE_OFB), ('cfb', AES.MODE_CFB)):
                kw = {'segment_size': 128} if mn == 'cfb' else {}
                check(f'aes {mn} {kn} {vn}', AES.new(k, m, v, **kw).decrypt(body))
            check(f'aes ctr {kn} {vn}', AES.new(k, AES.MODE_CTR, nonce=b'', initial_value=v).decrypt(body))
        for cn, mod in (('cast', CAST), ('rc2', ARC2), ('bf', Blowfish)):
            if cn == 'cast' and len(k) > 16: continue
            if cn == 'rc2' and len(k) > 128: continue
            check(f'{cn} cbc {kn} {vn}', mod.new(k, mod.MODE_CBC, v[:8]).decrypt(body))
            check(f'{cn} ecb {kn}', mod.new(k, mod.MODE_ECB).decrypt(body))
    check(f'rc4 {kn}', ARC4.new(k).decrypt(d))
    # other 128/256-bit ciphers via the openssl binary
    for alg in ('sm4', 'camellia-%d', 'aria-%d', 'seed'):
        if '%d' in alg:
            if len(k) not in (16, 24, 32): continue
            alg = alg % (len(k) * 8)
        elif len(k) != 16: continue
        for mode in ('ecb', 'cbc', 'ctr', 'ofb', 'cfb'):
            for vn, iv in ivs.items():
                if mode == 'ecb' and vn != 'zero': continue
                body = d if iv is not None else d[16:]; v = iv or d[:16]
                cmd = ['openssl', 'enc', '-d', f'-{alg}-{mode}', '-K', k.hex(), '-nopad']
                if mode != 'ecb': cmd += ['-iv', v.hex()]
                r = subprocess.run(cmd, input=body, capture_output=True)
                if r.returncode == 0: check(f'{alg} {mode} {kn} {vn}', r.stdout)
print('done')
