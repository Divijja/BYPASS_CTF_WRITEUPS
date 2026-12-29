from ac import *; from lib import *; import random
d=folio(1)['cryptograms'][0]['observations'][0]['json'];p=d['p'];P=d['probes'];n=6
M=[];T=[]
for c in range(n):
    rows=[x+[1] for x,y in P];rhs=[y[c] for x,y in P]
    while True:
        s=random.sample(range(len(P)),7)
        v=solve([rows[i] for i in s],[rhs[i] for i in s],p)
        if v and sum(sum(a*b for a,b in zip(r,v))%p==t for r,t in zip(rows,rhs))>=len(P)-5: break
    M.append(v[:n]);T.append(v[n])
out=[]
for y in d['target']:
    out+=solve(M,[(a-b)%p for a,b in zip(y,T)],p)
check(1,0,bytes(out).rstrip(b'\0').decode())
