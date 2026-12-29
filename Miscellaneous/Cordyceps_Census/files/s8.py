import sys;sys.path.insert(0,'.')
from lib import *
P=load(8)
d=P[0][2]['observations.json']
inv={c:b for a,b,c in d['probes']}
a1=','.join(str(inv[t]) for t in d['target'])
assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['alignment.json']; A,B=d['first'],d['second'];n,m=len(A),len(B)
F={}
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        o=[]
        if i==n and j==m: F[i,j]=(0,'');continue
        if i<n: c,s=F[i+1,j]; o.append((c+d['deletion'][A[i]],'D'+s))
        if j<m: c,s=F[i,j+1]; o.append((c+d['insertion'][B[j]],'I'+s))
        if i<n and j<m: c,s=F[i+1,j+1]; o.append((c+d['substitution'][A[i]][B[j]],'M'+s))
        F[i,j]=min(o)
a2='%d|%s'%F[0,0]
open('a8.txt','w').write(a1+'\n'+a2)
