import sys;sys.path.insert(0,'.')
from lib import *
P=load(17)
d=P[0][2]['parse.json'];T=d['terminals'];n=len(T);C={}
for i,t in enumerate(T):
    for A,c in d['leaf_costs'].items(): C[i,i+1,A]=(c[t],'%s(%d)'%(A,t))
for l in range(2,n+1):
    for i in range(n-l+1):
        j=i+l
        for A,B,D,w in d['rules']:
            for k in range(i+1,j):
                if (i,k,B) in C and (k,j,D) in C:
                    x,y=C[i,k,B],C[k,j,D];t=(x[0]+y[0]+w,'%s(%s,%s)'%(A,x[1],y[1]))
                    if (i,j,A) not in C or t<C[i,j,A]: C[i,j,A]=t
a1='%d|%s'%C[0,n,d['root']]
d=P[1][2]['preferences.json'];L,R,K=d['left_preferences'],d['right_preferences'],d['costs']
lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R]
best=None
for m in itertools.permutations(range(9)):
    inv={r:l for l,r in enumerate(m)}
    if all(rr[r][inv[r]]<rr[r][l] for l in range(9) for r in L[l][:lr[l][m[l]]]):
        t=(sum(K[l][m[l]] for l in range(9)),m)
        if best is None or t<best: best=t
a2='%d|'%best[0]+','.join(map(str,best[1]))
print(a1[:60],a2);open('a17.txt','w').write(a1+'\n'+a2)
