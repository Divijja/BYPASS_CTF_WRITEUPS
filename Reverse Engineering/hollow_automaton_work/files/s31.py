def budgets(D,spec):
    o=D['budgets.json'];it=sorted(o['items'],key=lambda i:i['id']);B=o['budgets']
    def solve(fix):
        m=cp_model.CpModel();x=[m.NewBoolVar('') for _ in it]
        for k in range(3):m.Add(sum(i['costs'][k]*v for i,v in zip(it,x))<=B[k])
        for j,b in fix.items():m.Add(x[j]==b)
        m.Maximize(sum(i['value']*v for i,v in zip(it,x)))
        S=cp_model.CpSolver();S.parameters.num_workers=8
        if S.Solve(m)!=cp_model.OPTIMAL:return None
        return int(S.ObjectiveValue()),[S.Value(v) for v in x]
    best=solve({})[0];fix={}
    for j in range(len(it)):
        r=solve({**fix,j:1});fix[j]=1 if r and r[0]==best else 0
    return '%d|'%best+','.join(i['id'] for j,i in enumerate(it) if fix[j])
SOLVERS['Threefold Budget']=budgets
def fracture(D,spec):
    o=D['polygon.json'];n=o['vertices'];C=o['diagonal_cost'];T={(i,i+1):(0,()) for i in range(n-1)}
    for l in range(2,n):
        for i in range(n-l):
            j=i+l;best=None
            for k in range(i+1,j):
                c=T[i,k][0]+T[k,j][0];add=[]
                for a,b in((i,k),(k,j)):
                    if b-a>1:c+=C[a][b];add.append((a,b))
                if best is None or c<=best[0]:
                    v=(c,tuple(sorted(T[i,k][1]+T[k,j][1]+tuple(add))))
                    if best is None or v<best:best=v
            T[i,j]=best
    c,d=T[0,n-1];assert len(d)==n-3
    return '%d|'%c+','.join('%d-%d'%x for x in d)
SOLVERS['Fracture Plane']=fracture
