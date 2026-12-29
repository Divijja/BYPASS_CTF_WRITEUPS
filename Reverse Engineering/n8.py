from lib import *
E=load(8,open('a7').read())['spectrum-graph.json'];C=E['costs'];Ed=E['edges'];N=len(C)
order=range(N);nb_=[[a for a,b in Ed if b==v]+[b for a,b in Ed if a==v] for v in range(N)]
lb=[0]*(N+1)
for v in range(N-1,-1,-1): lb[v]=lb[v+1]+min(C[v])
best=[10**9,None];c=[-1]*N
def go(v,t):
    if t+lb[v]>=best[0]:return   # first (lexicographically smallest) optimum kept
    if v==N: best[:]=[t,c[:]];return
    for k in range(4):
        if all(c[u]!=k for u in nb_[v]): c[v]=k;go(v+1,t+C[v][k]);c[v]=-1
go(0,0)
a8=f'{best[0]}|'+''.join(map(str,best[1]));print(a8);open('a8','w').write(a8);show(9,a8)
