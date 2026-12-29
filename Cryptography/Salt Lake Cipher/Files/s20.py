from h import *; from collections import Counter
o=get(20)['observations'];xs=[o['minimum']];C=Counter(o['pair_sums'])
while C:
    x=min(C)-xs[0]
    need=Counter(x+y for y in xs);assert all(C[k]>=v for k,v in need.items())
    C-=need;xs.append(x)
print(xs,sum(xs),max(xs));submit(20,xs)
