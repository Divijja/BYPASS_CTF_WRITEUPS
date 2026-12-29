import sys;sys.path.insert(0,'.')
from lib import *
P=load(39)
d=P[0][2]['echo-ranges.json'];R=collections.defaultdict(collections.Counter)
for a,b,h in d['replicates']: R[frozenset((a,b))][h]+=1
cl={l:{l} for l in d['leaves']};out=[]
for h,a,b in sorted((c.most_common(1)[0][0],*sorted(k)) for k,c in R.items()):
    if cl[a] is not cl[b]:
        s=cl[a]|cl[b]
        for l in s: cl[l]=s
        out.append('%d:%s'%(h,','.join(sorted(s))))
assert len(out)==len(d['leaves'])-1
a1=';'.join(out)
d=P[1][2]['observations.json'];p=int(d['p']);A=[];B=[]
for x,y in d['probes']:
    S=0;m=1
    for u,v in zip(x,y):
        A.append([u,1,m]);B.append((v-S)%p);S=(3*S+5*u+v)%p;m=m*3%p
a,b,s0=solve_mod(A,B,p);S=s0;m=[]
for v in d['target']:
    u=(v-b-S)*pow(a,-1,p)%p;m.append(u);S=(3*S+5*u+v)%p
a2=bytes(m).rstrip(b'\0');assert hashlib.sha256(a2).hexdigest()==d['answer_sha256']
open('a39.txt','w').write(a1+'\n'+a2.decode());print('ok')
