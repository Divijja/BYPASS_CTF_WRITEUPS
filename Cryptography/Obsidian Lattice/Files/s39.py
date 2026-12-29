from chain import *; from util import *
import zlib
A,B=load(39)['cryptograms']
o=obs(A);card=o['card.json'];std=card['canonical_alphabet'];M={}
for e in card['examples']:
    s=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=');assert len(s)==len(e['encoded'])
    for a,b in zip(s,e['encoded']): assert M.setdefault(b,a)==a
assert len(M)==32
R={}
for r in o['records.json']:
    if zlib.crc32(r['content'].encode())==r['crc32']: assert R.setdefault(r['order'],r['content'])==r['content']
s=''.join(M[c] for i in sorted(R) for c in R[i]);d=base64.b32decode(s+'='*(-len(s)%8))
print(sha(d)==card['archive_sha256']);a1=d[256:304].decode();print(a1)
o=obs(B)['observations.json'];p=257
rows=[[1]+x+[x[i]*x[j] for i,j in itertools.combinations(range(7),2)] for x,y in o['probes']];v=[y for x,y in o['probes']]
while True:
    S=random.sample(range(100),29);c=solve([rows[i] for i in S],[v[i] for i in S],p)
    if c and sum((sum(a*b for a,b in zip(r,c))-t)%p==0 for r,t in zip(rows,v))>=82: break
a2=','.join(map(str,c));print(sum(x!=0 for x in c[8:]),sha(a2)==o['answer_sha256'])
submit(39,[a1,a2])
