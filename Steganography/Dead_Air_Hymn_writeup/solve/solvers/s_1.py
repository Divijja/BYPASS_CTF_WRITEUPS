import random,itertools
def polyform(j):
    d=j['observations'][0]['json']
    W,H=d['width'],d['height'];holes={tuple(h) for h in d['holes']}
    cells={(x,y) for x in range(W) for y in range(H)}-holes
    rows={}
    for pid,sh in d['pieces'].items():
        an=tuple(d['anchors'][pid]) if pid in d.get('anchors',{}) else None
        seen=set()
        for sw in (0,1):
          for sx in (1,-1):
            for sy in (1,-1):
              t=[((y if sw else x)*sx,(x if sw else y)*sy) for x,y in sh]
              mx=min(a for a,b in t);my=min(b for a,b in t)
              t=frozenset((a-mx,b-my) for a,b in t)
              for dx in range(W):
                for dy in range(H):
                    c=frozenset((a+dx,b+dy) for a,b in t)
                    if c<=cells and (an is None or an in c) and c not in seen:
                        seen.add(c);rows[(pid,c)]=[pid,*c]
    assert sum(len(s) for s in d['pieces'].values())==len(cells)
    cols={}
    for r,cs in rows.items():
        for c in cs: cols.setdefault(c,set()).add(r)
    for c in list(cells)+list(d['pieces']): cols.setdefault(c,set())
    sols=[]
    def solve(sol):
        if len(sols)>1: return
        if not cols: sols.append(list(sol));return
        c=min(cols,key=lambda c:len(cols[c]))
        for r in list(cols[c]):
            removed=[]
            for jj in rows[r]:
                for i in cols[jj]:
                    for k in rows[i]:
                        if k!=jj: cols[k].remove(i)
                removed.append((jj,cols.pop(jj)))
            sol.append(r);solve(sol);sol.pop()
            for jj,s in reversed(removed):
                cols[jj]=s
                for i in s:
                    for k in rows[i]:
                        if k!=jj: cols[k].add(i)
    solve([])
    assert len(sols)==1,len(sols)
    return '|'.join(pid+':'+','.join(f'{x}.{y}' for x,y in sorted(c,key=lambda p:(p[1],p[0]))) for pid,c in sorted(sols[0],key=lambda r:r[0]))
def solve_int(A,b):
    from fractions import Fraction
    n=len(A[0]);M=[[Fraction(v) for v in r]+[Fraction(c)] for r,c in zip(A,b)]
    for c in range(n):
        p=next((r for r in range(c,n) if M[r][c]),None)
        if p is None: return None
        M[c],M[p]=M[p],M[c]
        for r in range(n):
            if r!=c and M[r][c]:
                f=M[r][c]/M[c][c];M[r]=[a-f*v for a,v in zip(M[r],M[c])]
    s=[M[i][n]/M[i][i] for i in range(n)]
    return [int(v) for v in s] if all(v.denominator==1 for v in s) else None
def ghost(j):
    import numpy as np
    d=j['observations'][0]['json'];rows=d['rows'];nf=d['features'];B=d['bound'];need=len(rows)-d['corrupt_rows']
    X=np.array([r['features'] for r in rows],float);y=np.array([r['output'] for r in rows],float)
    pairs=list(itertools.combinations(range(nf),2))
    Ms=[np.column_stack([np.ones(len(y)),X,X[:,a]*X[:,b]]) for a,b in pairs]
    rng=np.random.default_rng(1)
    while True:
        idx=np.array([rng.choice(len(y),nf+2,replace=False) for _ in range(500)])
        for (a,b),M in zip(pairs,Ms):
            A=M[idx];ok=abs(np.linalg.det(A))>0.5
            if not ok.any(): continue
            s=np.linalg.solve(A[ok],y[idx][ok][...,None])[...,0]
            r=np.round(s)
            good=(np.abs(s-r).max(1)<1e-6)&(np.abs(r).max(1)<=B)
            for c in r[good]:
                bad=np.abs(M@c-y)>0.5
                if bad.sum()==d['corrupt_rows'] and c[-1]!=0:
                    c=[int(v) for v in c]
                    return f"{a},{b}|{','.join(map(str,c))}|{','.join(sorted(rows[i]['id'] for i in np.nonzero(bad)[0]))}"
SOLVERS={'Polyform Foundry':polyform,'Interaction Ghost':ghost}
