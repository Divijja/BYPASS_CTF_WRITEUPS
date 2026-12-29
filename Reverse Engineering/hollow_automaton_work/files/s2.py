from ortools.sat.python import cp_model
def nono(D,spec):
    d=D['damaged-clues.json'];N=d['size']
    def pats(line):
        runs,total=line['runs'],line['total'];k=len(runs);known=sum(r for r in runs if r);nul=runs.count(None)
        def comps():
            if not nul: yield runs;return
            def rec(i,rem,left):
                if i==k: yield [];return
                if runs[i] is not None:
                    for t in rec(i+1,rem,left): yield [runs[i]]+t
                else:
                    for v in range(1,rem-(left-1)+1):
                        if left==1 and v!=rem: continue
                        for t in rec(i+1,rem-v,left-1): yield [v]+t
            yield from rec(0,total-known,nul)
        out=[]
        for r in comps():
            assert sum(r)==total
            def place(i,pos,cur):
                if i==len(r): out.append(cur+[0]*(N-pos));return
                rest=sum(r[i:])+len(r)-i-1
                for s in range(pos,N-rest+1):
                    row=cur+[0]*(s-pos)+[1]*r[i]
                    if i<len(r)-1: place(i+1,s+r[i]+1,row+[0])
                    else: place(i+1,s+r[i],row)
            place(0,0,[])
        return out
    m=cp_model.CpModel();x=[[m.NewBoolVar('') for c in range(N)] for r in range(N)]
    for i,l in enumerate(d['rows']):m.AddAllowedAssignments(x[i],pats(l))
    for j,l in enumerate(d['columns']):m.AddAllowedAssignments([x[i][j] for i in range(N)],pats(l))
    h=N//2
    for q,(a,b) in zip(d['quadrants'],[(0,0),(0,h),(h,0),(h,h)]):
        m.Add(sum(x[a+i][b+j] for i in range(h) for j in range(h))==q)
    m.Add(sum(x[i][i] for i in range(N))==d['diagonals'][0]);m.Add(sum(x[i][N-1-i] for i in range(N))==d['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.num_workers=8
    assert s.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(s.Value(v)) for r in x for v in r)
SOLVERS['Ivory Mosaic: Missing Runs']=nono
