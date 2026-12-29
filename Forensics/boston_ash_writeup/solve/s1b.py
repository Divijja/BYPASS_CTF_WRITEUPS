import sys,json,zlib,struct,hashlib,itertools;sys.path.append('.');import L
h,F=L.load(1)[1];j=json.loads(F['observations.json']);P={}
for x in j['pages']:
    b=bytes.fromhex(x)
    if zlib.crc32(b[:-4]).to_bytes(4,'little')==b[-4:]:
        P.setdefault(b[:4],{}).setdefault((b[4],b[5]),set()).add(b[6:-4])
fr={}
for fid,d in P.items():
    n=next(iter(d))[1]
    for ch in itertools.product(*[d[(i,n)] for i in range(n)]):
        f=b''.join(ch)
        if len(f)==38 and zlib.crc32(f[:-4]).to_bytes(4,'little')==f[-4:] and hashlib.blake2s(f[:22],digest_size=12).digest()==f[22:34]:
            fr[f[22:34]]=(f[2:14],f[14:22])
d=bytes.fromhex(j['terminal']);o=[]
while d!=bytes(12):
    p,pl=fr[d];o.append(pl);d=p
a=b''.join(o[::-1]).decode();print(hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256'],a)
open(L.S+'/a1.txt','a',newline='').write('\n'+a)
