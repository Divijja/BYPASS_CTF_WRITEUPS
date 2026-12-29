@solver("Rooted stores")
def rooted(D):
    P,c,v,B=D["parent"],D["cost"],D["value"],D["budget"]
    n=len(P);ch=[[] for _ in P]
    for i,p in enumerate(P):
        if p is not None: ch[p].append(i)
    def f(u):
        t={c[u]:v[u]}
        for k in ch[u]:
            s=f(k);nt=dict(t)
            for a,x in t.items():
                for b,y in s.items():
                    if a+b<=B and x+y>nt.get(a+b,-1): nt[a+b]=x+y
            t=nt
        return {a:x for a,x in t.items() if a<=B}
    t=f(P.index(None));best=max(t.values(),default=0)
    return [best,min((a for a in t if t[a]==best),default=0)]
import heapq
@solver("Fuel voucher")
def fuel(D):
    T=D["tank"];st={int(k):v for k,v in D["stations"].items()};g={}
    for a,b,m,f in D["edges"]: g.setdefault(a,[]).append((b,m,f))
    h=[(0,-T,0,0)];seen=set()
    while h:
        t,nf,u,used=heapq.heappop(h);f=-nf
        if u==12: return [t,f]
        if (u,f,used) in seen: continue
        seen.add((u,f,used))
        if u in st:
            if f<T: heapq.heappush(h,(t+st[u],-(f+1),u,used))
            if not used: heapq.heappush(h,(t+1,-T,u,1))
        for b,m,c in g.get(u,[]):
            if c<=f: heapq.heappush(h,(t+m,-(f-c),b,used))
@solver("Departures")
def departures(D):
    g={}
    for a,b,d_,ph,pe in D["edges"]: g.setdefault(a,[]).append((b,d_,ph,pe))
    h=[(31,0,0)];seen=set()
    while h:
        t,used,u=heapq.heappop(h)
        if u==14: return [t,used]
        if (u,used) in seen: continue
        seen.add((u,used))
        for b,d_,ph,pe in g.get(u,[]):
            heapq.heappush(h,(t+(ph-t)%pe+d_,used,b))
            if not used: heapq.heappush(h,(t+d_,1,b))
@solver("Alternating checkpoints")
def alt(D):
    bit={r:1<<i for i,r in enumerate(D["required"])};full=(1<<len(bit))-1;g={}
    for a,b,c,col in D["edges"]: g.setdefault(a,[]).append((b,c,col))
    h=[(0,0,bit.get(0,0),-1)];seen=set()
    while h:
        c,u,m,l=heapq.heappop(h)
        if u==17 and m==full: return c
        if (u,m,l) in seen: continue
        seen.add((u,m,l))
        for b,w,col in g.get(u,[]):
            if col!=l: heapq.heappush(h,(c+w,b,m|bit.get(b,0),col))
@solver("Packing-list corrections")
def packing(D):
    A,B=D["A"],D["B"];n,m=len(A),len(B);T={}
    for i in range(n+1):
        for j in range(m+1):
            if i==0 and j==0: T[0,0]=(0,1); continue
            o=[]
            def add(a,b,w):
                if a>=0 and b>=0: o.append((T[a,b][0]+w,T[a,b][1]))
            add(i-1,j,3);add(i,j-1,3);add(i-2,j,5);add(i,j-2,5)
            if i and j: add(i-1,j-1,0 if A[i-1]==B[j-1] else 4)
            if i>1 and j>1 and A[i-2]!=A[i-1] and A[i-2]==B[j-1] and A[i-1]==B[j-2]: add(i-2,j-2,2)
            b=min(x[0] for x in o);T[i,j]=(b,sum(x[1] for x in o if x[0]==b)%MOD)
    return list(T[n,m])
@solver("Weekly supply inventory")
def inv(D):
    cap=D["capacity"];dem=D["demand"];n=len(dem)
    nxt={0:(0,())}
    for t in range(n-1,-1,-1):
        cur={}
        for s in range(cap+1):
            o=[]
            for q in range(D["limit"][t]+1):
                pre=s+q;e=pre-dem[t]
                if pre<=cap and e>=0 and e in nxt:
                    o.append((q*D["unit_price"][t]+(D["setup"][t] if q else 0)+D["holding"][t]*e+nxt[e][0],(q,)+nxt[e][1]))
            if o: cur[s]=min(o)
        nxt=cur
    return [nxt[0][0],list(nxt[0][1])]
import itertools
@solver("Marked bridge repair")
def mst(D):
    E=D["edges"];nodes={x for e in E for x in e[:2]};best=None
    for c in itertools.combinations(range(len(E)),len(nodes)-1):
        if sum(E[i][3] for i in c)!=D["red_required"]: continue
        p={x:x for x in nodes}
        def f(x):
            while p[x]!=x: x=p[x]
            return x
        for i in c:
            a,b=f(E[i][0]),f(E[i][1])
            if a==b: break
            p[a]=b
        else:
            v=(sum(E[i][2] for i in c),list(c))
            if best is None or v<best: best=v
    return list(best)
@solver("Crew assignment")
def crew(D):
    S_,G,J=D["scores"],D["crew_group"],D["job_type"];n=len(S_);m=len(S_[0])
    @lru_cache(None)
    def f(i,mask,k):
        if i==n: return (0,()) if k==D["quota"] else None
        best=None
        for j in range(m):
            if mask>>j&1 or S_[i][j] is None: continue
            r=f(i+1,mask|1<<j,k+(G[i]==J[j]))
            if r is None: continue
            v=(-(S_[i][j]+(-r[0])),(j,)+r[1])
            if best is None or v<best: best=v
        return best
    r=f(0,0,0)
    return [-r[0],list(r[1])]
@solver("Crate order")
def crate(D):
    P,W=D["position_cost"],D["penalty"];s=tuple(D["initial"]);goal=tuple(sorted(s))
    h=[(0,(),s)];seen=set()
    while h:
        c,seq,a=heapq.heappop(h)
        if a==goal: return [c,list(seq)]
        if a in seen: continue
        seen.add(a)
        for i in range(len(a)-1):
            b=list(a);b[i],b[i+1]=b[i+1],b[i]
            heapq.heappush(h,(c+P[i]+W[a[i]][a[i+1]],seq+(i,),tuple(b)))
@solver("Quarantine camps")
def camps(D):
    g=D["grid"];W=len(g[0])
    T={0:(0,1)}
    for row in g:
        new={}
        for m in range(1<<W):
            if m&(m<<1) or any(m>>i&1 and row[i] is None for i in range(W)): continue
            v=sum(row[i] for i in range(W) if m>>i&1)
            for pm,(s,c) in T.items():
                if pm&m: continue
                o=new.get(m)
                if o is None or s+v>o[0]: new[m]=(s+v,c)
                elif s+v==o[0]: new[m]=(o[0],o[1]+c)
        T=new
    b=max(s for s,c in T.values())
    return [b,sum(c for s,c in T.values() if s==b)%MOD]
@solver("Secure perimeter")
def perim(D):
    best=None
    for c in itertools.combinations(range(16),8):
        s=set(c)
        if not set(D["side_a"])<=s or s&set(D["side_b"]): continue
        v=(sum(w for a,b,w in D["edges"] if (a in s)!=(b in s)),c)
        if best is None or v<best: best=v
    return [best[0],list(best[1])]
@solver("Inventory ledger")
def ledger(D):
    x=list(D["initial"]);out=[]
    for o in D["operations"]:
        if o[0]=="affine":
            _,l,r,a,b=o
            for i in range(l,r): x[i]=(a*x[i]+b)%MOD
        else:
            _,l,r=o;out.append([sum(x[l:r])%MOD,sum(v*v for v in x[l:r])%MOD])
    return out
@solver("Repair crews")
def repair(D):
    tot=0
    for c,cd in enumerate(D["cooldown"]):
        J=sorted([j for j in D["jobs"] if j[3]==c],key=lambda j:j[1]);best=[]
        for i,j in enumerate(J):
            best.append(j[2]+max([best[k] for k in range(i) if J[k][1]+cd<=j[0]],default=0))
        tot+=max(best,default=0)
    return tot
@solver("Sparse route alignment")
def sparse(D):
    A,B,M=D["A"],D["B"],D["matrix"];n,m=len(A),len(B);NEG=-10**9
    F=[[[0]*(m+3) for _ in range(n+3)]]
    for k in range(1,10):
        T=[[NEG]*(m+3) for _ in range(n+3)]
        for i in range(n-1,-1,-1):
            for j in range(m-1,-1,-1):
                T[i][j]=max(T[i+1][j],T[i][j+1],M[A[i]][B[j]]+F[k-1][i+2][j+2])
        F.append(T)
    i=j=0;out=[]
    for k in range(9,0,-1):
        t=F[k][i][j]
        x,y=next((x,y) for x in range(i,n) for y in range(j,m) if M[A[x]][B[y]]+F[k-1][x+2][y+2]==t)
        out.append([x,y]);i,j=x+2,y+2
    return [F[9][0][0],out]
@solver("Dormant emergency register")
def dormant(D):
    p=D["p"];n=len(D["b"])
    M=[r+[b] for r,b in zip(D["A"],D["b"])]+[[0]*n+[1]]
    v=D["initial"]+[1];e=D["steps"]
    while e:
        if e&1: v=[sum(a*b for a,b in zip(r,v))%p for r in M]
        M=[[sum(a*b for a,b in zip(r,c))%p for c in zip(*M)] for r in M];e>>=1
    return v[:n]
@solver("Alternating departures")
def altdep(D):
    C=D["classes"];n=len(C);pre=[0]*n
    for u,v in D["precedence"]: pre[v]|=1<<u
    @lru_cache(None)
    def f(m,l):
        if m==(1<<n)-1: return 1
        return sum(f(m|1<<i,C[i]) for i in range(n) if not m>>i&1 and pre[i]&m==pre[i] and C[i]!=l)%MOD
    return f(0,-1)
@solver("Convoy grouping")
def convoy(D):
    w,t=D["weights"],D["types"];n=len(w)
    @lru_cache(None)
    def f(i,k):
        if k==0: return (0,()) if i==n else None
        best=None
        for j in range(i+1,n+1):
            r=f(j,k-1)
            if r is None: continue
            v=(max(sum(w[i:j])+4*len(set(t[i:j]))+max(w[i:j]),r[0]),(j,)+r[1])
            if best is None or v<best: best=v
        return best
    r=f(0,D["groups"])
    return [r[0],list(r[1])]
@solver("Convoy grouping")
def convoy(D):
    w,t=D["weights"],D["types"];n=len(w);K=D["groups"]
    c=lambda i,j:sum(w[i:j])+4*len(set(t[i:j]))+max(w[i:j])
    @lru_cache(None)
    def f(i,k):
        if k==0: return 0 if i==n else 10**9
        return min([max(c(i,j),f(j,k-1)) for j in range(i+1,n+1)],default=10**9)
    lim=f(0,K);i=0;ends=[]
    for k in range(K,0,-1):
        i=next(j for j in range(i+1,n+1) if c(i,j)<=lim and f(j,k-1)<=lim);ends.append(i)
    return [lim,ends]
@solver("Fifteen-day watch")
def watch(D):
    I=D["intervals"];best=None
    for c in itertools.combinations(range(len(I)),5):
        cov=set()
        for i in c: cov.update(range(I[i][0],I[i][1]))
        if set(range(15))<=cov:
            v=(sum(I[i][2] for i in c),c)
            if best is None or v<best: best=v
    return [best[0],list(best[1])]
@solver("Tree message registers")
def treeq(D):
    P=D["parent"];v=list(D["values"]);out=[]
    def up(u):
        r=[]
        while u!=-1: r.append(u);u=P[u]
        return r
    for o in D["operations"]:
        if o[0]=="set": v[o[1]]=o[2]
        else:
            a,b=up(o[1]),up(o[2]);l=next(x for x in a if x in b)
            path=a[:a.index(l)+1]+b[:b.index(l)]
            out.append([sum(v[x] for x in path),max(v[x] for x in path)])
    return out
@solver("Shelter approach")
def shelter(D):
    g=D["grid"];R,C=len(g),len(g[0]);K=D["turns"]
    @lru_cache(None)
    def f(r,c,d,k):
        if (r,c)==(R-1,C-1): return (g[r][c],1) if k==K else None
        o=[]
        for nd,(x,y) in enumerate(((r+1,c),(r,c+1))):
            nk=k+(d>=0 and nd!=d)
            if x<R and y<C and g[x][y] is not None and nk<=K:
                s=f(x,y,nd,nk)
                if s: o.append(s)
        if not o: return None
        b=max(s for s,_ in o)
        return (b+g[r][c],sum(n for s,n in o if s==b)%MOD)
    return list(f(0,0,-1,0))
@solver("Resource allocations")
def alloc(D):
    ch=D["choices"]
    @lru_cache(None)
    def f(i,m,s):
        if i==len(ch): return (0,())
        best=None
        for k,(a,b,v) in enumerate(ch[i]):
            if a<=m and b<=s:
                r=f(i+1,m-a,s-b);x=(-(v-r[0]),(k,)+r[1])
                if best is None or x<best: best=x
        return best
    r=f(0,D["material_budget"],D["staff_budget"])
    return [-r[0],list(r[1])]
@solver("Supply game")
def game(D):
    N=max(map(max,D["games"]));G=[0]*(N+1)
    def opts(n):
        return [G[n-k] for k in (1,4,7) if n>=k]+[G[a]^G[n-1-a] for a in range(1,n-1)]
    for n in range(1,N+1):
        s=set(opts(n));g=0
        while g in s: g+=1
        G[n]=g
    out=[]
    for h in D["games"]:
        x=0
        for n in h: x^=G[n]
        out.append([x,sum(1 for n in h for o in opts(n) if x^G[n]^o==0)])
    return out
@solver("Circular delivery manifest")
def circ(D):
    W=D["weights"];n=len(W);K=D["groups"];best=None
    for s in range(n):
        w=W[s:]+W[:s]
        @lru_cache(None)
        def f(i,k):
            if k==0: return (0,()) if i==n else None
            o=[]
            for j in range(i+1,n+1):
                r=f(j,k-1)
                if r: o.append(((sum(w[i:j])-30)**2+4*(max(w[i:j])-min(w[i:j]))+r[0],(j,)+r[1]))
            return min(o) if o else None
        r=f(0,K);v=(r[0],s,list(r[1]))
        if best is None or v<best: best=v
    return list(best)
@solver("Marked night tour")
def tour(D):
    n=D["nodes"];g={}
    for a,b,c,m in D["edges"]: g.setdefault(a,[]).append((b,c,m))
    for k in g: g[k].sort()
    @lru_cache(None)
    def f(u,mask,k):
        best=None
        if mask==(1<<n)-1:
            for b,c,m in g.get(u,[]):
                if b==0 and k+m==D["marked"]:
                    v=(c,(0,))
                    if best is None or v<best: best=v
            return best
        for b,c,m in g.get(u,[]):
            if not mask>>b&1:
                r=f(b,mask|1<<b,k+m)
                if r:
                    v=(c+r[0],(b,)+r[1])
                    if best is None or v<best: best=v
        return best
    r=f(0,1,0)
    return [r[0],[0]+list(r[1])]
@solver("Ration distribution")
def flow(D):
    E=[]
    for u,v,c,w in D["arcs"]: E.append([u,v,c,w]);E.append([v,u,0,-w])
    N=D["nodes"];need=D["requested"];tot=0
    while need:
        dist=[10**9]*N;dist[0]=0;par=[None]*N
        for _ in range(N):
            for i,(u,v,c,w) in enumerate(E):
                if c and dist[u]+w<dist[v]: dist[v]=dist[u]+w;par[v]=i
        x=12;path=[]
        while x: path.append(par[x]);x=E[par[x]][0]
        f=min([need]+[E[i][2] for i in path])
        for i in path: E[i][2]-=f;E[i^1][2]+=f
        need-=f;tot+=f*dist[12]
    return tot
from fractions import Fraction as F
@solver("Uncertain radio route")
def radio(D):
    W=D["transition_weights"];n=len(W)
    M=[[F(int(i==j))-F(W[i][j],sum(W[i])) for j in range(n)]+[F(D["step_cost"][i])] for i in range(n)]
    for c in range(n):
        p=next(r for r in range(c,n) if M[r][c]);M[c],M[p]=M[p],M[c]
        M[c]=[x/M[c][c] for x in M[c]]
        for r in range(n):
            if r!=c: M[r]=[a-M[r][c]*b for a,b in zip(M[r],M[c])]
    return [[r[n].numerator,r[n].denominator] for r in M]
@solver("Forbidden dispatch strings")
def forb(D):
    A,Fb,L=D["alphabet"],D["forbidden"],D["length"]
    states=sorted({f[:i] for f in Fb for i in range(len(f))})
    idx={s:i for i,s in enumerate(states)};n=len(states)
    M=[[0]*n for _ in range(n)]
    for s in states:
        if any(s.endswith(f) for f in Fb): continue
        for c in A:
            t=s+c
            if any(t.endswith(f) for f in Fb): continue
            while t not in idx: t=t[1:]
            M[idx[s]][idx[t]]+=1
    v=[int(s=="") for s in states];e=L
    while e:
        if e&1: v=[sum(v[i]*M[i][j] for i in range(n))%MOD for j in range(n)]
        cols=list(zip(*M));M=[[sum(a*b for a,b in zip(r,c))%MOD for c in cols] for r in M];e>>=1
    return sum(v)%MOD
@solver("Emergency gate network")
def gate(D):
    g={}
    for a,b,t,f in D["edges"]: g.setdefault(a,[]).append((b,t,f,0))
    P=D["portals"]
    h=[(0,0,0,0)];seen=set()
    while h:
        t,f,used,u=heapq.heappop(h)
        if u==D["nodes"]-1: return [t,f,used]
        if (u,f,used) in seen: continue
        seen.add((u,f,used))
        for b,tt,ff,_ in g.get(u,[]):
            if f+ff<=D["fuel_budget"]: heapq.heappush(h,(t+tt,f+ff,used,b))
        if not used and u in P:
            for b in P:
                if b!=u: heapq.heappush(h,(t+3,f,1,b))
@solver("Guard posts on the drainage tree")
def guard(D):
    P,W,k=D["parent"],D["weights"],D["k"];best=None
    for c in itertools.combinations(range(len(W)),k):
        s=set(c)
        if any(i and P[i-1] in s for i in s): continue
        v=(-sum(W[i] for i in c),sum(1<<i for i in c))
        if best is None or v<best: best=v
    return [-best[0],best[1]]
@solver("Radio dispatch components")
def scc(D):
    n=D["nodes"];R=[[i==j for j in range(n)] for i in range(n)]
    for a,b in D["edges"]: R[a][b]=True
    for k in range(n):
        for i in range(n):
            for j in range(n):
                R[i][j]=R[i][j] or (R[i][k] and R[k][j])
    comps=[]
    for i in range(n):
        if not any(i in c for c in comps): comps.append([j for j in range(n) if R[i][j] and R[j][i]])
    ci={x:k for k,c in enumerate(comps) for x in c}
    return [comps,[list(a) for a in sorted({(ci[a],ci[b]) for a,b in D["edges"] if ci[a]!=ci[b]})]]
@solver("Inventory checksum windows")
def windows(D):
    v=D["values"];o=[(j-i,i,j) for i in range(len(v)) for j in range(i+1,len(v)+1) if (sum(v[i:j])-D["remainder"])%D["m"]==0]
    l,i,j=min(o)
    return [len(o),l,i,j]
@solver("Dispatch deadlines")
def deadl(D):
    du,dl,v=D["duration"],D["deadline"],D["value"];n=len(du)
    order=sorted(range(n),key=lambda i:dl[i]);best=None
    for m in range(1<<n):
        t=0;ok=True
        for i in order:
            if m>>i&1:
                t+=du[i]
                if t>dl[i]: ok=False;break
        if ok:
            x=(-sum(v[i] for i in range(n) if m>>i&1),t,m)
            if best is None or x<best: best=x
    return [-best[0],best[1],best[2]]
@solver("Crate dominos on a damaged floor")
def domino(D):
    W=D["weights"];R,C=len(W),len(W[0]);B={r*C+c for r,c in D["blocked"]};K=D["dominoes"]
    def merge(a,b):
        if a is None: return b
        if b is None: return a
        return a if a[0]>b[0] else b if b[0]>a[0] else (a[0],a[1]+b[1])
    @lru_cache(None)
    def f(p,mask,k):
        # bit i of mask: cell p+i already occupied
        if p==R*C: return (0,1) if k==K else None
        best=f(p+1,mask>>1,k)
        if k<K and not mask&1 and p not in B:
            r,c=divmod(p,C)
            for q,ok in ((p+1,c+1<C),(p+C,r+1<R)):
                if ok and q not in B and not mask>>(q-p)&1:
                    s=f(p+1,(mask|1<<(q-p))>>1,k+1)
                    if s: best=merge(best,(s[0]+W[r][c]+W[q//C][q%C],s[1]))
        return best
    r=f(0,0,0)
    return [r[0],r[1]%MOD]
@solver("Balanced cargo partitions")
def parts(D):
    v,K=D["values"],D["k"];n=len(v)
    @lru_cache(None)
    def f(i,k):
        if k==0: return (0,()) if i==n else None
        o=[]
        for j in range(i+1,n+1):
            r=f(j,k-1)
            if r: o.append((sum(v[i:j])**2+r[0],(j,)+r[1]))
        return min(o) if o else None
    r=f(0,K)
    return [r[0],list(r[1])]
@solver("Three relief depots")
def depots(D):
    n=len(D["demand"]);d=[[0 if i==j else 10**9 for j in range(n)] for i in range(n)]
    for i,(p,l) in enumerate(zip(D["parent"],D["edge_lengths"]),1): d[i][p]=d[p][i]=l
    for k in range(n):
        for i in range(n):
            for j in range(n): d[i][j]=min(d[i][j],d[i][k]+d[k][j])
    b=min((sum(D["demand"][x]*min(d[x][c] for c in s) for x in range(n)),s) for s in itertools.combinations(range(n),3))
    return [b[0],list(b[1])]
@solver("Alternating slope route")
def slope(D):
    g=D["grid"];R,C=len(g),len(g[0])
    @lru_cache(None)
    def f(r,c,d,k):
        if (r,c)==(R-1,C-1): return (g[r][c],1)
        o=[]
        for nd,(x,y) in enumerate(((r+1,c),(r,c+1))):
            nk=k+1 if nd==d else 1
            if x<R and y<C and nk<3:
                s=f(x,y,nd,nk)
                if s: o.append(s)
        if not o: return None
        b=max(s for s,_ in o)
        return (b+g[r][c],sum(n for s,n in o if s==b))
    return list(f(0,0,-1,0))
@solver("Damaged manifest alignment")
def align(D):
    a,b,c=D["source"],D["target"],D["costs"];T={}
    for i in range(len(a)+1):
        for j in range(len(b)+1):
            o=[0] if i==j==0 else []
            if i: o.append(T[i-1,j]+c["delete"])
            if j: o.append(T[i,j-1]+c["insert"])
            if i and j: o.append(T[i-1,j-1]+(0 if a[i-1]==b[j-1] else c["replace"]))
            if i>1 and j>1 and a[i-2]==b[j-1] and a[i-1]==b[j-2]: o.append(T[i-2,j-2]+c["swap"])
            T[i,j]=min(o)
    return T[len(a),len(b)]
@solver("Bridge opening schedule")
def bridge(D):
    p=list(range(D["nodes"]))
    def f(x):
        while p[x]!=x: x=p[x]
        return x
    out=[0 if a==b else None for a,b in D["queries"]]
    for t,j in enumerate(D["schedule"],1):
        a,b=D["edges"][j];p[f(a)]=f(b)
        for i,(u,v) in enumerate(D["queries"]):
            if out[i] is None and f(u)==f(v): out[i]=t
    return out
@solver("Quota-constrained courier assignment")
def quota(D):
    C,G,Q=D["cost"],D["group"],D["quotas"];n=len(C)
    b=min((sum(C[i][p[i]] for i in range(n)),p) for p in itertools.permutations(range(n))
          if all(sum(G[i]==k and G[p[i]]==k for i in range(n))==Q[k] for k in range(len(Q))))
    return [b[0],list(b[1])]
@solver("Multi-signature route")
def sig(D):
    g={}
    for a,b,c,s in D["edges"]: g.setdefault(a,[]).append((b,c,s))
    h=[(0,0,D["start"])];seen=set()
    while h:
        c,m,u=heapq.heappop(h)
        if u==D["finish"] and bin(m).count('1')>=D["required_distinct"]: return [c,m]
        if (u,m) in seen: continue
        seen.add((u,m))
        for b,w,s in g.get(u,[]): heapq.heappush(h,(c+w,m|1<<s,b))
@solver("Ration-budget frontier")
def frontier(D):
    v,c=D["values"],D["costs"];o=[]
    for r in range(len(v)+1):
        for s in itertools.combinations(range(len(v)),r):
            k=sum(c[i] for i in s)
            if k<=D["budget"]: o.append((sum(v[i] for i in s),-k))
    b=max(o)
    return [b[0],-b[1],o.count(b)]
@solver("Five alternate escape paths")
def paths(D):
    g={}
    for a,b,c in D["edges"]: g.setdefault(a,[]).append((b,c))
    out=[]
    def go(u,path,c):
        if u==D["destination"]: out.append([c,path]); return
        for b,w in g.get(u,[]):
            if b not in path: go(b,path+[b],c+w)
    go(D["source"],[D["source"]],0)
    return sorted(out)[:5]
