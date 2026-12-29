import zlib,base64,io
def causal(D,spec):
    d=D['chronology.json'];ev=d['events'];m=cp_model.CpModel()
    P={e:m.NewIntVar(0,len(ev)-1,e) for e in ev};m.AddAllDifferent(list(P.values()))
    for a,b in d['precedence']:m.Add(P[a]<P[b])
    for g in d['groups']:
        mem=sorted(g['members'])
        m.Add(sum(P[e] for e in mem)==g['slot_sum']);m.Add(sum((i+1)*P[e] for i,e in enumerate(mem))==g['weighted'])
    res=[]
    class C(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(s):
            a=','.join(sorted(ev,key=lambda e:s.Value(P[e])))
            if zlib.crc32(a.encode())==d['order_crc32']: res.append(a);s.StopSearch()
    S=cp_model.CpSolver();S.parameters.enumerate_all_solutions=True;S.Solve(m,C())
    return res[0]
SOLVERS['Causal Order']=causal
def mosaic(D,spec):
    card=D['mural-card.json'];N=card['size'];T={}
    for k,v in D.items():
        if k.endswith('.ppm'):
            raw=base64.b64decode(v['base64']);head=raw.split(b'\n',3);assert head[0]==b'P6'
            w,h=map(int,head[1].split());px=head[3]
            G=[[tuple(px[(y*w+x)*3:(y*w+x)*3+3]) for x in range(w)] for y in range(h)]
            e=[[G[0][i] for i in range(1,w-1)],[G[i][w-1] for i in range(1,h-1)],[G[h-1][i] for i in range(w-2,0,-1)],[G[i][0] for i in range(h-2,0,-1)]]
            T[k.split('/')[-1][:-4]]=e
    ids=sorted(T);assert len(ids)==N*N
    # rotation k clockwise: original side j moves to side j+k
    E=[[T[i][(side-r)%4] for side in range(4)] for i in ids for r in range(4)]
    dark=[[all(max(p)<=6 for p in e) for e in s] for s in E]
    th=card['threshold'];S_=len(E)
    fits=lambda a,sa,b,sb: a//4!=b//4 and not dark[a][sa] and not dark[b][sb] and sum(abs(x-y) for p,q in zip(E[a][sa],E[b][sb][::-1]) for x,y in zip(p,q))<=th
    H_=[(a,b) for a in range(S_) for b in range(S_) if fits(a,1,b,3)]
    V_=[(a,b) for a in range(S_) for b in range(S_) if fits(a,2,b,0)]
    m=cp_model.CpModel();X=[];Tv=[]
    for c in range(N*N):
        y,x=divmod(c,N);out=[y==0,x==N-1,y==N-1,x==0]
        dom=[s for s in range(S_) if dark[s]==out]
        if c==0: dom=[s for s in dom if ids[s//4]==card['anchor']]
        v=m.NewIntVarFromDomain(cp_model.Domain.FromValues(dom),'');X.append(v)
        t=m.NewIntVar(0,N*N-1,'');m.AddDivisionEquality(t,v,4);Tv.append(t)
    m.AddAllDifferent(Tv)
    for c in range(N*N):
        y,x=divmod(c,N)
        if x<N-1:m.AddAllowedAssignments([X[c],X[c+1]],H_)
        if y<N-1:m.AddAllowedAssignments([X[c],X[c+N]],V_)
    S=cp_model.CpSolver();S.parameters.num_workers=8
    assert S.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ','.join('%s:%d'%(ids[S.Value(v)//4],S.Value(v)%4) for v in X)
SOLVERS['Mosaic of Salt: Damaged Tesserae']=mosaic
