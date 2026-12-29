from lib import *
import itertools,random
c=load(9);d=ob(c[0],0);cap=ob(c[0],1);P=d['modulus']
# exported[j]=canonical[perm[j]]
perm=min(itertools.permutations(range(6)),key=lambda q:sum(l['exported']!=[l['canonical'][i] for i in q] for l in d['channel_labels']))
def canon(e):
    o=[0]*6
    for j,i in enumerate(perm):o[i]=e[j]
    return o
S=[(s['id'],s['stimulus'],canon(s['exported'])) for s in d['samples']]
def solve(A):
    n=len(A[0])-1;r=[a[:] for a in A]
    for col in range(n):
        p=next((i for i in range(col,len(r)) if r[i][col]),None)
        if p is None:return None
        r[col],r[p]=r[p],r[col];inv=pow(r[col][col],-1,P);r[col]=[v*inv%P for v in r[col]]
        for i in range(len(r)):
            if i!=col and r[i][col]:
                f=r[i][col];r[i]=[(a-f*b)%P for a,b in zip(r[i],r[col])]
    return [r[i][n] for i in range(n)]
ev=lambda W,x:[(sum(a*b for a,b in zip(w,x))+w[6])%P for w in W]
random.seed(0)
while True:
    smp=random.sample(S,7)
    W=[solve([x+[1,y[o]] for _,x,y in smp]) for o in range(6)]
    if None in W:continue
    bad=[i for i,x,y in S if ev(W,x)!=y]
    if len(bad)==9:break
# invert the matrix
M=[[W[r][k] for k in range(6)] for r in range(6)]
prev=cap['initial_feedback'];out=''
for blk in cap['blocks']:
    y=canon(blk)
    z=solve([M[r]+[(y[r]-W[r][6])%P] for r in range(6)])
    out+=''.join(cap['alphabet'][(z[i]-prev[i])%P] for i in range(6));prev=y
print([k for k in cap])
a=out[:cap.get('length',len(out))]
a_=a+'|'+','.join(sorted(bad))
r=ob(c[1]);p=r['p'];co=r['coefficients'];roots=[]
for x in range(p):
    v=0
    for q in reversed(co):v=(v*x+q)%p
    if not v:roots.append(x)
b=','.join(map(str,roots));print(a_);print(b,len(roots),hashlib.sha256(b.encode()).hexdigest()==r['answer_sha256'])
nxt(9,a_,b)
