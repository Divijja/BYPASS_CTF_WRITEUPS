from t0 import *
from functools import lru_cache
y=data(4);n=24
def line(cells,runs,total):
    k=len(runs);can=[0]*n
    known=sum(r for r in runs if r);nn=runs.count(None);free=total-known
    @lru_cache(None)
    def f(p,i,u):  # feasible from pos p with run i, u erased cells used
        if i==k:return u==(free if nn else 0) and free>=0 and all(c!=1 for c in cells[p:])
        ok=False
        if p>=n:return False
        if cells[p]!=1 and f(p+1,i,u):can[p]|=1;ok=True
        L=[runs[i]] if runs[i] else range(1,free-u+1)
        for l in L:
            e=p+l
            if e>n or any(cells[j]==0 for j in range(p,e)):continue
            if e<n and cells[e]==1:continue
            nu=u+(0 if runs[i] else l)
            if f(min(e+1,n),i+1,nu):
                ok=True
                for j in range(p,e):can[j]|=2
                if e<n:can[e]|=1
        return ok
    # collect support
    if not f(0,0,0):return None
    # trailing empties
    seen=set()
    def walk(p,i,u):
        if (p,i,u) in seen:return
        seen.add((p,i,u))
        if i==k:
            for j in range(p,n):can[j]|=1
    orig=f
    stack=[(0,0,0)]
    while stack:
        p,i,u=stack.pop()
        if (p,i,u) in seen:continue
        walk(p,i,u)
        if i==k or p>=n:continue
        if cells[p]!=1 and f(p+1,i,u):stack.append((p+1,i,u))
        for l in ([runs[i]] if runs[i] else range(1,free-u+1)):
            e=p+l
            if e>n or any(cells[j]==0 for j in range(p,e)) or (e<n and cells[e]==1):continue
            st=(min(e+1,n),i+1,u+(0 if runs[i] else l))
            if f(*st):stack.append(st)
    return can
lines=[([r*24+c for c in range(n)],x['runs'],x['total']) for r,x in enumerate(y['rows'])]
lines+=[([r*24+c for r in range(n)],x['runs'],x['total']) for c,x in enumerate(y['columns'])]
counts=[]
for q,t in enumerate(y['quadrants']):
    counts.append(([ (r+12*(q//2))*24+c+12*(q%2) for r in range(12) for c in range(12)],t))
counts.append(([i*24+i for i in range(n)],y['diagonals'][0]));counts.append(([i*24+23-i for i in range(n)],y['diagonals'][1]))
dep={}
for li,(cs,_,_) in enumerate(lines):
    for c in cs:dep.setdefault(c,[]).append(li)
def prop(g,q):
    while True:
        while q:
            li=q.pop();cs,runs,tot=lines[li]
            can=line([g[c] for c in cs],tuple(runs),tot)
            if can is None:return False
            for c,m in zip(cs,can):
                if g[c]<0 and m in(1,2):
                    g[c]=m-1;q.update(l for l in dep[c] if l!=li)
                if not m:return False
        for cs,t in counts:
            one=sum(g[c]==1 for c in cs);unk=[c for c in cs if g[c]<0]
            if one>t or one+len(unk)<t:return False
            if unk and (one==t or one+len(unk)==t):
                for c in unk:g[c]=0 if one==t else 1;q.update(dep[c])
        if not q:return True
sols=[]
def bt(g):
    unk=[i for i in range(576) if g[i]<0]
    if not unk:sols.append(g);return True
    best=None
    for c in sorted(unk,key=lambda c:sum(g[j]<0 for l in dep[c] for j in lines[l][0]))[:12]:
        opts=[]
        for v in(0,1):
            h=g[:];h[c]=v
            if prop(h,set(dep[c])):opts.append(h)
        if len(opts)<2:
            return bool(opts) and bt(opts[0])
        score=min(sum(a!=b for a,b in zip(h,g)) for h in opts)
        if best is None or score>best[0]:best=(score,opts)
    return any(bt(h) for h in best[1])
g=[-1]*576
assert prop(g,set(range(48)))
print(g.count(-1));print(bt(g))
a=''.join(map(str,sols[0]))
z=data(4,1);pre={c:b for b,_,c in [tuple(p) for p in z['probes']]} if False else {p[2]:p[1] for p in z['probes']}
b=','.join(str(pre[t]) for t in z['target'])
print(hashlib.sha256(b.encode()).hexdigest()==z['answer_sha256'])
answer(4,[a,b])
