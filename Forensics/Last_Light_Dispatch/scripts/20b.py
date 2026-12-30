import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from functools import lru_cache
A,B=load(20);e=A['observations'][0]['json'];J=e['jobs'];C=e['crews'];n=len(J);nc=len(C)
F=e['fees'];IT=e['initial_travel'];TT=e['transfer_time'];TF=e['transfer_fee'];ch=e['travel_charge']
opt=[[] for _ in range(nc)]
for c in range(nc):
    for a in range(n):
        for b in range(n):
            if a==b or F[c][a] is None or F[c][b] is None:continue
            s1=max(J[a]['earliest'],C[c]['ready']+IT[c][a]);f1=s1+J[a]['duration']
            if f1>J[a]['latest_finish']:continue
            s2=max(J[b]['earliest'],f1+TT[a][b]);f2=s2+J[b]['duration']
            if f2>J[b]['latest_finish']:continue
            rig=set()
            if J[a]['equipment']:rig|=set(range(s1,f1))
            if J[b]['equipment']:rig|=set(range(s2,f2))
            opt[c].append((F[c][a]+F[c][b]+TF[a][b]+IT[c][a]*ch,(J[a]['id'],J[b]['id']),(1<<a)|(1<<b),frozenset(rig)))
    opt[c].sort()
FULL=(1<<n)-1
@lru_cache(None)
def h(c,used):
    if c==nc:return 0 if used==FULL else 10**9
    return min([o[0]+h(c+1,used|o[2]) for o in opt[c] if not used&o[2]]+[10**9])
print(h(0,0));best=[10**9,None]
def dfs(c,used,cost,rig,path):
    if cost+h(c,used)>best[0]:return
    if c==nc:
        if (cost,path)<(best[0],best[1] or ((('~',),),)):best[:]=[cost,path]
        return
    for o in opt[c]:
        if used&o[2] or rig&o[3]:continue
        dfs(c+1,used|o[2],cost+o[0],rig|o[3],path+(o[1],))
dfs(0,0,0,frozenset(),())
a1='|'.join(f"{C[i]['id']}:{a}>{b}" for i,(a,b) in enumerate(best[1]))+f'|{best[0]}'
a2=sheared(B);print(a1,a2);fin(20,a1,a2)
