from lib import *
from collections import defaultdict
R=json.load(open('n17.txt'))['evidence'][0]['json']['rays'];H=defaultdict(set)
for i,p,d in R:
    for t in range(1,3000):H[tuple(a+t*b for a,b in zip(p,d))].add(i)
top=sorted(H.items(),key=lambda z:-len(z[1]))[:3];print([(k,len(v)) for k,v in top])
P,g=top[0];a=','.join(map(str,P))+'|'+','.join(sorted(r[0] for r in R if r[0] not in g));print(a);t=unlock(18,a)
if t: open('a17','w').write(a);show(t,24000)
