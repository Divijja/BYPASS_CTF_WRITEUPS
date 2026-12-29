import sys;sys.path.insert(0,'.')
from lib import *
import random
P=load(15)
d=P[0][2]['calibration.json'];q=d['modulus']
perms=collections.Counter(tuple(l['canonical'].index(v) for v in l['exported']) for l in d['channel_labels'])
perm=perms.most_common(1)[0][0]
def unp(v):
    o=[0]*6
    for j,i in enumerate(perm): o[i]=v[j]
    return o
S=d['samples'];X=[s['stimulus']+[1] for s in S];Y=[unp(s['exported']) for s in S]
rows=[];bad=set()
for c in range(6):
    for it in range(100000):
        I=random.sample(range(len(S)),7)
        s=solve_mod([X[i] for i in I],[Y[i][c] for i in I],q)
        if s is None: continue
        w=[i for i in range(len(S)) if sum(a*b for a,b in zip(X[i],s))%q!=Y[i][c]]
        if len(w)<=9: rows.append(s);bad|=set(w);break
assert len(rows)==6 and len(bad)==9,len(bad)
k=P[0][2]['capture.json'];al=k['alphabet'];prev=k['initial_feedback'];out=[]
A=[r[:6] for r in rows];b=[r[6] for r in rows]
for blk in k['blocks']:
    z=unp(blk);u=solve_mod(A,[(z[i]-b[i])%q for i in range(6)],q)
    p=[(u[i]-prev[i])%q for i in range(6)];out+=p;prev=z   # previous canonical output
s=''.join(al[v] for v in out)
tail=[n for n in range(len(s),len(s)-12,-1) if zlib.crc32(s[:n].encode())==k['crc32']]
assert tail,s
a1=s[:tail[0]]+'|'+','.join(sorted(S[i]['id'] for i in bad))
d=P[1][2]['observations.json'];p=d['p']
a,bb=solve_mod([[s,i] for s,i,n in d['probes']],[n for s,i,n in d['probes']],p)
x=d['terminal']
for u in reversed(d['inputs']): x=(x-bb*u)*pow(a,-1,p)%p
a2=str(x);assert hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']
print(a1,a2);open('a15.txt','w').write(a1+'\n'+a2)
