import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools,json
A,B=load(2);e=A['observations'][0]['json'];N=e['names'];C=e['constraints'];a2=json.load(open('a2.json'))[1]
for gv in('ge','eq'):
  for bv in (0,1):
    def ok(pos,c):
        a,b=pos[c['a']],pos[c['b']];d=abs(a-b);k=c['kind'];v=c['value']
        if k=='before':return (a<b)==(bool(v) if bv==0 else not v)
        return {'distance':d==v,'parity':d%2==v,'gap':d>=v if gv=='ge' else d==v}[k]
    S=[p for p in itertools.permutations(range(10)) if all(ok(dict(zip(N,p)),c) for c in C)]
    print(gv,bv,len(S))
    for p in S[:3]:
        pos=dict(zip(N,p));a1=','.join(sorted(N,key=pos.get))
        if unlock(3,[a1,a2]):print('OK',a1);fin(2,a1,a2);raise SystemExit
