def cages(D,spec):
    o=D['cages.json'];N=8;m=cp_model.CpModel();x=[m.NewIntVar(1,8,'') for _ in range(64)]
    for i in range(8):m.AddAllDifferent(x[8*i:8*i+8]);m.AddAllDifferent(x[i::8])
    for c in o['cages']:m.Add(sum(x[i] for i in c['cells'])==c['sum'])
    g=o['givens']
    for q in (g.items() if isinstance(g,dict) else g):
        if isinstance(q,dict):i,v=q.get('cell',q.get('index')),q.get('digit',q.get('value'))
        else:i,v=q
        m.Add(x[int(i)]==int(v))
    S=cp_model.CpSolver();assert S.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(S.Value(v)) for v in x)
SOLVERS['Cipher Cages']=cages
def spectrum(D,spec):
    o=D['spectrum-graph.json'];C=o['costs'];n=len(C);E=o['edges']
    def solve(fix):
        m=cp_model.CpModel();x=[[m.NewBoolVar('') for _ in range(4)] for _ in range(n)]
        for v in x:m.AddExactlyOne(v)
        for a,b in E:
            for c in range(4):m.AddBoolOr([x[a][c].Not(),x[b][c].Not()])
        for i,c in fix.items():m.Add(x[i][c]==1)
        m.Minimize(sum(C[i][c]*x[i][c] for i in range(n) for c in range(4)))
        S=cp_model.CpSolver();S.parameters.num_workers=8
        if S.Solve(m)!=cp_model.OPTIMAL:return None
        return int(S.ObjectiveValue())
    best=solve({});fix={}
    for i in range(n):
        fix[i]=next(c for c in range(4) if solve({**fix,i:c})==best)
    return '%d|'%best+''.join(str(fix[i]) for i in range(n))
SOLVERS['Interference Spectrum']=spectrum
