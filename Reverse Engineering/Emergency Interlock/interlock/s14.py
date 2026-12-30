import random,hashlib,struct
exec(open('nx.py').read())
e=json.load(open('n14.json',encoding='utf-8'))['evidence'][0]['json'];P=e['probes'];NP=len(P)
X=[sum((x>>j&1)<<t for t,(x,y) in enumerate(P)) for j in range(32)]
Y=[sum((y>>j&1)<<t for t,(x,y) in enumerate(P)) for j in range(32)]
ALL=(1<<NP)-1;cnt=lambda v:bin(v).count('1')
rel=[]
for k in range(1,32):
    best=max((NP-cnt(Y[0]^Y[k]^X[a]^X[b]^(ALL if c else 0)),a,b,c) for a in range(32) for b in range(32) for c in (0,1) if a!=b)
    rel.append(best[1:])
    assert best[0]>=NP-17,(k,best)
j0=set.intersection(*[{a,b} for a,b,c in rel]);assert len(j0)==1;j0=j0.pop()
rel=[(j0,a+b-j0,c) for a,b,c in rel]
pi=[j0]+[b for a,b,c in rel];d=[0]+[c for a,b,c in rel];assert len(set(pi))==32
par=lambda v:cnt(v)&1
rows=[(x|1<<32,(y^(x>>j0))&1) for x,y in P];random.seed(1)
for it in range(100000):
    piv={}
    for m,v in random.sample(rows,NP):
        while m:
            b=m.bit_length()-1
            if b not in piv:piv[b]=(m,v);break
            m^=piv[b][0];v^=piv[b][1]
        if len(piv)==33:break
    s=0
    for b in sorted(piv):
        m,v=piv[b]
        if par(m&s)^v:s|=1<<b
    if sum(par(m&s)==v for m,v in rows)>=NP-17:break
m=s&0xffffffff;c0=s>>32
F=lambda x:sum((((x>>pi[k])^par(m&x)^c0^d[k])&1)<<k for k in range(32))
# invert the affine map
def inv(y):
    eq=[((1<<pi[k])^m,((y>>k)^c0^d[k])&1) for k in range(32)];piv={}
    for a,v in eq:
        for b,(am,av) in piv.items():
            if a>>b&1:a^=am;v^=av
        b=a.bit_length()-1
        for k,(am,av) in list(piv.items()):
            if am>>b&1:piv[k]=(am^a,av^v)
        piv[b]=(a,v)
    x=sum(v<<b for b,(a,v) in piv.items());assert F(x)==y;return x
msg=b''.join(struct.pack('<I',inv(y)) for y in e['target']).decode()
print(msg,hashlib.sha256(msg.encode()).hexdigest().startswith(e['answer_sha256'][:40]));submit(15,msg)
