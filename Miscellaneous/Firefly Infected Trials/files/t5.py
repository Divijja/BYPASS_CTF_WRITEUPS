from t0 import *
import itertools
y=data(5)
def combos(cl):
    lists=[list(itertools.combinations([i for i in y['items'] if i['class']==c],y['class_counts'][c])) for c in cl]
    for p in itertools.product(*lists):
        s=[i for g in p for i in g]
        yield sum(i['mass'] for i in s),sum(i['flux'] for i in s),[i['id'] for i in s]
L={(m,f):ids for m,f,ids in combos([0,1,2])}
sols=[L[k]+ids for m,f,ids in combos([3,4]) if (k:=(y['total_mass']-m,y['total_flux']-f)) in L]
print(len(sols))
a=','.join(sorted(sols[0]))
z=data(5,1);D=z['distance'];P=z['placement'];I=z['interaction'];n=11
lb_pl=[min(v for v in P[i] if v is not None) for i in range(n)]
order=sorted(range(n),key=lambda i:-sum(I[i]))
best=[10**18,None,0];asg=[None]*n;md=min(D[i][j] for i in range(n) for j in range(n) if i!=j)
def bt(k,used,cost):
    if k==n:
        if cost<best[0]:best[:]=[cost,asg[:],1]
        elif cost==best[0]:best[2]+=1
        return
    lb=cost
    rest=order[k:]
    for i in rest:
        m=min((P[i][s]+sum(I[i][j]*D[s][asg[j]] for j in order[:k]) for s in range(n) if not used>>s&1 and P[i][s] is not None),default=None)
        if m is None:return
        lb+=m
    lb+=md*sum(I[a][b] for x_,a in enumerate(rest) for b in rest[x_+1:])
    if lb>best[0]:return
    i=order[k]
    cands=sorted((P[i][s]+sum(I[i][j]*D[s][asg[j]] for j in order[:k]),s) for s in range(n) if not used>>s&1 and P[i][s] is not None)
    for c,s in cands:
        asg[i]=s;bt(k+1,used|1<<s,cost+c);asg[i]=None
bt(0,0,0);print(best)
answer(5,[a,','.join(map(str,best[1]))+f'|{best[0]}'])
