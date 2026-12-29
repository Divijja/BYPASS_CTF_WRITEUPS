from ortools.sat.python import cp_model
def addline(m,cells,runs,total):
    # NFA states (run index, filled length, gap flag) -> DFA
    R=len(runs)
    def step(s,b):
        i,l=s   # l>0 inside run i ; l==0 need gap done, ready ; l==-1 just ended run
        out=[]
        if b:
            if l==-1: return out
            if i<R:
                nl=l+1;need=runs[i]
                if need is None:
                    out.append((i,1)); out.append((i+1,-1))
                elif nl<need: out.append((i,nl))
                elif nl==need: out.append((i+1,-1))
        else:
            if l==-1 or l==0: out.append((i,0))
        return out
    start=frozenset([(0,0)]);ids={start:0};q=[start];tr=[]
    while q:
        S=q.pop()
        for b in (0,1):
            T=frozenset(t for s in S for t in step(s,b))
            if not T: continue
            if T not in ids: ids[T]=len(ids);q.append(T)
            tr.append((ids[S],b,ids[T]))
    fin=[i for S,i in ids.items() if any(s[0]==R and s[1]<=0 for s in S)]
    m.AddAutomaton(cells,0,fin,tr)
    m.Add(sum(cells)==total)
def solve_nono(d):
    n=d['size'];m=cp_model.CpModel()
    G=[[m.NewBoolVar(f'{r}_{c}') for c in range(n)] for r in range(n)]
    for r,l in enumerate(d['rows']): addline(m,G[r],l['runs'],l['total'])
    for c,l in enumerate(d['columns']): addline(m,[G[r][c] for r in range(n)],l['runs'],l['total'])
    h=n//2
    for q,v in enumerate(d['quadrants']):
        m.Add(sum(G[r][c] for r in range((q//2)*h,(q//2)*h+h) for c in range((q%2)*h,(q%2)*h+h))==v)
    m.Add(sum(G[i][i] for i in range(n))==d['diagonals'][0]);m.Add(sum(G[i][n-1-i] for i in range(n))==d['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.max_time_in_seconds=300;s.parameters.num_workers=8
    st=s.Solve(m);assert st in (cp_model.OPTIMAL,cp_model.FEASIBLE),st
    return ''.join(str(s.Value(v)) for row in G for v in row)
