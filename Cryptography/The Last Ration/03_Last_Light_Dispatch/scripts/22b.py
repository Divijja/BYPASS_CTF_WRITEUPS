import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(22);e=A['observations'][0]['json'];Cs=e['constraints'];N=sorted({x for c in Cs for x in c[:2]});print(len(N),len(Cs));random.seed(1);best=None
for _ in range(3000):
    es=Cs[:];random.shuffle(es);pos={es[0][0]:0};ch=True
    while ch:
        ch=False
        for a,b,d in es:
            if a in pos and b not in pos:pos[b]=pos[a]+d;ch=True
            elif b in pos and a not in pos:pos[a]=pos[b]-d;ch=True
    if len(pos)<len(N):continue
    g=sum(pos[b]-pos[a]==d for a,b,d in Cs)
    if best is None or g>best[0]:best=(g,pos)
print(best[0]);pos=best[1]
for sgn in(1,-1):
    a1=','.join(sorted(N,key=lambda k:sgn*pos[k]))
    if hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256']:break
else:print('nohash')
e=B['observations'][0]['json'];W=e['width'];a2=None
for mm in range(4):
    img={}
    for y,px,m in e['rows']:
        mk=m^17;row=[p^mk if mm&1 else p for p in px]
        if y%2==1 and not mm&2:row=row[::-1]
        if y%2==0 and mm&2:row=row[::-1]
        for x,v in enumerate(row):img[y*W+x]=v
    s=''.join(e['alphabet'][img[i]%32] for i in e['indices'])
    if hashlib.sha256(s.encode()).hexdigest()==e['answer_sha256']:a2=s
print(a1,a2);fin(22,a1,a2)
