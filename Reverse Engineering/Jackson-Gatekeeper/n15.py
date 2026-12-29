from lib import *
E=load(15,open('a14').read())['observations.json'];Q=E['probes'];P=E['program'];ops=sorted({i[0] for i in P})
def f(m,r,a,b,c,inv=False):
    if r[b]%m<r[c]%m: r[a]=(r[a]+(-r[b] if inv else r[b]))&255
    else: r[a]^=r[c]
def ok(M):
    for bf,ins,out in Q:
        r=bf[:]
        for o,a,b,c in ins: f(M[o],r,a,b,c)
        if r!=out: return False
    return True
S=[dict(zip(ops,p)) for p in itertools.permutations([3,5,7,11]) ];S=[M for M in S if ok(M)];print(len(S))
M,=S;r=E['terminal'];r=json.loads(r) if isinstance(r,str) else r
for o,a,b,c in reversed(P): f(M[o],r,a,b,c,True)
w=bytes(r).hex();print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a15','w').write(w);show(16,w)
