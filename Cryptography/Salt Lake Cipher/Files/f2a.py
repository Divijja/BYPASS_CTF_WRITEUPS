from ac import *; from sympy.ntheory.modular import crt
import itertools
r=folio(2)['cryptograms'][0]['observations'];cap=r[0]['json'];cal=r[1]['json']
res={}
for ch in cal['channels']:
    p=ch['modulus'];V=ch['test_vectors'];best=(0,)
    for (x1,y1),(x2,y2) in itertools.combinations(V,2):
        if (x1-x2)%p==0: continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        k=sum((g*x+b-y)%p==0 for x,y in V)
        if k>best[0]: best=(k,g,b,p)
    assert best[0]>=len(V)-2 and best[1]
    res[ch['channel']]=best
obs={c['channel']:c['captured'] for c in cap['records']}
ids=sorted(obs);vals={c:(obs[c]-res[c][2])*pow(res[c][1],-1,res[c][3])%res[c][3] for c in ids}
import random
while True:
    s=random.sample(ids,16)
    N=int(crt([res[c][3] for c in s],[vals[c] for c in s])[0])
    if N<2**150:
        bad=[c for c in ids if N%res[c][3]!=vals[c]]
        if len(bad)<=5: break
print(hashlib.sha256(N.to_bytes(19,'big')).hexdigest()==cap['sha256'],bad)
check(2,0,str(N)+'|'+','.join(bad))
