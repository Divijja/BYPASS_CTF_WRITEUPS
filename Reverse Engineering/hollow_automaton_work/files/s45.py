def seating(D,spec):
    o=D['seating.json'];names=o['names'];n=len(names)
    m=cp_model.CpModel();P={x:m.NewIntVar(0,n-1,x) for x in names};m.AddAllDifferent(list(P.values()))
    for c in o['constraints']:
        d=m.NewIntVar(0,n-1,'');m.AddAbsEquality(d,P[c['a']]-P[c['b']]);k=c['kind'];v=c['value']
        if k=='distance':m.Add(d==v)
        elif k=='before':m.Add(P[c['a']]<P[c['b']])
        elif k=='gap':m.Add(d>=v)
        else:
            q=m.NewIntVar(0,n,'');m.Add(d==2*q+v)
    res=[]
    class C(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(s):
            res.append(','.join(sorted(names,key=lambda x:s.Value(P[x]))))
            if len(res)>1:s.StopSearch()
    S=cp_model.CpSolver();S.parameters.enumerate_all_solutions=True;S.Solve(m,C())
    assert len(set(res))==1,res;return res[0]
SOLVERS['Fragmented Seating']=seating
def dispatch(D,spec):
    o=D['schedule.json'];J=o['jobs'];crews=o['crews'];fees=o['fees'];it=o['initial_travel'];tt=o['transfer_time'];tf=o['transfer_fee'];tc=o['travel_charge']
    n=len(J);opts=[]
    for c,cr in enumerate(crews):
        l=[]
        for a,b in itertools.permutations(range(n),2):
            if fees[c][a] is None or fees[c][b] is None or tt[a][b] is None or tf[a][b] is None or it[c][a] is None:continue
            s1=max(J[a]['earliest'],cr['ready']+it[c][a]);f1=s1+J[a]['duration'];s2=max(J[b]['earliest'],f1+tt[a][b]);f2=s2+J[b]['duration']
            if f1>J[a]['latest_finish'] or f2>J[b]['latest_finish']:continue
            use=[]
            if J[a]['equipment']:use+=range(s1,f1)
            if J[b]['equipment']:use+=range(s2,f2)
            l.append((J[a]['id'],J[b]['id'],a,b,fees[c][a]+fees[c][b]+tf[a][b]+it[c][a]*tc,use))
        opts.append(sorted(l))
    def solve(fix):
        m=cp_model.CpModel();x=[[m.NewBoolVar('') for _ in l] for l in opts];job=collections.defaultdict(list);tm=collections.defaultdict(list)
        for c,l in enumerate(opts):
            m.AddExactlyOne(x[c])
            for v,q in zip(x[c],l):
                job[q[2]].append(v);job[q[3]].append(v)
                for t in q[5]:tm[t].append(v)
        for j in range(n):m.AddExactlyOne(job[j])
        for l in tm.values():m.AddAtMostOne(l)
        for c,k in fix.items():m.Add(x[c][k]==1)
        obj=sum(q[4]*v for c,l in enumerate(opts) for v,q in zip(x[c],l));m.Minimize(obj)
        S=cp_model.CpSolver();S.parameters.num_workers=8
        if S.Solve(m)!=cp_model.OPTIMAL:return None
        return int(S.ObjectiveValue()),[next(k for k,v in enumerate(x[c]) if S.Value(v)) for c in range(len(opts))]
    best,sol=solve({});fix={}
    for c in range(len(crews)):
        for k in range(sol[c]):
            r=solve({**fix,c:k})
            if r and r[0]==best:sol=r[1];break
        fix[c]=sol[c]
    return '|'.join('%s:%s>%s'%(crews[c]['id'],opts[c][sol[c]][0],opts[c][sol[c]][1]) for c in range(len(crews)))+'|%d'%best
SOLVERS['Red Dispatch: Shared Rig']=dispatch
