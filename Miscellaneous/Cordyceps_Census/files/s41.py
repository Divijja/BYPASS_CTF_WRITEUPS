import sys;sys.path.insert(0,'.')
from lib import *
P=load(41)
d=P[0][2]['partition.json'];n=int(d['vertices']);best=None
for c in itertools.combinations(range(1,n),int(d['left_size'])-1):
    L=(0,)+c;s=set(L)
    if any(len(s.intersection(q['vertices']))!=q['left_count'] for q in d['quotas']): continue
    t=(sum(w for u,v,w in d['edges'] if (u in s)!=(v in s)),L)
    if best is None or t<best: best=t
a1='%d|'%best[0]+','.join(map(str,best[1]))
d=P[1][2]['observations.json'];pr=d['probes'];W=int(d['width']);fn=[]
def solve2(rows,n):
    piv={}
    for m,r in rows:
        while m:
            p=m.bit_length()-1
            if p not in piv: piv[p]=(m,r);break
            m^=piv[p][0];r^=piv[p][1]
        else:
            if r: return None
    x=0
    for p in sorted(piv):
        m,r=piv[p]
        if (bin(m&x).count('1')+r)&1: x|=1<<p
    return x,n-len(piv)
for i in range(W):
    found=[]
    for pair in (itertools.combinations(range(i),2) if i>=2 else [None]):
        rows=[]
        for x,y in pr:
            r=((x^y)>>i)&1
            if pair: r^=(x>>pair[0])&(x>>pair[1])&1
            rows.append(((x&((1<<i)-1))|(1<<i),r))
        s=solve2(rows,i+1)
        if s: found.append((s,pair))
    assert len(found)==1 and found[0][0][1]==0,(i,len(found))
    fn.append((found[0][0][0],found[0][1]))
def inv(y):
    x=0
    for i,(co,pair) in enumerate(fn):
        b=(y>>i)&1
        b^=bin((x|(1<<i))&co).count('1')&1
        if pair: b^=(x>>pair[0])&(x>>pair[1])&1
        x|=b<<i
    return x
m=b''.join(inv(y).to_bytes(3,'little') for y in d['target']).rstrip(b'\0')
assert hashlib.sha256(m).hexdigest()==d['answer_sha256']
open('a41.txt','w').write(a1+'\n'+m.decode());print(a1)
