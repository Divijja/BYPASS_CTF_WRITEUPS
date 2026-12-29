def foundry(D,spec):
    d=D['foundry.json'];W,Ht=d['width'],d['height'];holes={tuple(h) for h in d['holes']}
    cells={(x,y) for x in range(W) for y in range(Ht)}-holes
    m=cp_model.CpModel();cov=collections.defaultdict(list);opts={}
    for pid,sh in d['pieces'].items():
        seen=set();l=[]
        for fl in(1,-1):
            for r in range(4):
                p=[(x*fl,y) for x,y in sh]
                for _ in range(r):p=[(-y,x) for x,y in p]
                mx=min(x for x,y in p);my=min(y for x,y in p);p=frozenset((x-mx,y-my) for x,y in p)
                if p in seen:continue
                seen.add(p)
                for dx in range(W):
                    for dy in range(Ht):
                        q={(x+dx,y+dy) for x,y in p}
                        if q<=cells and tuple(d['anchors'][pid]) in q:
                            v=m.NewBoolVar('');l.append((v,q))
                            for c in q:cov[c].append(v)
        m.AddExactlyOne(v for v,q in l);opts[pid]=l
    for c in cells:m.AddExactlyOne(cov[c])
    S=cp_model.CpSolver();assert S.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    out=[]
    for pid in sorted(opts):
        q=next(q for v,q in opts[pid] if S.Value(v))
        out.append(pid+':'+','.join('%d.%d'%c for c in sorted(q,key=lambda c:(c[1],c[0]))))
    return '|'.join(out)
SOLVERS['Polyform Foundry']=foundry
def overlap(D,spec):
    o=D['observations.json']
    for sign in(1,-1):
        S={};ok=True
        for start,r,rec in o['records']:
            for i,v in enumerate(rec):
                # rec is source fragment rotated left by r
                j=(i+sign*r)%16;k=(start+j)%101
                if S.setdefault(k,v)!=v: ok=False
        if ok:
            a=','.join(str(S[i]) for i in o['indices'])
            if H(a)==o['answer_sha256']: return a
    raise Exception('overlap')
SOLVERS['Overlapping Export']=overlap
