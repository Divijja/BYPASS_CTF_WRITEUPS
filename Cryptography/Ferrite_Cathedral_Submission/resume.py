"""Usage: python3 resume.py Ferrite_Cathedral.json keys.json
Re-opens every folio that has saved keys and writes f<N>.json."""
import sys,json,hashlib,zlib
entries=json.load(open(sys.argv[1]))['archive']['entries']
for n,answers in json.load(open(sys.argv[2])).items():
    c=bytes.fromhex(entries[int(n)-1])
    ks=hashlib.shake_256(b'FC'+int(n).to_bytes(4,'big')+'\n'.join(answers).encode()).digest(len(c))
    open(f'f{n}.json','wb').write(zlib.decompress(bytes(a^b for a,b in zip(c,ks))))
    print('opened folio',n)
