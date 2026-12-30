from t0 import *
import itertools
y=data(3,1)
ops=sorted({i[0] for p in y['probes'] for i in p[1]}|{i[0] for i in y['program']});print(ops)
def run(r,prog,m,inv=False):
    r=list(r)
    for o,a,b,c in (prog[::-1] if inv else prog):
        if r[b]%m[o]<r[c]%m[o]:r[a]=(r[a]+(-r[b] if inv else r[b]))&255
        else:r[a]^=r[c]
    return r
S=[dict(zip(ops,p)) for p in itertools.product([3,5,7,11],repeat=len(ops))]
S=[m for m in S if all(run(i,p,m)==o for i,p,o in y['probes'])]
print(len(S))
res={bytes(run(y['terminal'],y['program'],m,True)).hex() for m in S}
res=[h for h in res if hashlib.sha256(h.encode()).hexdigest()==y['answer_sha256'] or hashlib.sha256(bytes.fromhex(h)).hexdigest()==y['answer_sha256']]
print(res)
answer(3,[open('ans3a').read(),res[0]])
