import sys,json,zlib,hashlib;sys.path.append('.');import L
from collections import Counter
P=L.load(3);j=json.loads(P[0][1]['inscriptions.json']);A=j['alphabet'];N=int(j['original_length'])
def dist(a,b):
    r=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        n=[i]
        for k,y in enumerate(b,1):n.append(min(n[-1]+1,r[k]+1,r[k-1]+(x!=y)))
        r=n
    return r[-1]
out=[]
for rec in sorted(j['records'],key=lambda r:r['index']):
    if len(out)==0:print([k for k in rec])
    k=int(next(rec[x] for x in rec if 'crc' in x));found=set()
    for c in rec['copies'][:3]:
        base=[c[:i]+c[i+1:] for i in range(len(c))] if len(c)==N+1 else [c[:i]+ch+c[i:] for i in range(N) for ch in A]
        for b in set(base):
            for i in range(N):
                for ch in A:
                    s=b[:i]+ch+b[i+1:]
                    if zlib.crc32(s.encode())==k:found.add(s)
    found=[s for s in found if all(dist(s,c)<=2 for c in rec['copies'])]
    assert len(found)==1,found;out+=found
a0=''.join(out)
h,F=P[1];j=json.loads(F['card.json']);pr=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in j['calibration']]
perm=[];mask=[]
for i in range(8):
    (p,m),n=Counter((p,e[i]^l[p]) for l,e in pr for p in range(8)).most_common(1)[0];perm.append(p);mask.append(m);print(p,m,n,len(pr))
B=[F[f'lanes/{i}.bin'] for i in range(8)];o=bytearray()
for r in range(len(B[0])):
    w=[0]*8
    for i in range(8):w[perm[i]]=B[i][r]^mask[i]
    o+=bytes(w)
o=bytes(o[:int(j['size'])]);assert hashlib.sha256(o).hexdigest()==j['archive_sha256']
L.save(3,a0+'\n'+o[256:304].decode())
