from chain import *; from util import *
import struct
A,B=load(26)['cryptograms']
o=obs(A)['observations.json'];P=o['probes'];rows=[[(x>>i)&1 for i in range(32)]+[1] for x,y in P];M=[]
for j in range(32):
    v=[(y>>j)&1 for x,y in P]
    while True:
        S=random.sample(range(100),45);c=solve([rows[k] for k in S],[v[k] for k in S],2)
        if c and sum((sum(a*b for a,b in zip(r,c))&1)!=t for r,t in zip(rows,v))<=17 and not kernel([rows[k] for k in S],2): break
    M.append(c)
words=[]
for y in o['target']:
    x=solve([c[:32] for c in M],[((y>>j)&1)^M[j][32] for j in range(32)],2);words.append(sum(b<<i for i,b in enumerate(x)))
a1=struct.pack('<12I',*words).rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['inventory.json'];cls=[[i for i in o['items'] if i['class']==k] for k in range(5)];need=o['class_counts']
def prod(ks):
    res=[(0,0,())]
    for k in ks:
        res=[(m+sum(i['mass'] for i in c),f+sum(i['flux'] for i in c),ids+tuple(i['id'] for i in c)) for m,f,ids in res for c in itertools.combinations(cls[k],need[k])]
    return res
L={(m,f):ids for m,f,ids in prod([0,1])}
sols=[sorted(L[o['total_mass']-m,o['total_flux']-f]+ids) for m,f,ids in prod([2,3,4]) if (o['total_mass']-m,o['total_flux']-f) in L]
print(len(sols));a2=','.join(sols[0]);print(a2)
submit(26,[a1,a2])
