from lib import *
import itertools
from collections import defaultdict
e=json.load(open('n4.txt'))['evidence'][0]['json'];best=[]
for k in range(2,6):
  for p in((0,1),(1,0)):
    for g in itertools.product((1,-1),repeat=2):
      c=defaultdict(list)
      for b in e['base']:
        r=[g[i]*b[1+p[i]]*k for i in(0,1)]
        for w in e['plate']:c[w[0]-r[0],w[1]-r[1]].append(b[0])
      m=max(c.items(),key=lambda z:len(z[1]));best.append((len(m[1]),k,p,g,m))
best.sort(key=lambda z:-z[0]);print([b[:4] for b in best[:3]])
a=','.join(sorted(best[0][4][1]));t=unlock(5,a)
if t: open('a4','w').write(a);show(t,12000)
