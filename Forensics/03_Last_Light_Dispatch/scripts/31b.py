import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(31);e=A['observations'][0]['json'];W=e['width'];Pr=e['probes'];model=[]
def gf(rows):  # rows: (mask,b) -> solution or None
    pv={}
    for m,b in rows:
        for q in sorted(pv,reverse=True):
            if m>>q&1:m^=pv[q][0];b^=pv[q][1]
        if m:pv[m.bit_length()-1]=(m,b)
        elif b:return None
    s=0
    for q in sorted(pv):
        m,b=pv[q]
        if ((m&s).bit_count()&1)^b:s|=1<<q
    return s
for i in range(W):
    pairs=list(itertools.combinations(range(i),2)) if i>=2 else [None];sols=[]
    for pr in pairs:
        rows=[]
        for x,y in Pr:
            t=(y>>i&1)^(x>>i&1)
            if pr:t^=(x>>pr[0]&1)&(x>>pr[1]&1)
            rows.append(((x&((1<<i)-1))|(1<<i),t))  # bit i as constant
        s=gf(rows)
        if s is not None:sols.append((pr,s))
    assert len(sols)==1,(i,len(sols));model.append(sols[0])
def inv(y):
    x=0
    for i,(pr,s) in enumerate(model):
        b=(y>>i&1)^(s>>i&1)^((x&s&((1<<i)-1)).bit_count()&1)
        if pr:b^=(x>>pr[0]&1)&(x>>pr[1]&1)
        x|=b<<i
    return x
a1=b''.join(inv(t).to_bytes(3,'little') for t in e['target']).rstrip(b'\0');print(a1,hashlib.sha256(a1).hexdigest()==e['answer_sha256'])
e=B['observations'][0]['json'];W=e['width'];MK=(1<<W)-1
def F(B,r):
    o=0
    for i in range(W):
        l=B>>((i-1)%W)&1;c=B>>i&1;rr=B>>((i+1)%W)&1
        o|=(r>>(4*l+2*c+rr)&1)<<i
    return o
def rotl(x,k):k%=W;return ((x>>k)|(x<<(W-k)))&MK   # left rotation in cell order (bit0 leftmost): cell i <- cell i+k
sol=[]
for r in range(256):
    ok=True;rot=None
    for c in e['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']):a,b=b,a^F(b,r)
        ks=[k for k in range(W) if (rotl(a,k),rotl(b,k))==tuple(c['exported'])] if rot is None else ([rot] if (rotl(a,rot),rotl(b,rot))==tuple(c['exported']) else [])
        if not ks:ok=False;break
        rot=ks[0]
    if ok:sol.append((r,rot))
print(sol);r,k=sol[0];a,b=[rotl(v,-k) for v in e['exported_terminal']]
for _ in range(e['main_steps']):a,b=b^F(a,r),a
a2=f'{r},{k},{a},{b}';fin(31,a1.decode(),a2)
