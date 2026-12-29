from lib import *
import random,itertools
c=load(3)
d=ob(c[0]);tr=d['traces'];par=lambda v:bin(v).count('1')&1
rows=[]
for bit in range(20):
    random.seed(bit);best=None
    for it in range(4000):
        piv={}
        for x,y in random.sample(tr,30):
            v=x|1<<20;r=y>>bit&1
            for p,(pv,pr) in piv.items():
                if v>>p&1:v^=pv;r^=pr
            if not v:continue
            p=v.bit_length()-1
            for q in piv:
                if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^r)
            piv[p]=(v,r)
            if len(piv)==21:break
        if len(piv)<21:continue
        w=sum(1<<p for p,(v,r) in piv.items() if r)
        err=sum(par((x|1<<20)&w)!=(y>>bit&1) for x,y in tr)
        if err<len(tr)*.2:break
    else:raise Exception('nobit')
    rows.append(w)
print(list(d), len(tr))
key=[k for k in d if k not in('width','traces')]
def enc(x):return sum(par((x|1<<20)&rows[b])<<b for b in range(20))
base=enc(0);piv={}
for i in range(20):
    v=enc(1<<i)^base;m=1<<i
    for p,(pv,pm) in piv.items():
        if v>>p&1:v^=pv;m^=pm
    p=v.bit_length()-1
    for q in piv:
        if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^m)
    piv[p]=(v,m)
def inv(y):
    y^=base;x=0
    for p,(v,m) in piv.items():
        if y>>p&1:x^=m;y^=v
    assert y==0
    return x
blocks=d[key[0]] if key else ob(c[0],1)
if isinstance(blocks,dict):print(list(blocks));blocks=list(blocks.values())[0]
a=','.join('%05x'%inv(y) for y in blocks)
s=ob(c[1],1);data=ob(c[1],0)
for mu in range(1,256,2):
  for bi in range(256):
    if sum((mu*x+bi)%256!=y for x,y in s['calibration'])<=6:
        I=pow(mu,-1,256);fb=s['initial_feedback'];out=[]
        for y in data:
            out.append(I*(y-bi)%256^fb);fb=y
        o=bytes(out);print(mu,bi,hashlib.sha256(o).hexdigest()==s['archive_sha256']);b=o[256:304].decode()
print(a,b)
nxt(3,a,b)
