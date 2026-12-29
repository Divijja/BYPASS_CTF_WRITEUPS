from lib import *
import itertools,random
c=load(15);s=ob(c[0]);pr=s['probes'];W=s['width'];print([k for k in s],len(pr))
def fit(i,a,b):
    piv={}
    for x,y in pr:
        v=(x&((1<<i)-1))|1<<i;r=(y>>i^x>>i^(x>>a&x>>b if a is not None else 0))&1
        for p,(pv,pr_) in piv.items():
            if v>>p&1:v^=pv;r^=pr_
        if not v:
            if r:return None
            continue
        p=v.bit_length()-1
        for q in piv:
            if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^r)
        piv[p]=(v,r)
    return sum(1<<p for p,(v,r) in piv.items() if r)
F=[]
for i in range(W):
    so=[(a,b,w) for a,b in (itertools.combinations(range(i),2) if i>=2 else [(None,None)]) if (w:=fit(i,a,b)) is not None]
    assert so,('noisy',i);assert len(so)==1,len(so);F.append(so[0])
def inv(y):
    x=0
    for i,(a,b,w) in enumerate(F):
        v=bin((x|1<<i)&w).count('1')&1
        if a is not None:v^=x>>a&x>>b&1
        x|=((y>>i^v)&1)<<i
    return x
tg=s['target'];o=b''.join(inv(y).to_bytes(3,'little') for y in tg)
print(o);
h=s.get('answer_sha256')
for cand in (o,b''.join(inv(y).to_bytes(3,'big') for y in tg)):
    z=cand.rstrip(b'\0')
    if hashlib.sha256(z).hexdigest()==h:a=z.decode();break
else:raise Exception('hash')
g=ob(c[1]);al=g['alphabet'];L=g['original_length'];print(a,[k for k in g],[k for k in g['records'][0]])
def ed(a,b):
    pv=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]
        for j,y in enumerate(b,1):cur.append(min(pv[j]+1,cur[-1]+1,pv[j-1]+(x!=y)))
        pv=cur
    return pv[-1]
out=''
for rec in sorted(g['records'],key=lambda r:r['index']):
    cp=rec['copies'];crc=rec.get('crc32')
    sc=lambda t:sum(ed(t,x) for x in cp)
    random.seed(0);found=None
    for start in cp*3:
        t=(start+al[0]*L)[:L];cur=sc(t)
        while True:
            if zlib.crc32(t.encode())==crc:found=t;break
            nb={t[:i]+ch+t[i+1:] for i in range(L) for ch in al}
            nb|={ (u[:j]+ch+u[j:]) for i in range(L) for u in [t[:i]+t[i+1:]] for j in range(L) for ch in al}
            hit=[u for u in nb if zlib.crc32(u.encode())==crc and all(ed(u,x)<=2 for x in cp)]
            if hit:found=hit[0];break
            m=min(nb,key=lambda u:(sc(u),random.random())) if False else min((u for u in {t[:i]+ch+t[i+1:] for i in range(L) for ch in al}),key=sc)
            if sc(m)>=cur:break
            t,cur=m,sc(m)
        if found:break
    assert found,rec['index'];out+=found
print(out)
nxt(15,a,out)
