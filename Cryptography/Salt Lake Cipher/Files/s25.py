from h import *; from lib import *; from itertools import permutations,product
o=get(25)['observations'];p=o['p'];R=o['rows']
E=[bw([(r[0],r[k]) for r in R],3*k,4,p) for k in (1,2,3)];assert all(E)
def roots(x):
    a,b,c=(peval(e,x,p) for e in E)
    return [t for t in range(p) if (t**3-a*t*t+b*t-c)%p==0]
pts=[0,1,2,3];vals=[roots(x) for x in pts];assert all(len(v)==3 for v in vals),vals
V=[[pow(x,j,p) for j in range(4)] for x in pts]
c0=sorted(vals[0]);S=set()
for perms in product(permutations(range(3)),repeat=3):
    Ps=[solve(V,[c0[s]]+[vals[i+1][perms[i][s]] for i in range(3)],p) for s in range(3)]
    ok=all(sum(peval(q,x,p) for q in Ps)%p==peval(E[0],x,p) and
           (peval(Ps[0],x,p)*peval(Ps[1],x,p)+peval(Ps[0],x,p)*peval(Ps[2],x,p)+peval(Ps[1],x,p)*peval(Ps[2],x,p))%p==peval(E[1],x,p) and
           peval(Ps[0],x,p)*peval(Ps[1],x,p)*peval(Ps[2],x,p)%p==peval(E[2],x,p) for x in range(p))
    if ok: S.add(json.dumps(Ps))
print(len(S));submit(25,json.loads(S.pop()))
