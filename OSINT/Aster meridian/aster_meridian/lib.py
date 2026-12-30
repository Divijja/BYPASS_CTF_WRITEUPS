import re,json,base64,numpy as np
def load(k):
    h=open(f'r{k}.html',encoding='utf8').read()
    return h,[json.loads(x) for x in re.findall(r'<script type="application/json">(.*?)</script>',h,re.S)]
def ppm(b):
    d=base64.b64decode(b);parts=d.split(b'\n',3);w,h=map(int,parts[1].split())
    return np.frombuffer(parts[3],np.uint8)[:w*h*3].reshape(h,w,3).astype(int)
def mosaic(J):
    card=J[0]['json'];N=card['size'];th=card['threshold'];anc=card['anchor']
    T={d['name'].split('/')[-1].split('.')[0]:ppm(d['base64']) for d in J[1:]}
    E={}
    for t,im in T.items():
        for k in range(4):
            a=np.rot90(im,-k);n=a.shape[0]
            E[t,k]=[a[0,1:n-1],a[1:n-1,n-1],a[n-1,1:n-1][::-1],a[1:n-1,0][::-1]]
    dark=lambda e:(e<=6).all()
    dist=lambda e1,e2:abs(e1-e2[::-1]).sum()
    G={};used=set();res=[]
    def ok(t,k,r,c):
        e=E[t,k]
        for s,ext in ((0,r==0),(1,c==N-1),(2,r==N-1),(3,c==0)):
            if dark(e[s])!=ext:return False
        if r>0 and dist(E[G[r-1,c]][2],e[0])>th:return False
        if c>0 and dist(E[G[r,c-1]][1],e[3])>th:return False
        return True
    def go(i):
        if i==N*N:res.append(dict(G));return len(res)>1
        r,c=divmod(i,N)
        for t in ([anc] if i==0 else T):
            if t in used:continue
            for k in range(4):
                if ok(t,k,r,c):
                    G[r,c]=(t,k);used.add(t)
                    if go(i+1):return True
                    used.discard(t);del G[r,c]
    go(0);print('mosaic solutions',len(res))
    g=res[0];return ','.join(f'{g[r,c][0]}:{g[r,c][1]}' for r in range(N) for c in range(N))
def orients(cells):
    out=set()
    for f in (0,1):
        for r in range(4):
            p=cells
            if f:p=[(-x,y) for x,y in p]
            for _ in range(r):p=[(-y,x) for x,y in p]
            mx=min(x for x,y in p);my=min(y for x,y in p)
            out.add(tuple(sorted((x-mx,y-my) for x,y in p)))
    return list(out)
def foundry(f):
    W,H=f['width'],f['height'];holes={tuple(h) for h in f['holes']}
    P=f['pieces'];A={k:tuple(v) for k,v in f['anchors'].items()}
    pl={}
    for k,cells in P.items():
        L=[]
        for o in orients([tuple(c) for c in cells]):
            for dx in range(W):
                for dy in range(H):
                    s=frozenset((x+dx,y+dy) for x,y in o)
                    if all(0<=x<W and 0<=y<H and (x,y) not in holes for x,y in s) and A[k] in s:L.append(s)
        pl[k]=list(set(L))
    # anchors of other pieces may not be covered
    anc={v:k for k,v in A.items()}
    for k in pl:pl[k]=[s for s in pl[k] if all(anc.get(c,k)==k for c in s)]
    cells=[(x,y) for y in range(H) for x in range(W) if (x,y) not in holes]
    cov={};sol=[];res=[]
    def go():
        free=[c for c in cells if c not in cov]
        if not free:res.append(dict(sol));return len(res)>1
        c=free[0]
        for k in pl:
            if k in dict(sol):continue
            for s in pl[k]:
                if c in s and not any(x in cov for x in s):
                    for x in s:cov[x]=k
                    sol.append((k,s))
                    if go():return True
                    sol.pop()
                    for x in s:del cov[x]
    go();print('foundry solutions',len(res))
    s=res[0]
    return '|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(s[k],key=lambda p:(p[1],p[0]))) for k in sorted(s))
def bitbus(o,W=32):
    P=o['probes'];perm={};mask=0
    for j in range(W):
        best=None
        for i in range(W):
            for m in (0,1):
                bad=sum((((a>>i)&1)^m)!=((b>>j)&1) for a,b in P)
                if best is None or bad<best[0]:best=(bad,i,m)
        perm[j]=best[1];mask|=best[2]<<j
    assert sorted(perm.values())==list(range(W))
    msg=b''
    for t in o['target']:
        v=0
        for j in range(W):v|=(((t>>j)&1)^((mask>>j)&1))<<perm[j]
        msg+=v.to_bytes(W//8,'little')
    return msg.decode().rstrip('\x00')
def drift(c):
    from collections import defaultdict
    cal=defaultdict(list)
    for x in c['calibration']:cal[x['device']].append((x['reference'],x['raw']))
    prm={}
    for d,L in cal.items():
        best=max(((sum(g*t+b+t//p==r for t,r in L),g,b,p) for g in c['gain_options'] for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1) for p in range(c['step_period_bounds'][0],c['step_period_bounds'][1]+1)))
        assert best[0]==len(L)-c['bad_per_device'],(d,best,len(L))
        prm[d]=best[1:]
    ev=[]
    for e in c['events']:
        g,b,p=prm[e['device']];lo,hi=-10**9,10**9
        while lo<hi:
            m=(lo+hi)//2
            if g*m+b+m//p<e['raw']:lo=m+1
            else:hi=m
        assert g*lo+b+lo//p==e['raw'];ev.append((lo,e['id']))
    ev.sort();assert len({t for t,_ in ev})==len(ev)
    return ','.join(i for _,i in ev)+'|'+';'.join(f'{d}:{g},{b},{p}' for d,(g,b,p) in sorted(prm.items()))
def export(o,N=101,rotsign=1):
    src={}
    for s,r,f in o['records']:
        L=len(f)
        for j in range(L):
            v=f[(j-rotsign*r)%L];p=(s+j)%N
            if p in src and src[p]!=v:raise ValueError('conflict')
            src[p]=v
    return ','.join(str(src[i]) for i in o['indices'])
def seating(s,gapmode='ge'):
    names=s['names'];n=len(names);C=s['constraints']
    def chk(c,pos):
        a,b=pos[c['a']],pos[c['b']];d=abs(a-b);v=c['value'];k=c['kind']
        if k=='distance':return d==v
        if k=='before':return a<b
        if k=='parity':return d%2==v
        if k=='gap':return d>=v if gapmode=='ge' else d==v
        raise Exception(k)
    res=[];pos={}
    def go(i,free):
        if i==n:res.append(dict(pos));return
        nm=names[i]
        for sl in list(free):
            pos[nm]=sl
            if all(chk(c,pos) for c in C if c['a'] in pos and c['b'] in pos and nm in (c['a'],c['b'])):
                go(i+1,free-{sl})
            del pos[nm]
    go(0,frozenset(range(n)));print('seating sols',len(res))
    p=res[0];return ','.join(sorted(names,key=lambda x:p[x]))
def quadclocks(o,maxt=100000):
    from fractions import Fraction as F
    from collections import defaultdict
    import itertools,math
    ch=defaultdict(list)
    for c,t,v in o['tie_points']:ch[c].append((t,v))
    prm={}
    for c,L in ch.items():
        best=None
        for (t1,v1),(t2,v2),(t3,v3) in itertools.combinations(L,3):
            if len({t1,t2,t3})<3:continue
            # lagrange
            a=F(v1,(t1-t2)*(t1-t3))+F(v2,(t2-t1)*(t2-t3))+F(v3,(t3-t1)*(t3-t2))
            b=F(v2-v1,t2-t1)-a*(t1+t2);cc=v1-a*t1*t1-b*t1
            if a<=0 or a.denominator!=1 or b.denominator!=1 or cc.denominator!=1:continue
            a,b,cc=int(a),int(b),int(cc);n=sum(a*t*t+b*t+cc==v for t,v in L)
            if best is None or n>best[0]:best=(n,a,b,cc)
        prm[c]=best[1:];print('ch',c,best,len(L))
    out=[]
    for c,v in o['targets']:
        a,b,cc=prm[c];D=b*b-4*a*(cc-v);s=math.isqrt(D)
        sols=[t for t in range(max(0,(-b-s)//(2*a)-2),(-b+s)//(2*a)+3) if a*t*t+b*t+cc==v and 0<=t<maxt]
        sols=sorted(set(sols+[t for t in ((-b+s)//(2*a),(-b-s)//(2*a)) if 0<=t<maxt and a*t*t+b*t+cc==v]))
        assert len(sols)==1,(c,v,sols);out.append(sols[0])
    return ','.join(map(str,out))
def interaction(o,seed=1,iters=4000):
    import itertools,random
    R=o['rows'];n=o['features'];B=o['bound'];rng=random.Random(seed)
    X0=np.array([r['features'] for r in R],float);y=np.array([r['output'] for r in R],float)
    good=len(R)-o['corrupt_rows'];found=[]
    for i,j in itertools.combinations(range(n),2):
        X=np.column_stack([np.ones(len(R)),X0,X0[:,i]*X0[:,j]])
        for _ in range(iters):
            S=rng.sample(range(len(R)),8)
            try:w=np.linalg.solve(X[S],y[S])
            except np.linalg.LinAlgError:continue
            wr=np.round(w)
            if abs(w-wr).max()>1e-6 or abs(wr).max()>B or wr[-1]==0:continue
            inl=np.abs(X@wr-y)<1e-9
            if inl.sum()>=good:found.append((i,j,tuple(int(v) for v in wr),tuple(r['id'] for r,k in zip(R,inl) if not k)));break
    found=list(set(found));assert len(found)==1,found
    i,j,w,bad=found[0]
    return f'{i},{j}|'+','.join(map(str,w))+'|'+','.join(sorted(bad))
def film(J):
    cj=J[0]['json'];im=ppm(J[1]['base64'])
    protos={d['nibble']:sorted(d['samples'])[1] for d in cj['calibration']}
    red=im[...,0];out=[]
    for r,s in enumerate(cj['row_left_shifts']):
        row=np.roll(red[r],s)
        out+= [min(protos,key=lambda k:abs(protos[k]-v)) for v in row]
    b=bytes(out[2*i]<<4|out[2*i+1] for i in range(len(out)//2))[:cj['size']]
    import hashlib;print('film sha ok',hashlib.sha256(b).hexdigest()==cj['archive_sha256'])
    return b
def itinerary(o):
    C=o['costs'];n=len(C);pre=o['precedence'];INF=10**18
    need=[0]*n
    for a,b in pre:need[b]|=1<<a
    full=(1<<n)-1;from functools import lru_cache
    import sys;sys.setrecursionlimit(10000)
    @lru_cache(None)
    def f(mask,v):
        if mask==full:return 0 if v==n-1 else INF
        best=INF
        for u in range(n):
            if mask>>u&1 or C[v][u] is None or need[u]&~mask:continue
            if u==n-1 and mask|1<<u!=full:continue
            best=min(best,C[v][u]+f(mask|1<<u,u))
        return best
    tot=f(1,0);path=[0];mask=1;v=0;rem=tot
    while mask!=full:
        for u in range(n):
            if mask>>u&1 or C[v][u] is None or need[u]&~mask:continue
            if u==n-1 and mask|1<<u!=full:continue
            if C[v][u]+f(mask|1<<u,u)==rem:rem-=C[v][u];mask|=1<<u;v=u;path.append(u);break
    return f'{tot}|'+','.join(map(str,path))
RC=str.maketrans('ACGT','TGCA')
def rc(s):return s.translate(RC)[::-1]
def bloom(sr,br,maxsol=50):
    import sys;from collections import Counter
    sys.setrecursionlimit(100000)
    L=sr['length'];k=sr['k'];D=sr['nominal_depth'];anc=sr['anchor']
    cnt=Counter(min(r,rc(r)) for r in sr['reads'])
    mult={x:round(c/D) for x,c in cnt.items() if round(c/D)>0}
    print('total mult',sum(mult.values()),'L',L)
    bridges=[(b['left'],b['right'],b['start_distance']) for b in br['bridges']]
    use=dict(mult);seq=list(anc);use[min(anc,rc(anc))]-=1
    sols=[]
    def okbr(s):
        ss=s+s
        for l,r,d in bridges:
            okk=False
            for a,b in ((l,r),(rc(r),rc(l))):
                i=ss.find(a)
                while i!=-1 and i<L:
                    if ss[(i+d):(i+d)+k]==b:okk=True;break
                    i=ss.find(a,i+1)
                if okk:break
            if not okk:return False
        return True
    def go():
        if len(sols)>=maxsol:return
        n=len(seq)
        if n==L:
            s=''.join(seq)
            # closing windows
            u=dict(use);ok=True
            for i in range(L-k+1,L):
                w=(s+s)[i:i+k];c=min(w,rc(w))
                if u.get(c,0)<=0:ok=False;break
                u[c]-=1
            if ok and all(v==0 for v in u.values()) and okbr(s):sols.append(s)
            return
        suf=''.join(seq[n-k+1:])
        for b in 'ACGT':
            w=suf+b;c=min(w,rc(w))
            if use.get(c,0)>0:
                use[c]-=1;seq.append(b);go();seq.pop();use[c]+=1
    go();print('bloom sols',len(sols));return sols
def jobshop(o):
    jobs=o['jobs'];M=o['machines'];nj=len(jobs);tot=sum(len(j) for j in jobs)
    def lb(st):
        prog,jr,mr=st
        b=max(max(jr),max(mr))
        for i in range(nj):b=max(b,jr[i]+sum(d for m,d in jobs[i][prog[i]:]))
        for m in range(M):
            rem=sum(d for i in range(nj) for mm,d in jobs[i][prog[i]:] if mm==m)
            b=max(b,mr[m]+rem)
        return b
    def step(st,i):
        prog,jr,mr=st;m,d=jobs[i][prog[i]];s=max(jr[i],mr[m]);e=s+d
        p=list(prog);p[i]+=1;a=list(jr);a[i]=e;b=list(mr);b[m]=e
        return (tuple(p),tuple(a),tuple(b))
    st0=(tuple([0]*nj),tuple([0]*nj),tuple([0]*M))
    dead={}
    def search(st,lim,seq):
        if sum(st[0])==tot:return max(st[1])<=lim
        if lb(st)>lim or dead.get(st,10**9)<=lim:return False
        for i in range(nj):
            if st[0][i]<len(jobs[i]):
                seq.append(i)
                if search(step(st,i),lim,seq):return True
                seq.pop()
        dead[st]=max(dead.get(st,0),lim) if False else lim
        return False
    lim=lb(st0)
    while True:
        dead={};seq=[]
        if search(st0,lim,seq):return f'{lim}|'+','.join(map(str,seq))
        lim+=1
def congruence(o):
    import itertools
    xs=[];ms=[]
    for t in o['tables']:
        p=t['p'];R=t['rows'];best=[]
        A=np.array(R)
        for x in itertools.product(range(p),repeat=A.shape[1]-1):
            s=((A[:,:-1]@np.array(x)-A[:,-1])%p==0).sum()
            if s==len(R)-3:best.append(x)
        assert len(best)==1,(p,len(best));xs.append(best[0]);ms.append(p)
    from math import prod
    N=prod(ms);out=[]
    for v in range(len(xs[0])):
        r=0
        for x,m in zip(xs,ms):Mi=N//m;r+=x[v]*Mi*pow(Mi,-1,m)
        out.append(r%N)
    return ','.join(map(str,out))
def solvemod(A,b,p):
    n=len(A[0]);M=[list(r)+[v] for r,v in zip(A,b)];r=0;piv=[]
    for c in range(n):
        pr=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if pr is None:return None
        M[r],M[pr]=M[pr],M[r];inv=pow(M[r][c],-1,p);M[r]=[x*inv%p for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]%p:f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[r])]
        r+=1
    return [M[i][n] for i in range(n)]
def congruence(o,bad=3):
    import itertools
    xs=[];ms=[]
    for t in o['tables']:
        p=t['p'];R=t['rows'];n=len(R[0])-1;S=set()
        for sub in itertools.combinations(range(len(R)),n):
            x=solvemod([R[i][:-1] for i in sub],[R[i][-1] for i in sub],p)
            if x is None:continue
            if sum((sum(a*b for a,b in zip(r[:-1],x))-r[-1])%p==0 for r in R)==len(R)-bad:S.add(tuple(x))
            if len(S)and len(sub) and sub[0]>bad:break
        assert len(S)==1,(p,S);xs.append(list(S)[0]);ms.append(p)
    from math import prod
    N=prod(ms);out=[]
    for v in range(len(xs[0])):
        r=0
        for x,m in zip(xs,ms):Mi=N//m;r+=x[v]*Mi*pow(Mi,-1,m)
        out.append(r%N)
    return ','.join(map(str,out))
def network(o):
    from collections import Counter
    nodes=o['nodes'];n=len(nodes)
    perms=Counter()
    for a,b in o['label_calibration']:
        try:perms[tuple(a.index(x) for x in b)]+=1
        except ValueError:pass
    perm=perms.most_common(1)[0][0];print('perm votes',perms.most_common(3)[0][1],len(o['label_calibration']))
    P=np.array([t['probe'] for t in o['probe_tests']],float);Mz=np.array([t['measured'] for t in o['probe_tests']],float)
    A=np.zeros((n,n),int)
    for slot in range(n):
        v=perm[slot];y=Mz[:,slot];keep=np.ones(len(y),bool)
        for it in range(20):
            w,*_=np.linalg.lstsq(P[keep],y[keep],rcond=None)
            x=np.clip(np.round(w),0,1);res=np.abs(P@x-y)
            nk=res<0.5
            if (nk==keep).all():break
            keep=nk if nk.sum()>=n+5 else keep&(res<np.sort(res)[len(res)//2]+1e-9)
        A[v]=x;
        assert x[v]==0
    assert (A==A.T).all(),'asym'
    E=[f'{nodes[i]}>{nodes[j]}' for i in range(n) for j in range(i+1,n) if A[i,j]]
    return ','.join(sorted(E))+'|'+','.join(map(str,perm))
def road(c,bad=6,sign=1):
    import random
    C=c['constraints'];labs=sorted({x for a,b,d in C for x in (a,b)})
    from collections import defaultdict
    best=None;rng=random.Random(0)
    for trial in range(3000):
        order=C[:];rng.shuffle(order);pos={labs[0]:0} if False else {}
        # BFS spanning tree from random edges
        adj=defaultdict(list)
        for a,b,d in order:adj[a].append((b,sign*d));adj[b].append((a,-sign*d))
        st=rng.choice(labs);pos={st:0};q=[st]
        while q:
            u=q.pop(0)
            for v,d in adj[u]:
                if v not in pos:pos[v]=pos[u]+d;q.append(v)
        good=sum(pos[b]-pos[a]==sign*d for a,b,d in C)
        if best is None or good>best[0]:best=(good,pos)
        if good==len(C)-bad:break
    good,pos=best
    # refit using only satisfied constraints
    print('road good',good,len(C))
    return ','.join(sorted(labs,key=lambda x:pos[x])),pos
def vault(L,R):
    from collections import Counter
    cal=R['calibration'];n=len(cal[0][0]);T=[]
    for j in range(n):
        best=None
        for i in range(n):
            for s in (1,-1):
                cnt=Counter(r[j]-s*l[i] for l,r in cal).most_common(1)[0]
                if best is None or cnt[1]>best[0]:best=(cnt[1],i,s,cnt[0])
        T.append(best[1:]);
    assert sorted(t[0] for t in T)==list(range(n)),T
    pairs=[]
    for l in L['records']:
        tl=[s*l['signature'][i]+o for i,s,o in T]
        m=[r['id'] for r in R['records'] if sum(a==b for a,b in zip(tl,r['signature']))>=n-1]
        assert len(m)==1,(l['id'],m);pairs.append((l['id'],m[0]))
    return ','.join(f'{a}:{b}' for a,b in sorted(pairs))
def colcipher(c,B=7):
    P=c['probes'];perm={}
    for i in range(B):
        for j in range(B):
            f={};g={};ok=True
            for p,q in P:
                for k in range(0,len(p)-len(p)%B,B):
                    a=p[k+j];b=q[k+i]
                    if f.setdefault(a,b)!=b or g.setdefault(b,a)!=a:ok=False;break
                if not ok:break
            if ok:perm.setdefault(i,[]).append(j)
    assert all(len(v)==1 for v in perm.values()),perm
    perm={i:v[0] for i,v in perm.items()};inv={}
    for p,q in P:
        for k in range(len(p)//B*B):inv[q[k-k%B+[i for i in perm if perm[i]==k%B][0]]]=p[k]
    t=c['target'];out=['?']*len(t)
    for k in range(0,len(t),B):
        for i in range(B):out[k+perm[i]]=inv.get(t[k+i],'?')
    return ''.join(out)
def align(o):
    a=o['first'];b=o['second'];S=o['substitution'];De=o['deletion'];In=o['insertion']
    n,m=len(a),len(b);INF=10**18
    f=[[INF]*(m+1) for _ in range(n+1)];f[n][m]=0
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m:continue
            v=INF
            if i<n:v=min(v,De[a[i]]+f[i+1][j])
            if j<m:v=min(v,In[b[j]]+f[i][j+1])
            if i<n and j<m:v=min(v,S[a[i]][b[j]]+f[i+1][j+1])
            f[i][j]=v
    i=j=0;ops=''
    while i<n or j<m:
        if i<n and De[a[i]]+f[i+1][j]==f[i][j]:ops+='D';i+=1
        elif j<m and In[b[j]]+f[i][j+1]==f[i][j]:ops+='I';j+=1
        else:ops+='M';i+=1;j+=1
    return f'{f[0][0]}|{ops}'
def adjpow(o):
    p={}
    for x,y,z in o['probes']:p[y]=z
    inv={v:k for k,v in p.items()}
    return ','.join(str(inv[t]) for t in o.get('targets',o.get('target')))
def nullspace_mod(rows,p):
    # returns one nonzero vector in nullspace if dim==1
    M=[r[:] for r in rows];n=len(M[0]);piv=[];r=0
    for c in range(n):
        pr=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if pr is None:continue
        M[r],M[pr]=M[pr],M[r];inv=pow(M[r][c],-1,p);M[r]=[x*inv%p for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]%p:f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[r])]
        piv.append(c);r+=1
    free=[c for c in range(n) if c not in piv]
    if len(free)!=1:return None
    v=[0]*n;v[free[0]]=1
    for i,c in enumerate(piv):v[c]=(-M[i][free[0]])%p
    return v
def mobius(c):
    import itertools,random
    p=c['p'];INF=p
    H=lambda x:(1,0) if x==INF else (x,1)
    def app(m,x):
        a,b,cc,d=m;x1,x2=H(x);y1=(a*x1+b*x2)%p;y2=(cc*x1+d*x2)%p
        return INF if y2==0 else y1*pow(y2,-1,p)%p
    P=c['probes'];rng=random.Random(0);best=None
    for _ in range(3000):
        S=rng.sample(P,3);rows=[]
        for x,y in S:
            x1,x2=H(x);y1,y2=H(y);rows.append([(-y2*x1)%p,(-y2*x2)%p,(y1*x1)%p,(y1*x2)%p])
        m=nullspace_mod(rows,p)
        if m is None or (m[0]*m[3]-m[1]*m[2])%p==0:continue
        g=sum(app(m,x)==y for x,y in P)
        if best is None or g>best[0]:best=(g,m)
    g,m=best;print('mobius good',g,len(P))
    inv={app(m,x):x for x in range(p+1)}
    return bytes(inv[t] for t in c['target']).decode()
def qap(o):
    import sys
    C=o['placement'];I=o['interaction'];Dm=o['distance'];n=len(C);INF=10**18
    best=[INF,None];asg=[-1]*n;used=[False]*n
    order=sorted(range(n),key=lambda i:-sum(I[i]))
    minc=[min(x for x in C[i] if x is not None) for i in range(n)]
    def go(k,cost):
        if k==n:
            if cost<best[0]:best[:]=[cost,asg[:]]
            return
        rem=sum(minc[order[j]] for j in range(k,n))
        if cost+rem>=best[0]:return
        i=order[k]
        cand=[]
        for s in range(n):
            if used[s] or C[i][s] is None:continue
            add=C[i][s]+sum(I[i][order[j]]*Dm[s][asg[order[j]]] for j in range(k))
            cand.append((add,s))
        cand.sort()
        for add,s in cand:
            if cost+add+rem-minc[i]>=best[0]:break
            used[s]=True;asg[i]=s;go(k+1,cost+add);used[s]=False;asg[i]=-1
    go(0,0)
    return ','.join(map(str,best[1]))+f'|{best[0]}'
def serp(c):
    import hashlib,itertools
    W=c['width'];A=c['alphabet']
    for xm,rev,unmask in itertools.product((17,0),(1,0),('before','after')):
        g={}
        for y,px,m in c['rows']:
            mask=m^xm;r=list(px)
            if unmask=='before':r=[v^mask for v in r]
            if rev and y%2==1:r=r[::-1]
            if unmask=='after':r=[v^mask for v in r]
            g[y]=r
        flat=sum((g[y] for y in sorted(g)),[])
        try:s=''.join(A[flat[i]%len(A)] for i in c['indices'])
        except IndexError:continue
        if hashlib.sha256(s.encode()).hexdigest()==c['answer_sha256']:return s
    raise Exception('serp none')
def lagrange_coeffs(xs,ys,p):
    # return poly coefficients (constant first) through points
    n=len(xs);coef=[0]*n
    for i in range(n):
        num=[1];den=1
        for j in range(n):
            if j==i:continue
            num=[( (num[k-1] if k>0 else 0) - xs[j]*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)]
            den=den*(xs[i]-xs[j])%p
        f=ys[i]*pow(den,-1,p)%p
        for k in range(n):coef[k]=(coef[k]+f*num[k])%p
    return coef
def peval(cf,x,p):
    r=0
    for a in reversed(cf):r=(r*x+a)%p
    return r
def stripe(J):
    import base64,itertools,struct,zlib
    card=J[0]['json'];p=card['field'];deg=card['degree'];V=card['value_columns'];tb=card['classification_tag_bytes']
    from collections import defaultdict
    G=defaultdict(list)
    for d in J[1:]:
        b=base64.b64decode(d['base64']);sid=d['name'].split('/')[-1].rsplit('.',1)[0]
        tag=b[:tb];x=b[tb];vals=struct.unpack('>%dH'%V,b[tb+1:tb+1+2*V]);G[tag].append((sid,x,vals))
    chunks={};bad=[]
    for tag,S in G.items():
        best=None
        for sub in itertools.combinations(range(len(S)),deg+1):
            xs=[S[i][1] for i in sub]
            cfs=[lagrange_coeffs(xs,[S[i][2][col] for i in sub],p) for col in range(V)]
            ok=[all(peval(cfs[col],x,p)==vals[col] for col in range(V)) for sid,x,vals in S]
            if sum(ok)==len(S)-card['corrupt_per_group']:best=(cfs,ok);break
        cfs,ok=best;bad+=[S[i][0] for i in range(len(S)) if not ok[i]]
        data=bytes(cfs[col][r] for r in range(deg+1) for col in range(V))
        i=0
        while i+2<=len(data):
            idx,ln=data[i],data[i+1]
            if idx==0 and ln==0 and not any(data[i:]):break
            txt=data[i+2:i+2+ln];crc=struct.unpack('>I',data[i+2+ln:i+6+ln])[0]
            assert zlib.crc32(data[i:i+2+ln])==crc,(tag,i)
            chunks[idx]=txt.decode();i+=6+ln
    return ''.join(chunks[k] for k in sorted(chunks))+'|'+','.join(sorted(bad))
def gf2solve(nvars,eqs):
    # eqs: list of (set_of_vars, rhs). returns unique solution list or raises
    rows=[]
    for vs,r in eqs:
        m=0
        for v in vs:m^=1<<v
        rows.append([m,r])
    piv={}
    for m,r in rows:
        for c,(pm,pr) in piv.items():
            if m>>c&1:m^=pm;r^=pr
        if m==0:
            assert r==0,'inconsistent';continue
        c=m.bit_length()-1
        for c2 in list(piv):
            pm,pr=piv[c2]
            if pm>>c&1:piv[c2]=[pm^m,pr^r]
        piv[c]=[m,r]
    assert len(piv)==nvars,('rank',len(piv),nvars)
    return [piv[c][1] for c in range(nvars)]
def parities(p):
    import zlib
    W=p['width'];N=W*W;known={int(k):v for k,v in p['known'].items()}
    unk=[i for i in range(N) if i not in known];ix={c:i for i,c in enumerate(unk)}
    eqs=[]
    for q in p['parities']:
        r=q['parity'];vs=set()
        for c in q['cells']:
            if c in known:r^=known[c]
            else:vs^={ix[c]}
        eqs.append((vs,r))
    sol=gf2solve(len(unk),eqs)
    full=[known.get(i) if i in known else sol[ix[i]] for i in range(N)]
    s=''.join(map(str,full));assert zlib.crc32(s.encode())==p['checksum'];return s
def logbook(J):
    import hashlib
    from collections import Counter,defaultdict
    am=J[0]['json']['fragments'];H=J[1]['json'];ob=J[2]['json']['fragments']
    off={m:Counter(c['trusted']-c['raw'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0] for m in ('amber','obsidian')}
    print('offsets',off);oa=off['amber'][0];oo=off['obsidian'][0]
    valid=[]
    for h in H['headers']:
        A=[f['fragment'] for f in am if abs(f['raw_time']+oa-h['time'])<=2]
        O=[f['fragment'] for f in ob if abs(f['raw_time']+oo-h['time'])<=2]
        for a in A:
            for o in O:
                pl=a+o
                if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{pl}|{h['parent']}".encode()).hexdigest()==h['digest']:valid.append((h,pl))
    print('valid headers',len(valid))
    by=defaultdict(list)
    seen=set()
    for h,pl in valid:
        key=(h['id'],h['sequence'],h['time'],h['parent'],pl)
        if key in seen:continue
        seen.add(key);by[h['digest']].append((h,pl))
    chain=[];d=H['terminal']
    while d!=H['genesis']:
        c=by[d];assert len(c)==1,(d,len(c));h,pl=c[0];chain.append((h,pl));d=h['parent']
    chain.reverse();assert [h['sequence'] for h,_ in chain]==list(range(H['records']))
    return ','.join(h['id'] for h,_ in chain)+'|'+hashlib.sha256(''.join(pl for _,pl in chain).encode()).hexdigest()
def splitcode(o,bad=5,deg=9):
    import random,hashlib
    p=o['p'];P=o['observations'];rng=random.Random(0)
    for _ in range(20000):
        S=rng.sample(P,deg)
        c=solvemod([[pow(x,k,p) for k in range(deg)] for x,y in S],[(y-pow(x,deg,p))%p for x,y in S],p)
        if c is None:continue
        cf=c+[1]
        if sum(peval(cf,x,p)==y for x,y in P)>=len(P)-bad:
            r=[x for x in range(p) if peval(cf,x,p)==0]
            if len(r)==deg:
                s=','.join(map(str,r))
                if 'answer_sha256' not in o or hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']:return s
def knap3(o):
    it=o['items'];B=o['budgets'] if 'budgets' in o else o['budget'];n=len(it)
    # DP over items with dict states (c1,c2,c3)->(value, sorted id tuple) best
    st={(0,0,0):(0,())}
    for x in it:
        new=dict(st)
        for c,(v,ids) in st.items():
            nc=tuple(a+b for a,b in zip(c,x['costs']))
            if any(a>b for a,b in zip(nc,B)):continue
            cand=(v+x['value'],tuple(sorted(ids+(x['id'],))))
            cur=new.get(nc)
            if cur is None or cand[0]>cur[0] or (cand[0]==cur[0] and list(cand[1])<list(cur[1])):new[nc]=cand
        # prune dominated? keep all
        st=new
    best=max(st.values(),key=lambda t:(t[0],[-0]))
    bv=max(v for v,_ in st.values());cands=sorted(list(ids) for v,ids in st.values() if v==bv)
    return f'{bv}|'+','.join(cands[0])
def subsetsum(o):
    from itertools import combinations
    W=o['weights'];n=len(W);keys=[k for k in o if k not in('weights',)];
    S=o['sum'];K=o.get('count',o.get('bits',15));C3=o.get('cube_sum',o.get('cubes',o.get('check')))
    h=n//2;from collections import defaultdict
    left=defaultdict(list)
    for m in range(1<<h):
        idx=[i for i in range(h) if m>>i&1]
        left[(sum(W[i] for i in idx),sum((i+1)**3 for i in idx),len(idx))].append(idx)
    sols=[]
    for m in range(1<<(n-h)):
        idx=[i+h for i in range(n-h) if m>>i&1]
        w=sum(W[i] for i in idx);c=sum((i+1)**3 for i in idx)
        for L in left.get((S-w,C3-c,K-len(idx)),[]):sols.append(sorted(L+idx))
    assert len(sols)==1,len(sols);return ','.join(map(str,sols[0]))
def lev(a,b,cap=3):
    if abs(len(a)-len(b))>cap:return cap+1
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]+[0]*len(b);mn=i
        for j,cb in enumerate(b,1):
            cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+(ca!=cb));mn=min(mn,cur[j])
        if mn>cap:return cap+1
        prev=cur
    return prev[-1]
def inscriptions(o):
    import zlib
    A=o['alphabet'];L=o['original_length'];out=[]
    for r in sorted(o['records'],key=lambda r:r['index']):
        cps=r['copies'];cands=set()
        src=[c for c in cps if len(c)==L+1] or cps
        for c in src[:2]:
            bases=set()
            if len(c)==L+1:bases={c[:i]+c[i+1:] for i in range(len(c))}
            elif len(c)==L-1:bases={c[:i]+a+c[i:] for i in range(len(c)+1) for a in A}
            else:bases={c}
            for b in bases:
                if zlib.crc32(b.encode())==r['crc32']:cands.add(b)
                for i in range(L):
                    for a in A:
                        if a!=b[i]:
                            s=b[:i]+a+b[i+1:]
                            if zlib.crc32(s.encode())==r['crc32']:cands.add(s)
        good=[s for s in cands if all(lev(s,c)<=2 for c in cps)]
        assert len(good)==1,(r['index'],good);out.append(good[0])
    return ''.join(out)
def labelperm(labels):
    from collections import Counter
    c=Counter()
    for d in labels:
        try:c[tuple(d['canonical'].index(x) for x in d['exported'])]+=1
        except ValueError:pass
    return c.most_common(1)[0][0]
def matinv_mod(M,p):
    n=len(M);A=[list(r)+[int(i==j) for j in range(n)] for i,r in enumerate(M)]
    for c in range(n):
        pr=next(i for i in range(c,n) if A[i][c]%p);A[c],A[pr]=A[pr],A[c]
        iv=pow(A[c][c],-1,p);A[c]=[x*iv%p for x in A[c]]
        for i in range(n):
            if i!=c and A[i][c]:f=A[i][c];A[i]=[(x-f*y)%p for x,y in zip(A[i],A[c])]
    return [r[n:] for r in A]
def prism(J):
    import random,zlib
    cal=J[0]['json'];cap=J[1]['json'];p=cal['modulus'];perm=labelperm(cal['channel_labels']);n=len(perm)
    unperm=lambda e:[e[perm.index(i)] for i in range(n)]
    S=[(s['id'],s['stimulus'],unperm(s['exported'])) for s in cal['samples']]
    rng=random.Random(0);rows=[];badids=set()
    for i in range(n):
        best=None
        for _ in range(3000):
            sub=rng.sample(S,n+1)
            w=solvemod([x+[1] for _,x,_ in sub],[y[i] for _,_,y in sub],p)
            if w is None:continue
            g=[sid for sid,x,y in S if (sum(a*b for a,b in zip(w,x+[1]))-y[i])%p]
            if best is None or len(g)<len(best[1]):best=(w,g)
            if len(g)<=cal['sample_faults']:break
        rows.append(best[0]);badids|=set(best[1])
    M=[r[:n] for r in rows];b=[r[n] for r in rows];Mi=matinv_mod(M,p)
    prev=cap['initial_feedback'];pt=[]
    for blk in cap['blocks']:
        c=unperm(blk);d=[(x-y)%p for x,y in zip(c,b)]
        x=[sum(Mi[i][j]*d[j] for j in range(n))%p for i in range(n)]
        pt+= [(a-q)%p for a,q in zip(x,prev)];prev=c
    s=''.join(cap['alphabet'][v] for v in pt)
    print('crc',zlib.crc32(s.encode())==cap['crc32'],zlib.crc32(s.rstrip(cap['alphabet'][0]).encode())==cap['crc32'],len(badids))
    return s,sorted(badids)
def cargo(o,flat=False):
    W=o['weights'];C=o['capacity'];n=len(W);inc={(a,b) for a,b in o['incompatibilities']}|{(b,a) for a,b in o['incompatibilities']}
    from functools import lru_cache
    @lru_cache(None)
    def feas(rem,k):
        if rem==0:return True
        if k==0:return False
        items=[i for i in range(n) if rem>>i&1];f=items[0]
        def gen(idx,cur,w):
            if feas(rem&~cur,k-1):return True
            for j in range(idx,len(items)):
                it=items[j]
                if w+W[it]<=C and all((it,x) not in inc for x in range(n) if cur>>x&1):
                    if gen(j+1,cur|1<<it,w+W[it]):return True
            return False
        return gen(1,1<<f,W[f])
    full=(1<<n)-1;k=1
    while not feas(full,k):k+=1
    rem=full;res=[];kk=k
    while rem:
        items=[i for i in range(n) if rem>>i&1];f=items[0]
        # enumerate containers in lex order (prefix first)
        found=None
        def gen(idx,cur,w,lst):
            nonlocal found
            if feas(rem&~cur,kk-1):found=lst[:];return True
            for j in range(idx,len(items)):
                it=items[j]
                if w+W[it]<=C and all((it,x) not in inc for x in lst):
                    lst.append(it)
                    if gen(j+1,cur|1<<it,w+W[it],lst):return True
                    lst.pop()
            return False
        gen(1,1<<f,W[f],[f]);res.append(found);rem&=~sum(1<<i for i in found);kk-=1
    return f'{k}|'+';'.join(','.join(map(str,c)) for c in res)
def circconv(o):
    import hashlib,random
    p=o['p'];P=o['probes'];n=len(P[0][0])
    for conv in ('a','b'):
        # model a: y[i]=sum k[j] x[(i-j)%n]; model b: y[i]=sum k[j] x[(i+j)%n]
        idx=(lambda i,j:(i-j)%n) if conv=='a' else (lambda i,j:(i+j)%n)
        rows=[];rhs=[]
        for x,y in P:
            for i in range(n):rows.append([x[idx(i,j)] for j in range(n)]);rhs.append(y[i])
        rng=random.Random(0);k=None
        for _ in range(200):
            sub=rng.sample(range(len(rows)),n)
            kk=solvemod([rows[s] for s in sub],[rhs[s] for s in sub],p)
            if kk and sum((sum(a*b for a,b in zip(r,kk))-v)%p==0 for r,v in zip(rows,rhs))>=len(rows)*0.8:k=kk;break
        if not k:continue
        msg=b''
        for y in o['target']:
            A=[[k[j] for j in range(n)] for i in range(n)]
            # solve for x: y[i]=sum_j k[j] x[idx(i,j)] -> matrix in x
            Mx=[[0]*n for _ in range(n)]
            for i in range(n):
                for j in range(n):Mx[i][idx(i,j)]=(Mx[i][idx(i,j)]+k[j])%p
            x=solvemod(Mx,y,p);msg+=bytes(x)
        s=msg.rstrip(b'\0').decode('latin1')
        if hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']:return s
        print(conv,repr(s))
def echoes(J):
    import base64,struct,zlib,hashlib
    card=J[0]['json'];cands=[]
    for d in J[1:]:
        b=base64.b64decode(d['base64'])
        if len(b)<8:continue
        for rev in 'AB':
            if rev=='A':pt,od,ln,crc=struct.unpack('<BBHI',b[:8])
            else:crc,od,pt,ln=struct.unpack('>IBBH',b[:8])
            pay=b[8:8+ln]
            if len(pay)!=ln or ln%2:continue
            key=(pt^(od*29))&255;pay=bytes(x^key for x in pay)
            out=bytearray();ok=True
            for i in range(0,ln,2):
                c,v=(pay[i],pay[i+1]) if rev=='A' else (pay[i+1],pay[i])
                if c==0:ok=False;break
                out+=bytes([v])*c
            if not ok:continue
            prev=0;pl=bytearray()
            for x in out:prev^=x;pl.append(prev)
            if zlib.crc32(bytes(pl))==crc:cands.append((od,pt,crc,bytes(pl),d['name'],rev))
    print('valid cands',len(cands))
    N=card['blocks'];sols=[]
    def go(i,tag,acc,crcs):
        if i==N:
            if crcs and crcs[-1]==card['terminal_crc32'] and hashlib.sha256(b''.join(acc)).hexdigest()==card['archive_sha256']:sols.append(b''.join(acc))
            return
        for od,pt,crc,pl,nm,rev in cands:
            if od==i%8 and pt==tag:
                acc.append(pl);crcs.append(crc);go(i+1,crc&255,acc,crcs);acc.pop();crcs.pop()
    go(0,0,[],[]);print('echo sols',len(sols))
    return sols[0].decode()
def trajectory(o):
    fr=o['frames'];x0,y0=o['anchored_position'];vb=o['velocity_bounds'];ab=o['acceleration_bounds']
    sets={f['tick']:set(map(tuple,f['points'])) for f in fr};ticks=sorted(sets)
    sols=[]
    for vx in range(vb[0],vb[1]+1):
        for ax in range(ab[0],ab[1]+1):
            # x feasibility first
            xs=[x0+vx*t+ax*t*(t-1)//2 for t in ticks]
            if not all(any(p[0]==x for p in sets[t]) for t,x in zip(ticks,xs)):continue
            for vy in range(vb[0],vb[1]+1):
                for ay in range(ab[0],ab[1]+1):
                    pts=[(x,y0+vy*t+ay*t*(t-1)//2) for t,x in zip(ticks,xs)]
                    if all(p in sets[t] for t,p in zip(ticks,pts)):sols.append(((x0,y0,vx,vy,ax,ay),pts))
    assert len(sols)==1,len(sols);(prm,pts)=sols[0]
    return ','.join(map(str,prm))+'|'+';'.join(f'{x},{y}' for x,y in pts)
def conv(a,r):n,d=r;return (2*n*a+d)//(2*d)
def ledger(J):
    from collections import Counter,defaultdict
    bal=J[0]['json'];cl=J[1]['json'];me=J[2]['json'];R=cl['rates']
    off={}
    for t in {c['terminal'] for c in cl['clock_calibration']}:
        off[t]=Counter(c['raw']-c['trusted'] for c in cl['clock_calibration'] if c['terminal']==t).most_common(1)[0][0]
    def dedup(L):
        d={}
        for x in L:
            if x['id'] in d:assert d[x['id']]==x,('dup differs',x['id'])
            d[x['id']]=x
        return list(d.values())
    ev=dedup(me['events']);cr=dedup(cl['credits']);rf=dedup(me['refunds'])
    print('ev',len(ev),'cr',len(cr),'rf',len(rf))
    G=defaultdict(list)
    for c in cr:G[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append((c['raw_time']-off[c['terminal']],c['id'],c))
    P=defaultdict(list)
    for e in ev:P[(e['terminal'],e['auth'],e['rate'],conv(e['minor'],R[e['rate']]))].append((e['time'],e['id'],e))
    dest={}
    for k,ps in P.items():
        ps.sort(key=lambda x:(x[0],x[1]));cs=sorted(G.get(k,[]),key=lambda x:(x[0],x[1]))
        assert len(ps)==len(cs),(k,len(ps),len(cs))
        for (t,_,e),(tc,_,c) in zip(ps,cs):
            assert tc-t in (0,1),(k,t,tc);dest[e['id']]=c['destination']
    B=dict(bal['opening']);E={e['id']:e for e in ev}
    for e in ev:
        B[e['source']]-=e['minor'];B[dest[e['id']]]+=conv(e['minor'],R[e['rate']])
    for r in rf:
        e=E[r['payment']];B[e['source']]+=r['minor'];B[dest[e['id']]]-=conv(r['minor'],R[e['rate']])
    diff=[(a,bal['reported_close'][a]-B[a]) for a in sorted(B) if bal['reported_close'][a]!=B[a]]
    print('diffs',len(diff));return ','.join(f'{a}:{d}' for a,d in diff)
def shares(o,deg=11):
    import random,hashlib
    p=o['p'];pts=[]
    m1={(x*x+17*x+9)%p:x for x in range(1,101)};m2={(x**3+3*x)%p:x for x in range(1,101)}
    for a,b,y in o['shares']:
        xa=m1.get(a);xb=m2.get(b)
        if xa is not None and xa==xb:pts.append((xa,y))
    print('shares usable',len(pts),len(o['shares']))
    rng=random.Random(0)
    for _ in range(20000):
        S=rng.sample(pts,deg+1)
        c=solvemod([[pow(x,k,p) for k in range(deg+1)] for x,y in S],[y for x,y in S],p)
        if c is None:continue
        g=sum(peval(c,x,p)==y for x,y in pts)
        if g>=len(pts)-9:
            s=','.join(map(str,c))
            if hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']:return s
            print('cand',g)
def signed_perms():
    import itertools
    for P in itertools.permutations(range(3)):
        for s in itertools.product((1,-1),repeat=3):yield P,s
def applyT(T,v):
    sc,P,sg,o=T;return tuple(sc*sg[i]*v[P[i]]+o[i] for i in range(3))
def datum(J):
    from collections import Counter,defaultdict
    import random
    br=J[0]['json'];rc_=J[1]['json'];ties=rc_['ties'];frames=rc_['frames']
    T={'F0':(1,(0,1,2),(1,1,1),(0,0,0))}
    bypair=defaultdict(list)
    for t in ties:bypair[(t['a'],t['b'])].append(t)
    changed=True
    while changed:
        changed=False
        for (a,b),L in bypair.items():
            for known,unk,kl,ul in ((a,b,'a_local','b_local'),(b,a,'b_local','a_local')):
                if known in T and unk not in T:
                    best=None
                    for sc in rc_['scales']:
                        for P,sg in signed_perms():
                            offs=Counter()
                            for t in L:
                                g=applyT(T[known],t[kl]);u=t[ul]
                                offs[tuple(g[i]-sc*sg[i]*u[P[i]] for i in range(3))]+=1
                            o,c=offs.most_common(1)[0]
                            if best is None or c>best[0]:best=(c,(sc,P,sg,o))
                    assert best[0]==rc_['genuine_per_pair'],(a,b,best[0])
                    T[unk]=best[1];changed=True
    badties=sorted(t['id'] for t in ties if applyT(T[t['a']],t['a_local'])!=applyT(T[t['b']],t['b_local']))
    print('badties',len(badties))
    st=[(s['id'],applyT(T[s['frame']],s['local']),s['squared_range']) for s in br['stations']]
    lo,hi=br['bounds'];rng=random.Random(0);found={}
    from fractions import Fraction as F
    for _ in range(20000):
        S=rng.sample(st,4);base=S[0]
        A=[];bb=[]
        for sid,g,r in S[1:]:
            A.append([2*(g[i]-base[1][i]) for i in range(3)]);bb.append(base[2]-r+sum(x*x for x in g)-sum(x*x for x in base[1]))
        M=np.array(A,float)
        if abs(np.linalg.det(M))<1e-6:continue
        B=np.linalg.solve(M,np.array(bb,float));Bi=tuple(int(round(v)) for v in B)
        if np.abs(B-Bi).max()>1e-6:continue
        good=frozenset(sid for sid,g,r in st if sum((Bi[i]-g[i])**2 for i in range(3))==r)
        if len(good)>=10:found[Bi]=good
    for B,g in found.items():print('beacon',B,len(g),all(lo<=v<=hi for v in B))
    return T,badties,st,found
def sqrtmod(a,p):
    a%=p
    if a==0:return 0
    if pow(a,(p-1)//2,p)!=1:return None
    for x in range(p):
        if x*x%p==a:return x
def residue_mirror(o,maxbits=105):
    rows=o['rows'];res=[]
    for p,s,q,a,b,qt,ct in rows:
        roots=[v for v in range(p) if (v*v-s*v+q)%p==0]
        ok=[v for v in roots if (a*v*v+b*v)%p==qt and (v**3+3*v+5)%p==ct]
        if len(ok)==1:res.append((ok[0],p))
    print('residues',len(res),len(rows))
    # CRT all, verify bound; if fails try robust
    from math import prod
    def crt(L):
        N=prod(p for _,p in L);r=0
        for v,p in L:Mi=N//p;r+=v*Mi*pow(Mi,-1,p)
        return r%N
    x=crt(res)
    if x<2**maxbits:return str(x)
    import random;rng=random.Random(0)
    for _ in range(5000):
        S=rng.sample(res,13);x=crt(S)
        if x<2**maxbits and sum(x%p==v for v,p in res)>=len(res)*0.7:return str(x)
def erased(J):
    import base64,struct,zlib,hashlib
    card=J[0]['json'];BB=card['block_bytes'];K=card['data_lanes']
    from collections import defaultdict
    S=defaultdict(dict)
    for d in J[1:]:
        b=base64.b64decode(d['base64']);hl=len(b)-BB-4
        hdr=b[:hl];blk=b[hl:hl+BB];crc=struct.unpack('>I',b[hl+BB:])[0]
        if zlib.crc32(hdr+blk)!=crc:print('badcrc',d['name']);continue
        st=int.from_bytes(hdr[:2],'big');ln=int.from_bytes(hdr[2:],'big');S[st][ln]=blk
    out=b''
    for st in sorted(S):
        L=S[st];miss=[l for l in range(K+1) if l not in L]
        assert len(miss)<=1,(st,miss)
        if miss:
            x=bytearray(BB)
            for l,bl in L.items():
                for i in range(BB):x[i]^=bl[i]
            L[miss[0]]=bytes(x)
        out+=b''.join(L[l] for l in range(K))
    out=out[:card['size']] if 'size' in card else out.rstrip(b'\0')
    print('sha ok',hashlib.sha256(out).hexdigest()==card['archive_sha256'])
    return out
def projection(o,iters=200000):
    import random
    W,H=o['width'],o['height'];n=W*H;M=o['measurements'];mx=o['max_cell']
    T=[];tv=[]
    for r in range(H):
        v=[0]*n
        for c in range(W):v[r*W+c]=1
        T.append(v);tv.append(o['row_totals'][r])
    for c in range(W):
        v=[0]*n
        for r in range(H):v[r*W+c]=1
        T.append(v);tv.append(o['column_totals'][c])
    A=np.array([m['mask'] for m in M],float);y=np.array([m['reading'] for m in M],float)
    TA=np.array(T,float);ty=np.array(tv,float)
    rng=random.Random(0);k=n-11+2
    for it in range(iters):
        S=rng.sample(range(len(M)),k)
        X=np.vstack([TA,A[S]]);Y=np.concatenate([ty,y[S]])
        sol,res,rank,_=np.linalg.lstsq(X,Y,rcond=None)
        if rank<n:continue
        r=np.round(sol)
        if np.abs(sol-r).max()>1e-6 or r.min()<0 or r.max()>mx:continue
        if not np.allclose(TA@r,ty):continue
        bad=[M[i]['id'] for i in range(len(M)) if abs(A[i]@r-y[i])>1e-6]
        if len(bad)==o['faults']:
            return ''.join(str(int(v)) for v in r)+'|'+','.join(sorted(bad))
def cyk(p,leafmode='term'):
    syms=p['symbols'];t=p['terminals'];L=p['leaf_costs'];R=p['rules'];n=len(t)
    best={}
    for i,x in enumerate(t):
        for A in syms:
            lab=f'{A}({x})' if leafmode=='term' else f'{A}(0)' if leafmode=='zero' else f'{A}({i})'
            best[i,i+1,A]=(L[A][x],lab)
    for ln in range(2,n+1):
        for i in range(n-ln+1):
            j=i+ln
            for A,B,C,c in R:
                for k in range(i+1,j):
                    if (i,k,B) in best and (k,j,C) in best:
                        cb,sb=best[i,k,B];cc,sc=best[k,j,C];cand=(c+cb+cc,f'{A}({sb},{sc})')
                        if (i,j,A) not in best or cand<best[i,j,A]:best[i,j,A]=cand
    c,s=best[0,n,p['root']];return f'{c}|{s}'
def diffstream(J):
    import base64,struct,zlib,hashlib
    card=[d['json'] for d in J if 'json' in d][0];fr=[]
    for d in J:
        if 'base64' not in d:continue
        b=base64.b64decode(d['base64'])
        for off in range(len(b)-12):
            seq,par,ln,crc=struct.unpack('>HIHI',b[off:off+12]);s=b[off+12:off+12+ln]
            if len(s)!=ln:continue
            key=(par^(seq*41))&255;prev=0;pl=bytearray()
            for x in s:v=x^key^prev;pl.append(v);prev=v
            if zlib.crc32(bytes(pl))==crc:fr.append((seq,par,crc,bytes(pl)))
    fr=list(set(fr));print('frames',len(fr))
    sols=[]
    def go(seq,par,acc,last):
        if sum(map(len,acc))>=card['size'] or not [f for f in fr if f[0]==seq and f[1]==par]:
            data=b''.join(acc)
            if last==card['terminal_crc'] and hashlib.sha256(data[:card['size']]).hexdigest()==card['archive_sha256']:sols.append(data[:card['size']])
            if sum(map(len,acc))>=card['size']:return
        for f in fr:
            if f[0]==seq and f[1]==par:acc.append(f[3]);go(seq+1,f[2],acc,f[2]);acc.pop()
    go(0,0,[],None);print('ds sols',len(sols));return sols[0]
def bitplanes(J):
    import base64,struct,hashlib
    card=J[0]['json'];planes={}
    for d in J[1:]:
        b=base64.b64decode(d['base64']);bits=[]
        for i in range(0,len(b),5):
            bit=b[i];cnt=struct.unpack('<I',b[i+1:i+5])[0];bits+=[bit]*cnt
        planes[int(d['name'].split('/')[-1].split('.')[0])]=bits
    S=card['samples'];perm={};mask=0
    for j in range(8):
        best=max(((sum(((s>>i&1)^m)==(e>>j&1) for s,e in S),i,m) for i in range(8) for m in (0,1)))
        perm[j]=best[1];mask|=best[2]<<j
    n=len(planes[0]);out=bytearray()
    for k in range(n):
        v=0
        for j in range(8):v|=(planes[j][k]^(mask>>j&1))<<perm[j]
        out.append(v)
    out=bytes(out[:card['size']]);print('bp sha',hashlib.sha256(out).hexdigest()==card['archive_sha256']);return out
def datum2d(J):
    from collections import Counter,defaultdict
    import itertools,random
    cp=J[0]['json'];sv=J[1]['json'];T={};bad=[]
    fr=defaultdict(list)
    for t in cp['ties']:fr[t['frame']].append(t)
    for f,L in fr.items():
        best=None
        for sc in cp['scales']:
            for P in itertools.permutations(range(2)):
                for sg in itertools.product((1,-1),repeat=2):
                    offs=Counter(tuple(t['global'][i]-sc*sg[i]*t['local'][P[i]] for i in range(2)) for t in L)
                    o,c=offs.most_common(1)[0]
                    if best is None or c>best[0]:best=(c,(sc,P,sg,o))
        assert best[0]==cp['valid_per_frame'],(f,best[0]);T[f]=best[1]
        sc,P,sg,o=T[f]
        bad+=[t['id'] for t in L if tuple(sc*sg[i]*t['local'][P[i]]+o[i] for i in range(2))!=tuple(t['global'])]
    ap=lambda f,v:tuple(T[f][0]*T[f][2][i]*v[T[f][1][i]]+T[f][3][i] for i in range(2))
    st=[(s['id'],ap(s['frame'],s['local']),s['square_range']) for s in sv['stations']]
    rng=random.Random(0);found={}
    for _ in range(20000):
        S=rng.sample(st,3);b=S[0]
        A=np.array([[2*(g[i]-b[1][i]) for i in range(2)] for _,g,_ in S[1:]],float)
        if abs(np.linalg.det(A))<1e-9:continue
        y=np.array([b[2]-r+sum(x*x for x in g)-sum(x*x for x in b[1]) for _,g,r in S[1:]],float)
        B=np.linalg.solve(A,y);Bi=tuple(int(round(v)) for v in B)
        if np.abs(B-Bi).max()>1e-6 or max(map(abs,Bi))>sv['limit']:continue
        good=frozenset(s for s,g,r in st if sum((Bi[i]-g[i])**2 for i in range(2))==r)
        if len(good)>=8:found[Bi]=good
    for B,g in found.items():print('beacon',B,len(g))
    tb=[B for B,g in found.items() if len(g)==sv['valid_ranges']];assert len(tb)==1
    B=tb[0];g=found[B]
    return f'{B[0]},{B[1]}|'+','.join(sorted(bad))+'|'+','.join(sorted(s for s,_,_ in st if s not in g))
def viterbi(o):
    S=o['states'];Tc=o['transition_cost'];E=o['emission_cost'];obs=o['observations'];n=len(obs);K=len(S)
    st=o['start'];te=o['terminal']
    st=S.index(st) if isinstance(st,str) else st;te=S.index(te) if isinstance(te,str) else te
    INF=10**18;f=[[INF]*K for _ in range(n)]
    for s in range(K):f[n-1][s]=E[s][obs[n-1]] if s==te else INF
    for t in range(n-2,-1,-1):
        for s in range(K):f[t][s]=E[s][obs[t]]+min(Tc[s][u]+f[t+1][u] for u in range(K))
    # start: is start a state preceding obs0 (transition cost applies)
    tot=min(Tc[st][s]+f[0][s] for s in range(K));path=[];prev=st;rem=tot
    for t in range(n):
        for s in range(K):
            if Tc[prev][s]+f[t][s]==rem:path.append(s);rem-=Tc[prev][s]+E[s][obs[t]];prev=s;break
    return f'{tot}|'+''.join(S[s] for s in path)
def stable(o):
    import itertools
    L=o['left_preferences'];R=o['right_preferences'];C=o['costs'];n=len(L)
    lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R]
    best=None
    for perm in itertools.permutations(range(n)):
        inv=[0]*n
        for i,j in enumerate(perm):inv[j]=i
        ok=True
        for i in range(n):
            for j in L[i]:
                if j==perm[i]:break
                if rr[j][i]<rr[j][inv[j]]:ok=False;break
            if not ok:break
        if not ok:continue
        c=sum(C[i][perm[i]] for i in range(n))
        if best is None or (c,perm)<best:best=(c,perm)
    return f'{best[0]}|'+','.join(map(str,best[1]))
def homography(o):
    from fractions import Fraction as F
    import random,hashlib,itertools
    P=[(x,y,F(u),F(v)) for x,y,u,v in o['control']]
    def solveF(A,b):
        n=len(A[0]);M=[[F(q) for q in list(r)+[v]] for r,v in zip(A,b)]
        for c in range(n):
            pr=next((i for i in range(c,len(M)) if M[i][c]!=0),None)
            if pr is None:return None
            M[c],M[pr]=M[pr],M[c];M[c]=[x/M[c][c] for x in M[c]]
            for i in range(len(M)):
                if i!=c and M[i][c]!=0:f=M[i][c];M[i]=[a-f*b for a,b in zip(M[i],M[c])]
        return [M[i][n] for i in range(n)]
    rng=random.Random(0);uniq=list({(x,y):(x,y,u,v) for x,y,u,v in P}.values())
    for _ in range(3000):
        S=rng.sample(uniq,4);A=[];b=[]
        for x,y,u,v in S:
            A.append([x,y,1,0,0,0,-u*x,-u*y]);b.append(101*u)
            A.append([0,0,0,x,y,1,-v*x,-v*y]);b.append(101*v)
        h=solveF(A,b)
        if h is None:continue
        f=lambda x,y:((h[0]*x+h[1]*y+h[2])/(h[6]*x+h[7]*y+101) if h[6]*x+h[7]*y+101 else None,(h[3]*x+h[4]*y+h[5])/(h[6]*x+h[7]*y+101) if h[6]*x+h[7]*y+101 else None)
        g=sum(f(x,y)==(u,v) for x,y,u,v in P)
        if g>=len(P)-5:
            tu,tv=map(F,o['photograph'])
            c=[(x,y) for x in range(1,12) for y in range(1,12) if f(x,y)==(tu,tv)]
            if len(c)==1:
                s=f'{c[0][0]},{c[0][1]}'
                if hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']:return s
def phasemesh(o):
    from collections import Counter
    p=o['modulus'];an,av=o['anchor'];N=o['nodes'];R=o['readings']
    keys=list(R[0].keys()) if isinstance(R[0],dict) else None
    E=[]
    for r in R:
        if isinstance(r,dict):E.append((r['id'],r['a'],r['b'],r['difference'] if 'difference' in r else r.get('delta',r.get('value'))))
        else:E.append(tuple(r))
    D={}
    for i,a,b,d in E:D[(a,b)]=d%p;D[(b,a)]=(-d)%p
    ph={an:av}
    for v in N:
        if v==an:continue
        c=Counter((av+D[(an,u)]+D[(u,v)])%p for u in N if u not in (an,v));c[(av+D[(an,v)])%p]+=1
        ph[v]=c.most_common(1)[0][0]
    for it in range(10):
        new={an:av}
        for v in N:
            if v==an:continue
            new[v]=Counter((ph[u]+D[(u,v)])%p for u in N if u!=v).most_common(1)[0][0]
        if new==ph:break
        ph=new
    bad=sorted(i for i,a,b,d in E if (ph[b]-ph[a]-d)%p)
    print('bad',len(bad),o['faults'])
    return ','.join(str(ph[v]) for v in N)+'|'+','.join(bad)
def roots_mod(o):
    p=o['p'];c=o['coefficients'];x=np.arange(p,dtype=np.int64);acc=np.zeros(p,dtype=np.int64)
    for a in reversed(c):acc=(acc*x+a)%p
    return ','.join(map(str,np.nonzero(acc==0)[0]))
def cpsat_all(model,vars_,limit=3):
    from ortools.sat.python import cp_model
    class CB(cp_model.CpSolverSolutionCallback):
        def __init__(s):super().__init__();s.sols=[]
        def on_solution_callback(s):
            s.sols.append([s.Value(v) for v in vars_])
            if len(s.sols)>=limit:s.StopSearch()
    sv=cp_model.CpSolver();sv.parameters.enumerate_all_solutions=True;cb=CB();sv.Solve(model,cb);return cb.sols
def inventory(o):
    from ortools.sat.python import cp_model
    m=cp_model.CpModel();it=o['items'];x=[m.NewBoolVar(i['id']) for i in it]
    au=o.get('audit',o)
    keys={k:v for k,v in o.items() if k!='items'};print(keys)
    tm=au.get('total_mass');tf=au.get('total_flux');cc=au.get('class_counts',au.get('counts'))
    m.Add(sum(i['mass']*v for i,v in zip(it,x))==tm);m.Add(sum(i['flux']*v for i,v in zip(it,x))==tf)
    for k,cnt in (enumerate(cc) if isinstance(cc,list) else cc.items()):
        m.Add(sum(v for i,v in zip(it,x) if str(i['class'])==str(k))==cnt)
    S=cpsat_all(m,x);assert len(S)==1,len(S)
    return ','.join(sorted(i['id'] for i,v in zip(it,S[0]) if v))
def cages(o):
    from ortools.sat.python import cp_model
    n=o['size'];m=cp_model.CpModel();g=[m.NewIntVar(1,n,f'c{i}') for i in range(n*n)]
    for r in range(n):m.AddAllDifferent(g[r*n:(r+1)*n])
    for c in range(n):m.AddAllDifferent(g[c::n])
    for cg in o['cages']:m.Add(sum(g[i] for i in cg['cells'])==cg['sum'])
    for gv in o.get('givens',[]):
        if isinstance(gv,dict):m.Add(g[gv.get('cell',gv.get('index'))]==gv.get('digit',gv.get('value')))
        else:m.Add(g[gv[0]]==gv[1])
    S=cpsat_all(m,g);assert len(S)==1,len(S);return ''.join(map(str,S[0]))
def inventory(o):
    import itertools
    from collections import defaultdict
    it=o['items'];cc=o['class_counts'];K=len(cc)
    combos=[]
    for k in range(K):
        L=[i for i in it if i['class']==k]
        combos.append([(sum(i['mass'] for i in c),sum(i['flux'] for i in c),tuple(i['id'] for i in c)) for c in itertools.combinations(L,cc[k])])
    print([len(c) for c in combos])
    def merge(A,B):return [(a[0]+b[0],a[1]+b[1],a[2]+b[2]) for a in A for b in B]
    # split to balance
    order=sorted(range(K),key=lambda k:len(combos[k]))
    left=[(0,0,())];right=[(0,0,())]
    for k in order:
        if len(left)<=len(right):left=merge(left,combos[k])
        else:right=merge(right,combos[k])
    idx=defaultdict(list)
    for m,f,ids in left:idx[(m,f)].append(ids)
    sols=[]
    for m,f,ids in right:
        for l in idx.get((o['total_mass']-m,o['total_flux']-f),[]):sols.append(sorted(l+ids))
    assert len(sols)==1,len(sols);return ','.join(sols[0])
def scans(o):
    from collections import Counter
    G=o['global'];out=[]
    for sc in sorted(o['scans'],key=lambda s:s['id']):
        best=None
        for P,sg in signed_perms():
            c=Counter()
            for q in sc['points']:
                t=[sg[i]*q[P[i]] for i in range(3)]
                for g in G:c[(g[0]-t[0],g[1]-t[1],g[2]-t[2])]+=1
            off,n=c.most_common(1)[0]
            if best is None or n>best[0]:best=(n,P,sg,off)
        assert best[0]==o['matching_points'],best[0]
        n,P,sg,off=best;out.append(f"{sc['id']}:"+','.join(map(str,list(P)+list(sg)+list(off))))
    return ';'.join(out)
def constellation(J):
    import itertools
    cat=J[0]['json']['stars'];pl=J[1]['json'];C={s[0]:complex(s[1],s[2]) for s in cat}
    F=[complex(*f) for f in pl['fiducials']];cand=pl['possible_fiducial_ids'];D=[complex(*d) for d in pl['detected_stars']]
    tol=pl['matching_tolerance'];lo,hi=pl['scale_bounds'];res=[]
    ids=list(C);arr=np.array([C[i] for i in ids])
    for refl in (False,True):
        g=(lambda z:z.conjugate()) if refl else (lambda z:z)
        for s0,s1 in itertools.permutations(cand,2):
            a=(F[1]-F[0])/(g(C[s1])-g(C[s0]))
            if not lo<=abs(a)<=hi:continue
            b=F[0]-a*g(C[s0]);mp=lambda z:a*g(z)+b
            fid=[s0,s1]
            for f in F[2:]:
                m=[s for s in cand if abs(mp(C[s])-f)<=tol*5 and s not in fid]
                if len(m)!=1:break
                fid.append(m[0])
            else:
                X=np.array([[g(C[s]),1] for s in fid]);Y=np.array(F)
                (a,b),*_=np.linalg.lstsq(X,Y,rcond=None)
                if not lo<=abs(a)<=hi:continue
                if max(abs(a*g(C[s])+b-f) for s,f in zip(fid,F))>tol:continue
                parr=a*(arr.conjugate() if refl else arr)+b
                gen=set()
                for d in D:
                    dist=np.abs(parr-d);k=int(np.argmin(dist))
                    if dist[k]<=tol:gen.add(ids[k])
                gen-=set(fid)
                res.append((len(gen),sorted(gen),sorted(fid),refl,abs(a)))
    res.sort(key=lambda r:-r[0]);print([(r[0],r[3],round(r[4],3)) for r in res[:5]])
    r=res[0];return ','.join(r[1])+'|'+','.join(r[2])
def mixedradix(o):
    import hashlib
    B=o['bases'];n=len(B)
    def digits(N):
        d=[]
        for b in B:d.append(N%b);N//=b
        return d
    perm={}
    for s in range(n):
        ok=[i for i in range(n) if all(digits(N)[i]==e[s] for N,e in o['probes'])]
        perm[s]=ok
    print(perm)
    # fallback majority
    P={s:max(range(n),key=lambda i:sum(digits(N)[i]==e[s] for N,e in o['probes'])) for s in range(n)}
    d=[0]*n
    for s in range(n):d[P[s]]=o['target'][s]
    N=0
    for i in reversed(range(n)):N=N*B[i]+d[i]
    s=str(N);print('mr hash',hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']);return s
def lanes(J):
    import base64,hashlib
    from collections import Counter
    card=J[0]['json'];W=card['width'];cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in card['calibration']]
    pos={};mask={}
    for c in range(W):
        (p,m),cnt=Counter((i,e[c]^o[i]) for o,e in cal for i in range(W)).most_common(1)[0]
        pos[c]=p;mask[c]=m
    L={int(d['name'].split('/')[-1].split('.')[0]):base64.b64decode(d['base64']) for d in J[1:]}
    n=len(L[0]);out=bytearray()
    for k in range(n):
        w=[0]*W
        for c in range(W):w[pos[c]]=L[c][k]^mask[c]
        out+=bytes(w)
    out=bytes(out[:card['size']]);print('lane sha',hashlib.sha256(out).hexdigest()==card['archive_sha256'],sorted(pos.values()));return out
def reorder32(J):
    import base64,zlib,hashlib
    card=J[0]['json'];recs=J[1]['json'];can=card['canonical_alphabet'];mp={}
    for ex in card['examples']:
        std=base64.b32encode(bytes.fromhex(ex['raw'])).decode().rstrip('=')
        for a,b in zip(ex['encoded'],std):
            assert mp.setdefault(a,b)==b
    print('alphabet coverage',len(mp))
    good={}
    for r in recs:
        if zlib.crc32(r['content'].encode())==r['crc32']:good[r['order']]=r['content']
    s=''.join(good[k] for k in sorted(good));t=''.join(mp[c] for c in s)
    t+='='*(-len(t)%8);out=base64.b32decode(t)[:card['size']]
    print('r32 sha',hashlib.sha256(out).hexdigest()==card['archive_sha256'],sorted(good));return out
def mincostflow(o):
    from ortools.graph.python import min_cost_flow
    m=min_cost_flow.SimpleMinCostFlow();E=o['edges'];n=o['nodes']
    arcs=[m.add_arc_with_capacity_and_unit_cost(a,b,c,w) for _,a,b,c,w in E]
    for v in range(n):m.set_node_supply(v,o['demand'] if v==0 else -o['demand'] if v==n-1 else 0)
    assert m.solve()==m.OPTIMAL
    fl=[(E[i][0],m.flow(a)) for i,a in enumerate(arcs) if m.flow(a)>0]
    return f'{m.optimal_cost()}|'+','.join(f'{i}:{f}' for i,f in sorted(fl))
def affine_transport(J):
    import base64,hashlib
    from collections import Counter
    cap=base64.b64decode([d for d in J if d['name'].endswith('.bin')][0]['base64']);card=[d for d in J if 'json' in d][0]['json']
    best=None
    for m in range(1,256,2):
        for b in range(256):
            g=sum((m*i+b)%256==o for i,o in card['calibration'])
            if best is None or g>best[0]:best=(g,m,b)
    g,m,b=best;mi=pow(m,-1,256);prev=card['initial_feedback'];out=bytearray()
    for o in cap:
        i=(mi*(o-b))%256;out.append(i^prev);prev=o
    out=bytes(out[:card['size']]);print('at sha',hashlib.sha256(out).hexdigest()==card['archive_sha256'],g);return out
def ghost(J):
    import random
    from collections import Counter
    cal=J[0]['json'];A=J[1]['json'];B=J[2]['json'];q=cal['quantum']
    perm=labelperm([{'canonical':p['canonical'],'exported':p['sensor_b']} for p in cal['feature_pairs']])
    gb=max(((sum((g*c['level']+b)//q*q==c['reading'] for c in cal['gain_calibration']),g,b) for g in cal['gain_options'] for b in range(cal['bias_bounds'][0],cal['bias_bounds'][1]+1)))
    print('gain',gb,len(cal['gain_calibration']));_,gain,bias=gb
    R=A['rows'];X=np.array([[1]+r['features'] for r in R],float);y=np.array([r['reading'] for r in R],float)
    rng=random.Random(0);models={}
    for _ in range(20000):
        S=rng.sample(range(len(R)),9)
        try:w=np.linalg.solve(X[S],y[S])
        except np.linalg.LinAlgError:continue
        wr=np.round(w)
        if np.abs(w-wr).max()>1e-6 or np.abs(wr).max()>27:continue
        inl=frozenset(np.nonzero(np.abs(X@wr-y)<1e-9)[0])
        if len(inl)>=15:models[tuple(int(v) for v in wr)]=inl
    print({k:len(v) for k,v in models.items()})
    res=[]
    for w,inl in models.items():
        if len(R)-len(inl)!=A['bad_count']:continue
        badB=[]
        for r in B['rows']:
            xc=[0]*8
            for s,c in enumerate(perm):xc[c]=r['features'][s]
            mv=w[0]+sum(a*b for a,b in zip(w[1:],xc))
            if (gain*mv+bias)//q*q!=r['reading']:badB.append(r['id'])
        print('model',w,'badB',len(badB))
        if len(badB)==B['bad_count']:
            badA=[R[i]['id'] for i in range(len(R)) if i not in inl]
            res.append(','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{gain},{bias}|'+','.join(sorted(badA+badB)))
    assert len(res)==1;return res[0]
def dendrite(o):
    from collections import Counter,defaultdict
    reps=defaultdict(list)
    for a,b,h in o['replicates']:reps[tuple(sorted((a,b)))].append(h)
    D={k:Counter(v).most_common(1)[0][0] for k,v in reps.items()}
    leaves=o['leaves'];cl={l:frozenset([l]) for l in leaves};merges=[]
    for (a,b),h in sorted(D.items(),key=lambda kv:kv[1]):
        if cl[a]!=cl[b]:
            new=cl[a]|cl[b]
            for l in new:cl[l]=new
            merges.append((h,new))
    hs=[h for h,_ in merges];assert len(set(hs))==len(hs)==len(leaves)-1,(len(hs),len(set(hs)))
    # verify ultrametric consistency
    return ';'.join(f'{h}:'+','.join(sorted(s)) for h,s in merges)
def severance(o):
    import itertools
    n=o['vertices'];k=o['left_size'];E=o['edges'];Q=o.get('quotas',o.get('groups',[]))
    W=np.zeros((n,n),int)
    for a,b,w in E:W[a,b]+=w;W[b,a]+=w
    deg=W.sum(1);best=None
    qs=[(set(q['vertices'] if isinstance(q,dict) else q[0]),q['left_count']) for q in Q]
    for rest in itertools.combinations(range(1,n),k-1):
        L=(0,)+rest;Ls=set(L)
        if any(len(Ls&vs)!=c for vs,c in qs):continue
        idx=np.array(L);cut=deg[idx].sum()-W[np.ix_(idx,idx)].sum()
        if best is None or cut<best[0]:best=(cut,L)
    return f'{best[0]}|'+','.join(map(str,best[1]))
def gates_infer(o):
    lo,hi=o['period_range'];res={}
    for g in o['gates']:
        cands=[]
        for p in range(lo,hi+1):
            for a in range(p):
                for s in range(1,p):
                    bad=sum(((t-a)%p<s)!=bool(v) for t,v in g['observations'])
                    if bad==g['faults']:cands.append((p,a,s))
        assert len(cands)==1,(g['gate'],cands);res[g['gate']]=cands[0]
    return res
def route(o,gatefn,ncolors=4):
    import sys;sys.setrecursionlimit(10000)
    nodes=o['nodes'];start,end=nodes[0],nodes[-1];cp1,cp2=o['checkpoints']
    out={}
    for e in o['edges']:out.setdefault(e[1],[]).append(e)
    best=[None]
    def wait(e,t):
        for d in range(0,200):
            if gatefn(e,t+d):return t+d
        return None
    def go(v,t,en,rk,cols,last,toll,path,epath,cpstate):
        if v==end:
            if cpstate<2 or len(cols)<ncolors:return
            # voucher choice: edges after cp1 index of permit color
            i1=path.index(cp1)
            vc=[e for e in epath[i1:] if e[7]==o['permit_color']]
            if not vc:return
            ve=max(vc,key=lambda e:(min(e[3],o['permit_discount']),[-ord(c) for c in e[0]]))
            disc=min(ve[3],o['permit_discount']);vc_best=sorted([e for e in vc if min(e[3],o['permit_discount'])==disc],key=lambda e:e[0])[0]
            key=(toll-disc,t,path[:],vc_best[0])
            if best[0] is None or key<best[0]:best[0]=key
            return
        for e in out.get(v,[]):
            w=e[2]
            if cpstate==0 and w==cp2:continue
            td=wait(e,t)
            if td is None:continue
            ta=td+e[4];ne=en+e[5];nr=rk+e[6]
            if ta>o['deadline'] or ne>o['energy'] or nr>o['risk']:continue
            fee=0 if last is None or last==e[7] else o['change_fee']
            ns=cpstate+(1 if (cpstate==0 and w==cp1) or (cpstate==1 and w==cp2) else 0)
            if cpstate==0 and w==cp1:ns=1
            elif cpstate==1 and w==cp2:ns=2
            else:ns=cpstate
            path.append(w);epath.append(e)
            go(w,ta,ne,nr,cols|{e[7]},e[7],toll+e[3]+fee,path,epath,ns)
            path.pop();epath.pop()
    go(start,0,0,0,frozenset(),None,0,[start],[],0)
    toll,t,path,vid=best[0]
    return '>'.join(path)+f'|{vid}|{toll}|{t}'
def route(o,gatefn,ncolors=4,verbose=False):
    nodes=o['nodes'];start,end=nodes[0],nodes[-1];cp1,cp2=o['checkpoints'];pc=o['permit_color'];PD=o['permit_discount']
    out={}
    for e in o['edges']:out.setdefault(e[1],[]).append(e)
    order=sorted(nodes,key=lambda n:int(n[1:]))
    def wait(e,t):
        for d in range(0,500):
            if gatefn(e,t+d):return t+d
    # label: (toll,disc,discid,t,en,rk,cols,last,cps,path)
    L={n:{} for n in nodes}
    L[start][(frozenset(),None,0)]=[(0,0,'',0,0,0,(start,))]
    def dom(A,B):
        if A[3]>B[3] or A[4]>B[4] or A[5]>B[5] or A[1]<B[1]:return False
        if A[0]<B[0]:return True
        if A[0]==B[0] and A[6]<=B[6]:return True
        return False
    def add(n,key,lab):
        lst=L[n].setdefault(key,[])
        for x in lst:
            if dom(x,lab):return
        lst[:]=[x for x in lst if not dom(lab,x)];lst.append(lab)
    for v in order:
        if v==end:break
        for key,labs in L[v].items():
            cols,last,cps=key
            for lab in labs:
                toll,disc,did,t,en,rk,path=lab
                for e in out.get(v,[]):
                    w=e[2]
                    if cps==0 and w==cp2:continue
                    td=wait(e,t)
                    if td is None:continue
                    ta=td+e[4];ne=en+e[5];nr=rk+e[6]
                    if ta>o['deadline'] or ne>o['energy'] or nr>o['risk']:continue
                    fee=0 if last is None or last==e[7] else o['change_fee']
                    nd,nid=disc,did
                    if cps>=1 and e[7]==pc:
                        dd=min(e[3],PD)
                        if dd>nd or (dd==nd and (nid=='' or e[0]<nid)):nd,nid=dd,e[0]
                    ns=1 if (cps==0 and w==cp1) else 2 if (cps==1 and w==cp2) else cps
                    add(w,(cols|{e[7]},e[7],ns),(toll+e[3]+fee,nd,nid,ta,ne,nr,path+(w,)))
    best=None
    for (cols,last,cps),labs in L[end].items():
        if cps<2 or len(cols)<ncolors:continue
        for toll,disc,did,t,en,rk,path in labs:
            if not did:continue
            k=(toll-disc,t,path,did)
            if best is None or k<best:best=k
    toll,t,path,vid=best
    return '>'.join(path)+f'|{vid}|{toll}|{t}'
def rig_dispatch(o):
    jobs=o['jobs'];crews=o['crews'];F=o['fees'];IT=o['initial_travel'];TT=o['transfer_time'];TF=o['transfer_fee'];tc=o['travel_charge']
    nJ=len(jobs);opts=[]
    for ci,c in enumerate(crews):
        L=[]
        for a in range(nJ):
            for b in range(nJ):
                if a==b or F[ci][a] is None or F[ci][b] is None:continue
                ja,jb=jobs[a],jobs[b]
                s1=max(ja['earliest'],c['ready']+IT[ci][a]);f1=s1+ja['duration']
                if f1>ja['latest_finish']:continue
                s2=max(jb['earliest'],f1+TT[a][b]);f2=s2+jb['duration']
                if f2>jb['latest_finish']:continue
                cost=F[ci][a]+F[ci][b]+TF[a][b]+IT[ci][a]*tc
                rig=set()
                if ja['equipment']:rig|=set(range(s1,f1))
                if jb['equipment']:rig|=set(range(s2,f2))
                L.append(((ja['id'],jb['id']),cost,(1<<a)|(1<<b),frozenset(rig)))
        L.sort(key=lambda x:x[0]);opts.append(L)
    best=[10**18,None];sel=[]
    n=len(crews)
    def go(i,used,rig,cost):
        if i==n:
            if cost<best[0]:best[:]=[cost,sel[:]]
            return
        lb=cost
        for k in range(i,n):
            m=[x[1] for x in opts[k] if not x[2]&used]
            if not m:return
            lb+=min(m)
        if lb>=best[0]:return
        for pr,c,mask,rg in opts[i]:
            if mask&used or rg&rig:continue
            sel.append(pr);go(i+1,used|mask,rig|rg,cost+c);sel.pop()
    go(0,0,frozenset(),0)
    return '|'.join(f"{c['id']}:{a}>{b}" for c,(a,b) in zip(crews,best[1]))+f'|{best[0]}'
def affine_mod_robust(o):
    import random,hashlib
    p=o['p'];P=o['probes'];n=len(P[0][0]);rng=random.Random(0);rows=[]
    for i in range(n):
        best=None
        for _ in range(2000):
            S=rng.sample(P,n+1)
            w=solvemod([x+[1] for x,_ in S],[y[i] for _,y in S],p)
            if w is None:continue
            g=sum((sum(a*b for a,b in zip(w,x+[1]))-y[i])%p==0 for x,y in P)
            if best is None or g>best[0]:best=(g,w)
            if g>=len(P)-5:break
        rows.append(best[1])
    M=[r[:n] for r in rows];b=[r[n] for r in rows];Mi=matinv_mod(M,p);msg=[]
    for y in o['target']:
        d=[(a-c)%p for a,c in zip(y,b)];msg+=[sum(Mi[i][j]*d[j] for j in range(n))%p for i in range(n)]
    while msg and msg[-1]==0:msg.pop()
    s=bytes(msg).decode();print('cr hash',hashlib.sha256(s.encode()).hexdigest()==o['answer_sha256']);return s
def causal(o,limit=2000000):
    from ortools.sat.python import cp_model
    import zlib
    ev=o['events'];n=len(ev);m=cp_model.CpModel();P={e:m.NewIntVar(0,n-1,e) for e in ev}
    m.AddAllDifferent(list(P.values()))
    for a,b in o['precedence']:m.Add(P[a]<P[b])
    for g in o['groups']:
        mem=g['members'];rk={x:i+1 for i,x in enumerate(sorted(mem))}
        m.Add(sum(P[x] for x in mem)==g['slot_sum']);m.Add(sum(rk[x]*P[x] for x in mem)==g['weighted'])
    class CB(cp_model.CpSolverSolutionCallback):
        def __init__(s):super().__init__();s.hit=[];s.n=0
        def on_solution_callback(s):
            s.n+=1;order=sorted(ev,key=lambda e:s.Value(P[e]));t=','.join(order)
            if zlib.crc32(t.encode())==o['order_crc32']:s.hit.append(t)
            if s.n>=limit:s.StopSearch()
    sv=cp_model.CpSolver();sv.parameters.enumerate_all_solutions=True;cb=CB();sv.Solve(m,cb)
    print('causal sols',cb.n,len(cb.hit));assert len(cb.hit)==1;return cb.hit[0]
def nonogram_missing(o):
    from ortools.sat.python import cp_model
    N=o['size'];m=cp_model.CpModel();X=[[m.NewBoolVar(f'x{r}_{c}') for c in range(N)] for r in range(N)]
    def line(cells,clue):
        runs=clue['runs'];k=len(runs)
        m.Add(sum(cells)==clue['total'])
        if k==0:return
        L=[m.NewIntVar(1,N,'') if r is None else r for r in runs]
        S=[m.NewIntVar(0,N-1,'') for _ in runs]
        m.Add(sum(L)==clue['total'])
        for i in range(k-1):m.Add(S[i+1]>=S[i]+L[i]+1)
        m.Add(S[-1]+L[-1]<=N)
        for j in range(N):
            bs=[]
            for i in range(k):
                b=m.NewBoolVar('');ge=m.NewBoolVar('');lt=m.NewBoolVar('')
                m.Add(S[i]<=j).OnlyEnforceIf(ge);m.Add(S[i]>j).OnlyEnforceIf(ge.Not())
                m.Add(S[i]+L[i]>j).OnlyEnforceIf(lt);m.Add(S[i]+L[i]<=j).OnlyEnforceIf(lt.Not())
                m.AddBoolAnd([ge,lt]).OnlyEnforceIf(b);m.AddBoolOr([ge.Not(),lt.Not()]).OnlyEnforceIf(b.Not())
                bs.append(b)
            m.Add(cells[j]==sum(bs))
    for r in range(N):line(X[r],o['rows'][r])
    for c in range(N):line([X[r][c] for r in range(N)],o['columns'][c])
    h=N//2;q=o['quadrants']
    for qi,(r0,c0) in enumerate(((0,0),(0,h),(h,0),(h,h))):m.Add(sum(X[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h))==q[qi])
    m.Add(sum(X[i][i] for i in range(N))==o['diagonals'][0]);m.Add(sum(X[i][N-1-i] for i in range(N))==o['diagonals'][1])
    flat=[v for row in X for v in row];S=cpsat_all(m,flat,limit=2);assert len(S)==1,len(S)
    return ''.join(map(str,S[0]))
def unglossed(J):
    import zlib
    lex=J[0]['json'];lng=J[1]['json'];lo,hi=lex['minimum_lexeme_length'],lex['maximum_lexeme_length'];syms=lex['symbols']
    ex=[(e['gloss'],e['encoded']) for e in lex['examples']]
    cand={s:None for s in syms}
    def splits(g,enc):
        out=[]
        for la in range(lo,hi+1):
            for lb in range(lo,hi+1):
                lc=len(enc)-la-lb
                if lo<=lc<=hi:out.append((enc[:la],enc[la:la+lb],enc[la+lb:]))
        return out
    changed=True
    while changed:
        changed=False
        for g,enc in ex:
            opts=[t for t in splits(g,enc) if all(cand[g[i]] is None or t[i] in cand[g[i]] for i in range(3))
                  and all(t[i]==t[j] for i in range(3) for j in range(3) if g[i]==g[j])]
            for i in range(3):
                s=set(t[i] for t in opts)
                if cand[g[i]] is None or s<cand[g[i]]:
                    cand[g[i]]=s if cand[g[i]] is None else cand[g[i]]&s;changed=True
    amb={s:c for s,c in cand.items() if c is None or len(c)!=1};print('ambiguous',amb)
    code={s:list(c)[0] for s,c in cand.items()}
    inv={v:k for k,v in code.items()};enc=lng['encoded'];out='';i=0
    while i<len(enc):
        for l in range(lo,hi+1):
            if enc[i:i+l] in inv:out+=inv[enc[i:i+l]];i+=l;break
        else:raise Exception('decode fail')
    print('count',len(out)==lng['symbol_count'],'crc',zlib.crc32(out.encode())==lng['crc32'])
    return out+'|'+','.join(code[s] for s in syms)
def triangulate(o):
    W=o['diagonal_cost'];n=o['vertices'];INF=float('inf')
    w=lambda i,j:0 if (j-i)%n in (1,n-1) else W[i][j]
    C=[[0]*n for _ in range(n)];cnt=[[1]*n for _ in range(n)];K=[[None]*n for _ in range(n)]
    for ln in range(2,n):
        for i in range(n-ln):
            j=i+ln;best=INF;c=0
            for k in range(i+1,j):
                v=C[i][k]+C[k][j]+(w(i,k) if k-i>1 else 0)+(w(k,j) if j-k>1 else 0)
                if v<best:best=v;c=cnt[i][k]*cnt[k][j];K[i][j]=k
                elif v==best:c+=cnt[i][k]*cnt[k][j]
            C[i][j]=best;cnt[i][j]=c
    print('triang optimal count',cnt[0][n-1])
    D=[]
    def rec(i,j):
        if j-i<2:return
        k=K[i][j]
        if k-i>1:D.append((i,k))
        if j-k>1:D.append((k,j))
        rec(i,k);rec(k,j)
    rec(0,n-1);D.sort()
    assert len(D)==n-3
    return f'{C[0][n-1]}|'+','.join(f'{a}-{b}' for a,b in D)
def blackout(P):
    G=gates_infer(P[0]['json'])
    r=route(P[1]['json'],lambda e,t:(t-G[e[8]][1])%G[e[8]][0]<G[e[8]][2])
    return ';'.join(f'{k}:{p},{q},{s}' for k,(p,q,s) in sorted(G.items()))+'|'+r
def reldatum(P):
    T,bt,st,found=datum(P)
    br=P[0]['json'];lo,hi=br['bounds']
    tb=[B for B,g in found.items() if len(g)==br['genuine_ranges'] and all(lo<=v<=hi for v in B)];assert len(tb)==1
    tb=tb[0];tg=found[tb]
    return f'{tb[0]},{tb[1]},{tb[2]}|'+','.join(bt)+'|'+','.join(sorted(s for s,_,_ in st if s not in tg))
