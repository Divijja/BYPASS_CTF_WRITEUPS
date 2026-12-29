from chain import *; from util import *
A,B=load(52)['cryptograms']
o=obs(A)['alignment.json'];a=o['first'];b=o['second'];S=o['substitution'];D=o['deletion'];I=o['insertion']
T=[[None]*(len(b)+1) for _ in range(len(a)+1)];T[len(a)][len(b)]=(0,'')
for i in range(len(a),-1,-1):
    for j in range(len(b),-1,-1):
        c=[]
        if i<len(a) and j<len(b): r=T[i+1][j+1];c.append((r[0]+S[a[i]][b[j]],'M'+r[1]))
        if i<len(a): r=T[i+1][j];c.append((r[0]+D[a[i]],'D'+r[1]))
        if j<len(b): r=T[i][j+1];c.append((r[0]+I[b[j]],'I'+r[1]))
        if c: T[i][j]=min(c)
a1=f'{T[0][0][0]}|{T[0][0][1]}';print(a1)
o=obs(B)['observations.json'];x=0;M=1
for p,s,pr,a,b,q,c in o['rows']:
    cand=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v)%p==q and (v**3+3*v+5)%p==c]
    assert len(cand)==1,cand
    x+=M*((cand[0]-x)*pow(M,-1,p)%p);M*=p
a2=str(x);print(a2,sha(a2)==o['answer_sha256'])
submit(52,[a1,a2])
