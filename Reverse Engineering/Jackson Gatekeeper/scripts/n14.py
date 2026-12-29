from lib import *
E=load(14,open('a13').read())['observations.json']
names=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR'];Q=E['probes'];P=E['program']
ops=sorted({i[0] for q in Q for i in q[1]}|{i[0] for i in P});print(ops)
def f(n,r,a,b,inv=False):
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+(-b if inv else b))&65535
    elif n=='ROT':
        k=b%16
        if inv:k=(16-k)%16
        r[a]=((r[a]<<k)|(r[a]>>(16-k)))&65535
    elif n=='SWAP': r[a],r[b]=r[b],r[a]
    elif n=='MIX': r[a]=(r[a]+(-r[b] if inv else r[b]))&65535
    elif n=='MUL': r[a]=(r[a]*(pow(2*b+1,-1,65536) if inv else 2*b+1))&65535
    else:
        assert not(inv and a==b);r[a]^=r[b]&0xfff0
def ok(M):
    for bf,ins,out in Q:
        r=bf[:]
        for o,a,b in ins: f(M[o],r,a,b)
        if r!=out: return False
    return True
S=[dict(zip(ops,p)) for p in itertools.permutations(names,len(ops))];S=[M for M in S if ok(M)];print(len(S),len(Q))
M,=S;r=E['terminal'];r=json.loads(r) if isinstance(r,str) else r
for o,a,b in reversed(P): f(M[o],r,a,b,True)
w=','.join(map(str,r));print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a14','w').write(w);show(15,w)
