def jobshop(D,spec):
    o=D['job-shop.json'];J=o['jobs'];n=len(J);M=o['machines'];best=[10**9,None];seen={}
    def dfs(p,jr,mr,seq,mk):
        if len(seq)==sum(map(len,J)):
            if mk<best[0]:best[0]=mk;best[1]=seq
            return
        lb=mk
        for j in range(n):lb=max(lb,jr[j]+sum(d for m,d in J[j][p[j]:]))
        for m in range(M):
            rem=[(jr[j],d) for j in range(n) for mm,d in J[j][p[j]:] if mm==m]
            if rem:lb=max(lb,max(mr[m],min(r for r,d in rem))+sum(d for r,d in rem))
        if lb>=best[0]:return
        key=(p,jr,mr)
        if key in seen and seen[key]<=mk:return
        seen[key]=mk
        for j in range(n):
            if p[j]<len(J[j]):
                m,d=J[j][p[j]];e=max(jr[j],mr[m])+d
                dfs(p[:j]+(p[j]+1,)+p[j+1:],jr[:j]+(e,)+jr[j+1:],mr[:m]+(e,)+mr[m+1:],seq+(j,),max(mk,e))
    dfs((0,)*n,(0,)*n,(0,)*M,(),0)
    return '%d|'%best[0]+','.join(map(str,best[1]))
SOLVERS['Factory Interlock']=jobshop
def noncomm(D,spec):
    o=D['observations.json'];p=o['p'];pr=collections.defaultdict(list)
    for c,x,y in o['probes']:pr[c].append((x,y))
    P={}
    for c,l in pr.items():
        ch=collections.Counter(k for x,y in l for k in range(len(x)) if x[k]!=y[k]);i=ch.most_common(1)[0][0];best=(0,)
        for j in range(len(l[0][0])):
            if j==i:continue
            for (x1,y1),(x2,y2) in itertools.combinations(l,2):
                if (x1[j]-x2[j])%p==0:continue
                a=(y1[i]-x1[i]-y2[i]+x2[i])*pow(x1[j]-x2[j],-1,p)%p;b=(y1[i]-x1[i]-a*x1[j])%p
                s=sum(y==x[:i]+[(x[i]+a*x[j]+b)%p]+x[i+1:] for x,y in l)
                if s>best[0]:best=(s,i,j,a,b)
        P[c]=best
    v=list(map(int,o['terminal']))
    for c in reversed(o['program']):
        _,i,j,a,b=P[c];v[i]=(v[i]-a*v[j]-b)%p
    a=','.join(map(str,v));assert H(a)==o['answer_sha256'],[P[c][0] for c in P];return a
SOLVERS['Noncommuting Operations']=noncomm
