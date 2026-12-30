import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools
A,B=load(2);e=A['observations'][0]['json'];N=e['names'];C=e['constraints'];print(set(c['kind'] for c in C))
def ok(pos,c):
    a,b=pos[c['a']],pos[c['b']];d=abs(a-b);k=c['kind'];v=c['value']
    return {'distance':d==v,'before':(a<b)==bool(v),'parity':d%2==v,'gap':d>=v}[k]
print([c for c in C if c['kind'] in('before','gap')][:4])
S=[]
for p in itertools.permutations(range(10)):
    pos=dict(zip(N,p))
    if all(ok(pos,c) for c in C):S.append(p)
print(len(S));pos=dict(zip(N,S[0]));a1=','.join(sorted(N,key=pos.get))
e=B['observations'][0]['json'];E=e['edges'];Co=e['costs'];n=len(Co);adj=[set() for _ in range(n)]
for a,b in E:adj[a].add(b);adj[b].add(a)
best=[10**9,None];x=[0]*n
mn=[min(c) for c in Co];suf=[sum(mn[i:]) for i in range(n+1)]
def r(i,c):
    if c+suf[i]>best[0]:return
    if i==n:
        if (c,x)<(best[0],best[1] or [9]*n):best[:]=[c,x[:]]
        return
    for k in range(4):
        if all(x[j]!=k for j in adj[i] if j<i):x[i]=k;r(i+1,c+Co[i][k])
r(0,0);a2=f"{best[0]}|"+''.join(map(str,best[1]));print(a1,a2)
fin(2,a1,a2)
