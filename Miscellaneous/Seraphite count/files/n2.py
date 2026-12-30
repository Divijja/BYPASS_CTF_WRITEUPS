import json
from functools import lru_cache
exec(open('chain.py').read())
d=json.load(open('note2.json'))['evidence'][0]['json']
N=24
def line(cells,runs,total):
    k=len(runs)
    @lru_cache(None)
    def f(p,i,t):
        # returns (ok,can0,can1) masks for suffix from p
        if i==k:
            if t!=total or any(cells[q]==1 for q in range(p,N)): return None
            return (((1<<N)-1)>>p<<p, 0)
        if p>=N: return None
        z=o=0; ok=False
        if cells[p]!=1:
            r=f(p+1,i,t)
            if r: ok=True; z|=r[0]|1<<p; o|=r[1]
        L=runs[i]
        for l in ([L] if L else range(1,total-t+1)):
            e=p+l
            if e>N or t+l>total: break
            if any(cells[q]==0 for q in range(p,e)): break
            if e<N and cells[e]==1: continue
            r=f(min(e+1,N),i+1,t+l)
            if r:
                ok=True; o|=r[1]|(((1<<l)-1)<<p); z|=r[0]
                if e<N: z|=1<<e
        return (z,o) if ok else None
    return f(0,0,0)
lines=[([(r,c) for c in range(N)],d['rows'][r]) for r in range(N)]+[([(r,c) for r in range(N)],d['columns'][c]) for c in range(N)]
cards=[([(r,c) for r in range(a,a+12) for c in range(b,b+12)],q) for (a,b),q in zip([(0,0),(0,12),(12,0),(12,12)],d['quadrants'])]
cards+=[([(i,i) for i in range(N)],d['diagonals'][0]),([(i,N-1-i) for i in range(N)],d['diagonals'][1])]
def prop(g):
    while True:
        ch=False
        for cs,cl in lines:
            v=tuple(g[r][c] for r,c in cs)
            res=line(v,cl['runs'],cl['total'])
            if not res: return False
            z,o=res
            for i,(r,c) in enumerate(cs):
                if v[i] is None:
                    a=z>>i&1;b=o>>i&1
                    if not a and not b: return False
                    if a!=b: g[r][c]=b;ch=True
        for cs,t in cards:
            v=[g[r][c] for r,c in cs]; one=v.count(1); un=v.count(None)
            if one>t or one+un<t: return False
            if un and (one==t or one+un==t):
                for r,c in cs:
                    if g[r][c] is None:g[r][c]=int(one!=t)
                ch=True
        if not ch: return True
sols=[]
def search(g):
    if len(sols)>1 or not prop(g): return
    while True:
        best=None;forced=False
        for r in range(N):
            for c in range(N):
                if g[r][c] is None:
                    res=[]
                    for v in (0,1):
                        h=[x[:] for x in g];h[r][c]=v
                        res.append(h if prop(h) else None)
                    if not any(res): return
                    if not all(res):
                        g=res[0] or res[1];forced=True;continue
                    s=min(sum(x.count(None) for x in h) for h in res)
                    u=sum(sum(x.count(None) for x in h) for h in res)
                    if best is None or u<best[0]: best=(u,res)
        if not forced: break
    if all(None not in x for x in g): sols.append(g);return
    best=None
    for r in range(N):
        for c in range(N):
            if g[r][c] is None: best=(r,c);break
        if best:break
    for v in (1,0):
        h=[x[:] for x in g];h[best[0]][best[1]]=v;search(h)
search([[None]*N for _ in range(N)])
print('solutions',len(sols))
ans=''.join(str(v) for row in sols[0] for v in row)
json.dump(ans,open('a2.json','w'))
unlock(3,ans)
