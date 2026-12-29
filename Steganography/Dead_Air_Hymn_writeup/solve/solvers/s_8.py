import ast
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def expo(j):
    d=j['observations'][0]['json'];p=int(d['p']);es=[]
    for b,v in L(d['calibration']):
        e=next(e for e in range(1,65536,2) if pow(b,e,p)==v);es.append(e)
    return ''.join(chr(pow(t,pow(es[i%8],-1,p-1),p)) for i,t in enumerate(L(d['target'])))
def spectrum(j):
    d=j['observations'][0]['json'];C=L(d['costs']);E=L(d['edges']);n=len(C)
    adj=[set() for _ in range(n)]
    for a,b in E: adj[a].add(b);adj[b].add(a)
    mn=[min(c) for c in C];suf=[sum(mn[i:]) for i in range(n+1)]
    best=[10**9,None];col=[None]*n
    def rec(i,c,dom):
        if i==n:
            if c<best[0]: best[0]=c;best[1]=col[:]
            return
        lb=c
        for k in range(i,n):
            if not dom[k]: return
            lb+=min(C[k][x] for x in dom[k])
        if lb>=best[0]: return
        for x in sorted(dom[i]):
            col[i]=x;nd=dom[:]
            for v in adj[i]:
                if v>i: nd[v]=nd[v]-{x}
            rec(i+1,c+C[i][x],nd)
    rec(0,0,[{0,1,2,3}]*n)
    return f"{best[0]}|{''.join(map(str,best[1]))}"
SOLVERS={'Exponent Ledger':expo,'Interference Spectrum':spectrum}
