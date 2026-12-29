def powers(D,spec):
    o=D['observations.json'];p={b:c for a,b,c in o['probes']};assert len(p)==43
    inv={v:k for k,v in p.items()}
    a=','.join(str(inv[t]) for t in o['target']);assert H(a)==o['answer_sha256'];return a
SOLVERS['Adjacent Powers']=powers
def mcf(n,edges,need,s=0,t=None):
    t=n-1 if t is None else t
    g=[[] for _ in range(n)];ref={}
    for i,u,v,c,w in edges:
        a=[v,c,w,None];b=[u,0,-w,a];a[3]=b;g[u].append(a);g[v].append(b);ref[i]=(a,c)
    total=0
    while need:
        d=[10**18]*n;d[s]=0;par={}
        for _ in range(n):
            ch=False
            for u in range(n):
                if d[u]<10**18:
                    for e in g[u]:
                        if e[1] and d[u]+e[2]<d[e[0]]: d[e[0]]=d[u]+e[2];par[e[0]]=e;ch=True
            if not ch:break
        assert d[t]<10**18
        f=need;v=t
        while v!=s: e=par[v];f=min(f,e[1]);v=e[3][0]
        v=t
        while v!=s: e=par[v];e[1]-=f;e[3][1]+=f;v=e[3][0]
        need-=f;total+=f*d[t]
    return total,{i:c-a[1] for i,(a,c) in ref.items() if c-a[1]}
def reservoir(D,spec):
    d=D['reservoir.json'];need=[v for k,v in d.items() if k not in('nodes','edges')]
    assert len(need)==1,d.keys()
    c,f=mcf(d['nodes'],d['edges'],need[0])
    return '%d|'%c+','.join('%s:%d'%(k,f[k]) for k in sorted(f))
SOLVERS['Reservoir Relay']=reservoir
