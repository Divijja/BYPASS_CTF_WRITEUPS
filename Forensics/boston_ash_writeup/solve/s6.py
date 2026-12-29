import sys,json,itertools;sys.path.append('.');import L
from statistics import median
P=L.load(6);j=json.loads(P[0][1]['seating.json']);N=j['names'];C=j['constraints'];print({c['kind'] for c in C})
def ok(p,c):
    a,b,v=p[c['a']],p[c['b']],c['value'];k=c['kind'];d=abs(a-b)
    if k=='distance':return d==v
    if k=='before':return a<b
    if k=='parity':return d%2==v
    if k=='gap':return d>=v
    raise Exception(k)
sols=[o for o in itertools.permutations(N) if (p:={n:i for i,n in enumerate(o)}) and all(ok(p,c) for c in C)]
print(len(sols));assert len(sols)==1
j=json.loads(P[1][1]['echo-ranges.json']);D={}
for a,b,h in j['replicates']:D.setdefault(frozenset((a,b)),[]).append(h)
cl={x:x for x in j['leaves']};out=[]
for h,a,b in sorted((median(v),*sorted(k)) for k,v in D.items()):
    A,B=cl[a],cl[b]
    if A!=B:
        m=','.join(sorted(set(A.split(','))|set(B.split(','))))
        for x in m.split(','):cl[x]=m
        out.append(f'{h}:{m}')
assert len(out)==len(j['leaves'])-1
L.save(6,','.join(sols[0])+'\n'+';'.join(out))
