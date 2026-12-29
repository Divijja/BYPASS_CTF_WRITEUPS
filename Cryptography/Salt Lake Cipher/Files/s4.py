from h import *; from lib import *; from itertools import combinations
o=get(4)['observations'];p=o['p'];R=o['rows'];S=set()
for sub in combinations(R,10):
    M=[];b=[]
    for x,y,d in sub:
        M.append([pow(x,i,p) for i in range(12)]);b.append(y)
        M.append([i*pow(x,i-1,p)%p if i else 0 for i in range(12)]);b.append(d)
    v=solve(M,b,p)
    if v: S.add(tuple(v))
print(len(S))
submit(4,list(next(iter(S))))
