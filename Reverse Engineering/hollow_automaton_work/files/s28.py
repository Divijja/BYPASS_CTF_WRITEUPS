def mixed(D,spec):
    o=D['observations.json'];B=o['bases']
    def dig(n):
        r=[]
        for b in B:r.append(n%b);n//=b
        return r
    ds=[(dig(n),e) for n,e in o['probes']]
    perm=[[i for i in range(len(B)) if all(d[i]==e[k] for d,e in ds)] for k in range(len(B))]
    assert all(len(c)==1 for c in perm),perm
    d=[0]*len(B)
    for k,c in enumerate(perm):d[c[0]]=o['target'][k]
    n=0;m=1
    for v,b in zip(d,B):n+=v*m;m*=b
    assert H(str(n))==o['answer_sha256'];return str(n)
SOLVERS['Mixed Radix']=mixed
def itin(D,spec):
    o=D['itinerary.json'];C=o['costs'];n=len(C);pre=[0]*n
    for a,b in o['precedence']:pre[b]|=1<<a
    end=n-1
    from functools import lru_cache
    @lru_cache(None)
    def f(u,m):
        if m==(1<<n)-1:return (0,(u,)) if u==end else (10**9,())
        best=(10**9,())
        for v in range(n):
            if not m>>v&1 and C[u][v] is not None and pre[v]&m==pre[v] and (v!=end or m|1<<v==(1<<n)-1):
                c,path=f(v,m|1<<v)
                if path:best=min(best,(c+C[u][v],(u,)+path))
        return best
    assert not pre[0]
    c,path=f(0,1);return '%d|'%c+','.join(map(str,path))
SOLVERS['Single-Pass Itinerary']=itin
