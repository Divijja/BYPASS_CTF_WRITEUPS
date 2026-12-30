from lib import *
import random
from functools import reduce
def mul(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1
        if a&256:a^=0x11b
        b>>=1
    return r
MT=[[mul(a,b) for b in range(256)] for a in range(256)];IV=[0]+[MT[a].index(1) for a in range(1,256)]
def solve(A,B):
    n=len(A);M=[list(a)+list(b) for a,b in zip(A,B)]
    for c in range(n):
        q=next((i for i in range(c,n) if M[i][c]),None)
        if q is None:return
        M[c],M[q]=M[q],M[c];t=MT[IV[M[c][c]]];M[c]=[t[x] for x in M[c]]
        for i in range(n):
            if i!=c and M[i][c]:t=MT[M[i][c]];M[i]=[x^t[y] for x,y in zip(M[i],M[c])]
    return [m[n:] for m in M]
G=files(17);O=G[0][1]['observations.json'];pr=O['probes'];n=7;C=[]
dot=lambda a,b:reduce(lambda u,v:u^v,(MT[x][y] for x,y in zip(a,b)))
for j in range(n): # per output cell
    while 1:
        s=random.sample(pr,8);X=solve([a+[1] for a,b in s],[[b[j]] for a,b in s])
        if not X:continue
        c=[q[0] for q in X];e=sum(dot(c,a+[1])!=b[j] for a,b in pr)
        if e<=11 and e<len(pr)//3:break
    C.append(c);print(e,end=' ')
m=[]
for t in O['target']:m+=[q[0] for q in solve([c[:7] for c in C],[[v^c[7]] for v,c in zip(t,C)])]
a1=bytes(m).rstrip(b'\0').decode();print(len(pr),a1,chk(a1,O))
O=G[1][1]['phase-mesh.json'];p=O['modulus'];N=O['nodes'];D={}
for r in O['readings']:D[r['a'],r['b']]=r['delta'];D[r['b'],r['a']]=-r['delta']%p
a0,v0=O['anchor'];ph={a0:v0}
for x in N:
    if x!=a0:
        c=Counter([D[a0,x]]);c.update((D[a0,m]+D[m,x])%p for m in N if m not in(a0,x));ph[x]=(v0+c.most_common(1)[0][0])%p
for _ in range(5):
    for x in N:
        if x!=a0:ph[x]=Counter((ph[m]+D[m,x])%p for m in N if m!=x).most_common(1)[0][0]
bad=sorted(r['id'] for r in O['readings'] if (ph[r['b']]-ph[r['a']]-r['delta'])%p);print(len(bad),O['faults'])
nxt(17,[a1,','.join(str(ph[x]) for x in N)+'|'+','.join(bad)])
