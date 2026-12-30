import re,json,html,hashlib,random,collections,itertools
def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def polyform(title,text,obs):
    j=obs['foundry.json'] if 'foundry.json' in obs else list(obs.values())[0]
    W,H=j['width'],j['height']; holes={tuple(h) for h in j['holes']}
    cells=[(x,y) for y in range(H) for x in range(W) if (x,y) not in holes]
    anchors={k:tuple(v) for k,v in j['anchors'].items()}
    pl={}
    for pid,sh in j['pieces'].items():
        ors=set()
        g=[tuple(c) for c in sh]
        for f in (1,-1):
            h=[(f*x,y) for x,y in g]
            for r in range(4):
                mx=min(x for x,y in h);my=min(y for x,y in h)
                ors.add(frozenset((x-mx,y-my) for x,y in h)); h=[(-y,x) for x,y in h]
        for o in ors:
            for dx in range(W):
                for dy in range(H):
                    c=frozenset((x+dx,y+dy) for x,y in o)
                    if all(0<=x<W and 0<=y<H and (x,y) not in holes for x,y in c) and anchors[pid] in c \
                       and not any(a in c for k,a in anchors.items() if k!=pid):
                        pl[(pid,c)]=[pid,*c]
    X=collections.defaultdict(set)
    for k,v in pl.items():
        for it in v: X[it].add(k)
    sols=[]
    def rec(X,sel):
        if len(sols)>1: return
        if not X: sols.append(sel); return
        c=min(X,key=lambda i:len(X[i]))
        for row in list(X[c]):
            removed=set(pl[row]); dead=set()
            for it in removed: dead|=X[it]
            Y={i:s-dead for i,s in X.items() if i not in removed}
            rec(Y,sel+[row])
    full={i:set(X[i]) for i in cells+list(j['pieces'])}
    rec(full,[])
    assert len(sols)==1,len(sols)
    d=dict(sols[0])
    return '|'.join(f"{k}:"+','.join(f"{x}.{y}" for x,y in sorted(d[k],key=lambda c:(c[1],c[0]))) for k in sorted(d))

def roads(title,text,obs):
    j=list(obs.values())[0]; C=j['constraints']
    nodes=sorted({c[0] for c in C}|{c[1] for c in C})
    adj=collections.defaultdict(list)
    for a,b,d in C: adj[a].append((b,d)); adj[b].append((a,-d))
    rng=random.Random(1)
    for t in range(200000):
        pos={rng.choice(nodes):0}
        while len(pos)<len(nodes):
            fr=[(n,m,d) for n in pos for m,d in adj[n] if m not in pos]
            n,m,d=rng.choice(fr); pos[m]=pos[n]+d
        bad=sum(pos[b]-pos[a]!=d for a,b,d in C)
        if bad<=6:
            for sg in (1,-1):
                ans=','.join(sorted(nodes,key=lambda n:sg*pos[n]))
                if sha(ans)==j['answer_sha256']: return ans
    raise Exception('roads')
SOLVERS={'Polyform Foundry':polyform,'Signed Road Register':roads}

from ortools.sat.python import cp_model
def cpsolve(m,t=600):
    s=cp_model.CpSolver(); s.parameters.num_workers=8; s.parameters.max_time_in_seconds=t
    r=s.Solve(m); assert r in (cp_model.OPTIMAL,cp_model.FEASIBLE),s.StatusName(r); return s

def line_auto(m,cells,runs,total):
    n=len(cells); tr=[]; st=0; gap=0; nxt=1
    tr.append((0,0,0)); cur=0; finals=[]
    for i,r in enumerate(runs):
        # cur: state before run (may loop on 0)
        if r is None:
            a=nxt;nxt+=1; tr.append((cur,1,a)); tr.append((a,1,a)); end=a
        else:
            p=cur
            for _ in range(r):
                tr.append((p,1,nxt)); p=nxt; nxt+=1
            end=p
        if i<len(runs)-1:
            g=nxt;nxt+=1; tr.append((end,0,g)); tr.append((g,0,g)); cur=g
        else:
            g=nxt;nxt+=1; tr.append((end,0,g)); tr.append((g,0,g)); finals=[end,g]
    if not runs: finals=[0]
    m.AddAutomaton(cells,0,finals,tr)
    m.Add(sum(cells)==total)

def nonogram(title,text,obs):
    j=obs['damaged-clues.json']; n=j['size']
    m=cp_model.CpModel(); g=[[m.NewBoolVar('') for x in range(n)] for y in range(n)]
    for y,c in enumerate(j['rows']): line_auto(m,g[y],c['runs'],c['total'])
    for x,c in enumerate(j['columns']): line_auto(m,[g[y][x] for y in range(n)],c['runs'],c['total'])
    h=n//2; q=j['quadrants']
    for k,(ys,xs) in enumerate([(0,0),(0,h),(h,0),(h,h)]):
        m.Add(sum(g[y][x] for y in range(ys,ys+h) for x in range(xs,xs+h))==q[k])
    m.Add(sum(g[i][i] for i in range(n))==j['diagonals'][0]); m.Add(sum(g[i][n-1-i] for i in range(n))==j['diagonals'][1])
    s=cpsolve(m)
    return ''.join(str(s.Value(v)) for r in g for v in r)
SOLVERS['Ivory Mosaic: Missing Runs']=nonogram

def budget(title,text,obs):
    j=obs['budgets.json']; I=sorted(j['items'],key=lambda i:i['id']); B=j['budgets']
    def build(fix):
        m=cp_model.CpModel(); v=[m.NewBoolVar('') for _ in I]
        for d in range(3): m.Add(sum(v[k]*it['costs'][d] for k,it in enumerate(I))<=B[d])
        for k,b in fix.items(): m.Add(v[k]==b)
        return m,v,sum(v[k]*it['value'] for k,it in enumerate(I))
    m,v,o=build({}); m.Maximize(o); best=int(cpsolve(m).ObjectiveValue())
    fix={}
    for k in range(len(I)):
        m,v,o=build({**fix,k:1}); m.Add(o==best)
        fix[k]=1 if cp_model.CpSolver().Solve(m) in (cp_model.OPTIMAL,cp_model.FEASIBLE) else 0
    return f"{best}|"+','.join(it['id'] for k,it in enumerate(I) if fix[k])
SOLVERS['Threefold Budget']=budget

def stable(title,text,obs):
    j=obs['preferences.json'];L=j['left_preferences'];R=j['right_preferences'];C=j['costs'];n=len(L)
    lr=[{v:i for i,v in enumerate(p)} for p in L]; rr=[{v:i for i,v in enumerate(p)} for p in R]
    best=None
    for p in itertools.permutations(range(n)):
        inv=[0]*n
        for l,r in enumerate(p): inv[r]=l
        if any(rr[r][l]<rr[r][inv[r]] for l in range(n) for r in L[l][:lr[l][p[l]]]): continue
        k=(sum(C[l][p[l]] for l in range(n)),p)
        if best is None or k<best: best=k
    return f"{best[0]}|"+','.join(map(str,best[1]))
SOLVERS['Mutual Preference']=stable

def dendrite(title,text,obs):
    j=obs['echo-ranges.json']; v=collections.defaultdict(list)
    for a,b,h in j['replicates']: v[frozenset((a,b))].append(h)
    D={k:sorted(x)[len(x)//2] for k,x in v.items()}
    assert all(collections.Counter(v[k])[D[k]]>=5 for k in D)
    cl={l:{l} for l in j['leaves']}; out=[]
    for k,h in sorted(D.items(),key=lambda t:t[1]):
        a,b=tuple(k)
        if cl[a] is not cl[b]:
            assert all(D[frozenset((x,y))]==h for x in cl[a] for y in cl[b])
            u=cl[a]|cl[b]
            for x in u: cl[x]=u
            out.append(f"{h}:"+','.join(sorted(u)))
    assert len(out)==len(j['leaves'])-1
    return ';'.join(out)
SOLVERS['Hidden Dendrite']=dendrite

import zlib
class Enum(cp_model.CpSolverSolutionCallback):
    def __init__(s,f): super().__init__(); s.f=f; s.found=[]
    def on_solution_callback(s):
        r=s.f(s)
        if r is not None: s.found.append(r); s.StopSearch()
def cpenum(m,f,t=900):
    s=cp_model.CpSolver(); s.parameters.enumerate_all_solutions=True; s.parameters.max_time_in_seconds=t
    cb=Enum(f); r=s.Solve(m,cb); assert cb.found,s.StatusName(r); return cb.found[0]

def causal(title,text,obs):
    j=obs['chronology.json'];E=j['events'];n=len(E)
    m=cp_model.CpModel(); p={e:m.NewIntVar(0,n-1,e) for e in E}
    m.AddAllDifferent(list(p.values()))
    for a,b in j['precedence']: m.Add(p[a]<p[b])
    for g in j['groups']:
        M=g['members']; m.Add(sum(p[e] for e in M)==g['slot_sum'])
        m.Add(sum((r+1)*p[e] for r,e in enumerate(sorted(M)))==g['weighted'])
    def f(s):
        o=','.join(sorted(E,key=lambda e:s.Value(p[e])))
        return o if zlib.crc32(o.encode())==j['order_crc32'] else None
    return cpenum(m,f)
SOLVERS['Causal Order']=causal

def landmarks(title,text,obs):
    j=obs['observations.json'];B=j['base'];P={tuple(p) for p in j['plate']}
    for s in (2,3,4,5):
        for sw in (0,1):
            for a in (1,-1):
                for b in (1,-1):
                    T=[(s*a*(y if sw else x),s*b*(x if sw else y)) for _,x,y in B]
                    c=collections.Counter((p[0]-t[0],p[1]-t[1]) for p in P for t in T)
                    (dx,dy),k=c.most_common(1)[0]
                    if k>=22:
                        ans=','.join(sorted(B[i][0] for i,t in enumerate(T) if (t[0]+dx,t[1]+dy) in P))
                        if sha(ans)==j['answer_sha256']: return ans
    raise Exception('lm')
SOLVERS['Anonymous Landmarks']=landmarks

def fracture(title,text,obs):
    j=obs['polygon.json'];n=j['vertices'];W=j['diagonal_cost']
    D={(i,i+1):(0,()) for i in range(n-1)}
    for L in range(2,n):
        for i in range(n-L):
            k=i+L; best=None
            for m in range(i+1,k):
                c=D[i,m][0]+D[m,k][0]; d=list(D[i,m][1]+D[m,k][1])
                for a,b in ((i,m),(m,k)):
                    if b-a>1: c+=W[a][b]; d.append((a,b))
                cand=(c,tuple(sorted(d)))
                if best is None or cand<best: best=cand
            D[i,k]=best
    c,d=D[0,n-1]; assert len(d)==n-3
    return f"{c}|"+','.join(f"{a}-{b}" for a,b in d)
SOLVERS['Fracture Plane']=fracture

def grammar(title,text,obs):
    j=obs['parallel-corpus.json']; ex=j['examples']
    q=[v for k,v in j.items() if k!='examples'][0]
    order={'past':('O','V','S'),'present':('S','O','V'),'future':('V','S','O')}
    verbs={};vsuf={};nouns={};stems={};pre={'S':set(),'O':set()}
    for e in ex:
        w=dict(zip(order[e['gloss'][5]],e['utterance'].split()))
        s,sn,v,o,on,t=e['gloss']
        vsuf.setdefault(t,set()).add(w['V'][-2:]); 
        if v!='?': assert verbs.setdefault(w['V'][:-2],v)==v
        for role,lem,num in (('S',s,sn),('O',o,on)):
            x=w[role];pre[role].add(x[:2]);m=x[2:]
            if lem!='?':
                assert nouns.setdefault(m,(lem,num))==(lem,num),(x,lem,num,nouns[m])
                suf={'one':'il','many':'vor'}[num]
                if m.endswith(suf): stems[m[:-len(suf)]]=lem
    print(vsuf,pre,file=__import__('sys').stderr)
    suf2t={x:t for t,v in vsuf.items() for x in v}
    out=[]
    for u in q:
        u=u['utterance'] if isinstance(u,dict) else u
        ws=u.split(); c=[]
        for t,o in order.items():
            w=dict(zip(o,ws))
            if w['V'][-2:] in vsuf[t] and w['S'][:2] in pre['S'] and w['O'][:2] in pre['O']: c.append((t,w))
        assert len(c)==1,(u,c)
        t,w=c[0]; res={}
        for r in 'SO':
            m=w[r][2:]
            if m in nouns: res[r]=nouns[m]
            elif m.endswith('il') and m[:-2] in stems: res[r]=(stems[m[:-2]],'one')
            elif m.endswith('vor') and m[:-3] in stems: res[r]=(stems[m[:-3]],'many')
            else: raise Exception(('noun',u,m))
        out.append('-'.join([*res['S'],verbs[w['V'][:-2]],*res['O'],t]))
    return '|'.join(out).lower()
SOLVERS['Sable Grammar: Fractured Dialects']=grammar

def inventory(title,text,obs):
    j=obs['inventory.json'];I=j['items']; a=next(v for k,v in j.items() if k!='items')
    rest={k:v for k,v in j.items() if k!='items'}
    print(rest.keys(),str(rest)[:300])
    a=a if isinstance(a,dict) else rest
    M=a.get('total_mass',a.get('mass'));F=a.get('total_flux',a.get('flux'))
    C=a.get('class_counts',a.get('counts'))
    C=[C[str(i)] for i in range(5)] if isinstance(C,dict) else C
    def half(items):
        L=[(0,0,(0,)*5,())]
        for it in items:
            c=it['class']
            L+=[(m+it['mass'],f+it['flux'],k[:c]+(k[c]+1,)+k[c+1:],s+(it['id'],)) for m,f,k,s in L]
        return L
    h=len(I)//2
    d=collections.defaultdict(list)
    for m,f,k,s in half(I[:h]): d[m,f,k].append(s)
    sols=[]
    for m,f,k,s in half(I[h:]):
        for t in d.get((M-m,F-f,tuple(C[i]-k[i] for i in range(5))),[]): sols.append(sorted(s+t))
    assert len(sols)==1,len(sols)
    return ','.join(sols[0])
SOLVERS['Twofold Inventory']=inventory

def severance(title,text,obs):
    j=obs['partition.json'];n=j['vertices'];best=None
    for c in itertools.combinations(range(1,n),j['left_size']-1):
        L=(0,)+c; s=set(L)
        if any(len(s&set(q['vertices']))!=q['left_count'] for q in j['quotas']): continue
        k=(sum(w for a,b,w in j['edges'] if (a in s)!=(b in s)),L)
        if best is None or k<best: best=k
    return f"{best[0]}|"+','.join(map(str,best[1]))
SOLVERS['Balanced Severance']=severance

def transit(title,text,obs):
    j=obs['network.json'];N=j['nodes'];out=collections.defaultdict(list)
    for e in j['edges']: assert e[1]<e[2]; out[e[1]].append(e)
    cps=j['checkpoints'];colors={e[7] for e in j['edges']}
    lab=collections.defaultdict(list)  # node -> state -> front
    lab[N[0]]={(None,0,0,False):[(0,0,0,0,(N[0],),'')]}
    store=collections.defaultdict(dict); store[N[0]]=lab[N[0]]
    def add(node,key,l):
        F=store[node].setdefault(key,[])
        def dom(a,b): return a[1]<=b[1] and a[2]<=b[2] and a[3]<=b[3] and (a[0]<b[0] or (a[0]==b[0] and (a[4],a[5])<=(b[4],b[5])))
        if any(dom(a,l) for a in F): return
        F[:]=[a for a in F if not dom(l,a)]+[l]
    for u in N[:-1]:
        for (col,mask,cp,used),F in list(store[u].items()):
            for c,t,en,rk,path,vid in F:
                for eid,o,d,toll,dur,ee,r,ec,per,ph,sp in out[u]:
                    td=t
                    while (td-ph)%per>=sp: td+=1
                    t2,e2,r2=td+dur,en+ee,rk+r
                    if t2>j['deadline'] or e2>j['energy'] or r2>j['risk']: continue
                    fee=j['change_fee'] if col is not None and col!=ec else 0
                    cp2=cp+(1 if cp<len(cps) and d==cps[cp] else 0)
                    if d in cps and cp<len(cps) and d==cps[1-0] and cp==0: pass
                    key=(ec,mask|1<<ec,cp2)
                    add(d,(*key,used),(c+toll+fee,t2,e2,r2,path+(d,),vid))
                    if not used and cp>=1 and ec==j['permit_color']:
                        add(d,(*key,True),(c+max(0,toll-j['permit_discount'])+fee,t2,e2,r2,path+(d,),eid))
    full=sum(1<<c for c in colors)
    best=min((c,t,p,v) for (col,mask,cp,used),F in store[N[-1]].items() if mask==full and cp==2 and used for c,t,en,rk,p,v in F)
    return f"{'>'.join(best[2])}|{best[3]}|{best[0]}|{best[1]}"
SOLVERS['Violet Transit: Curfew Network']=transit

def walking(title,text,obs):
    j=obs['observations.json'];B=j['base'];mv=j['moves'];ob=j['observations'];H=len(B);W=len(B[0])
    print(len(mv),len(ob),[k for k in j])
    sols=set()
    dirs=[(0,-1),(1,0),(0,1),(-1,0)]
    for rot in range(4):
        for f in (1,-1):
            D=[dirs[(rot+f*s)%4] for s in range(4)]
            path=[(0,0)]
            for m in mv: path.append((path[-1][0]+D[m][0],path[-1][1]+D[m][1]))
            pts=path if len(ob)==len(path) else path[1:]
            for y in range(H):
                for x in range(W):
                    if all(0<=x+a<W and 0<=y+b<H for a,b in path) and sum(B[y+b][x+a]!=o for (a,b),o in zip(pts,ob))==7:
                        sols.add((x,y,x+path[-1][0],y+path[-1][1]))
    assert len(sols)==1,sols
    a,b,c,d=sols.pop(); return f"{a},{b}|{c},{d}"
SOLVERS['Walking Survey']=walking

import functools
def itinerary(title,text,obs):
    j=obs['itinerary.json'];C=j['costs'];n=len(C);P=j['precedence']
    end=n-1
    @functools.lru_cache(None)
    def go(u,mask):
        if mask==(1<<n)-1: return (0,(u,)) if u==end else None
        if u==end: return None
        best=None
        for v in range(n):
            if mask>>v&1 or C[u][v] is None or any(b==v and not mask>>a&1 for a,b in P): continue
            r=go(v,mask|1<<v)
            if r:
                c=(C[u][v]+r[0],(u,)+r[1])
                if best is None or c<best: best=c
        return best
    c,p=go(0,1)
    return f"{c}|"+','.join(map(str,p))
SOLVERS['Single-Pass Itinerary']=itinerary

import numpy as np
def constellation(title,text,obs):
    cat=obs['catalog.json']['stars'];p=obs['plate.json'];ids=[c[0] for c in cat]
    Z=np.array([c[1]+1j*c[2] for c in cat]);idx={s:i for i,s in enumerate(ids)}
    Fd=np.array([complex(*f[-2:]) for f in p['fiducials']]);Dd=np.array([complex(*f[-2:]) for f in p['detected_stars']])
    cand=[idx[s] for s in p['possible_fiducial_ids']];lo,hi=p['scale_bounds'];tol=p['matching_tolerance']
    sols={}
    for refl in (False,True):
        C=Z.conj() if refl else Z
        for i,j in itertools.permutations(cand,2):
            a=(Fd[1]-Fd[0])/(C[j]-C[i])
            if not lo*.98<=abs(a)<=hi*1.02: continue
            b=Fd[0]-a*C[i]
            d=np.abs(Fd[:,None]-(a*C[cand]+b)[None,:])
            if (d.min(1)>25).any(): continue
            fid=[cand[k] for k in d.argmin(1)]
            if len(set(fid))<5: continue
            src=C[fid];dst=Fd
            for it in range(6):
                A=np.stack([src,np.ones(len(src))],1);a,b=np.linalg.lstsq(A,dst,rcond=None)[0]
                dm=np.abs(Dd[:,None]-(a*C+b)[None,:]);k=dm.argmin(1);ok=dm.min(1)<=tol
                src=np.concatenate([C[fid],C[k[ok]]]);dst=np.concatenate([Fd,Dd[ok]])
            if ok.sum()>=42 and np.abs(a*C[fid]+b-Fd).max()<=tol:
                st=sorted({ids[x] for x in k[ok]}); sols[(tuple(st),tuple(sorted(ids[x] for x in fid)))]=int(ok.sum())
    assert len(sols)==1,(len(sols),list(sols.values()))
    st,fid=next(iter(sols));assert len(st)==42,len(st)
    return ','.join(st)+'|'+','.join(fid)
SOLVERS['Cold Constellation: Twin Plates']=constellation

from fractions import Fraction as Fr
def clocks(title,text,obs):
    j=obs['observations.json'];pts=collections.defaultdict(list)
    for c,t,l in j['tie_points']: pts[c].append((t,l))
    model={}
    for c,P in pts.items():
        best=(0,None)
        for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(P,3):
            d1=Fr(y2-y1,x2-x1);a=(Fr(y3-y1,x3-x1)-d1)/(x3-x2);b=d1-a*(x1+x2);k=y1-a*x1*x1-b*x1
            if a<=0 or any(v.denominator!=1 for v in (a,b,k)): continue
            n=sum(a*x*x+b*x+k==y for x,y in P)
            if n>best[0]: best=(n,(int(a),int(b),int(k)))
        model[c]=best[1]
    out=[]
    for c,l in j['targets']:
        a,b,k=model[c];r=[t for t in range(100000) if a*t*t+b*t+k==l]
        assert len(r)==1,(c,r,model[c]); out.append(str(r[0]))
    ans=','.join(out);assert sha(ans)==j['answer_sha256'];return ans
SOLVERS['Drifted Public Clocks']=clocks

def reservoir(title,text,obs):
    j=obs['reservoir.json'];n=j['nodes'];E=j['edges'];need=j['demand'];fl=[0]*len(E);total=0
    while need:
        d=[float('inf')]*n;d[0]=0;par={}
        for _ in range(n):
            for i,(_,a,b,cap,c) in enumerate(E):
                if fl[i]<cap and d[a]+c<d[b]: d[b]=d[a]+c;par[b]=(i,1,a)
                if fl[i]>0 and d[b]-c<d[a]: d[a]=d[b]-c;par[a]=(i,-1,b)
        path=[];u=n-1
        while u: path.append(par[u]);u=par[u][2]
        f=min(need,*[E[i][3]-fl[i] if s>0 else fl[i] for i,s,_ in path])
        for i,s,_ in path: fl[i]+=s*f;total+=s*f*E[i][4]
        need-=f
    return f"{total}|"+','.join(f"{a}:{b}" for a,b in sorted((E[i][0],fl[i]) for i in range(len(E)) if fl[i]))
SOLVERS['Reservoir Relay']=reservoir

def rsolve(A,b):
    n=len(A[0]);M=[list(map(Fr,r))+[Fr(v)] for r,v in zip(A,b)]
    for c in range(n):
        p=next((r for r in range(c,len(M)) if M[r][c]),None)
        if p is None: return None
        M[c],M[p]=M[p],M[c];M[c]=[v/M[c][c] for v in M[c]]
        for r in range(len(M)):
            if r!=c and M[r][c]: M[r]=[a-M[r][c]*d for a,d in zip(M[r],M[c])]
    return [M[i][n] for i in range(n)]
def perspective(title,text,obs):
    j=obs['observations.json'];C=[(x,y,Fr(u),Fr(v)) for x,y,u,v in j['control']];U,V=map(Fr,j['photograph'])
    rng=random.Random(0)
    for t in range(3000):
        A=[];b=[]
        for x,y,u,v in rng.sample(C,4):
            A+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]];b+=[101*u,101*v]
        h=rsolve(A,b)
        if h is None: continue
        def f(x,y):
            d=h[6]*x+h[7]*y+101
            return None if d==0 else ((h[0]*x+h[1]*y+h[2])/d,(h[3]*x+h[4]*y+h[5])/d)
        if sum(f(x,y)==(u,v) for x,y,u,v in C)>=len(C)-5:
            r=[(x,y) for x in range(1,12) for y in range(1,12) if f(x,y)==(U,V)]
            assert len(r)==1,r
            ans=f"{r[0][0]},{r[0][1]}";assert sha(ans)==j['answer_sha256'];return ans
    raise Exception('persp')
SOLVERS['Perspective Survey']=perspective

def seating(title,text,obs):
    j=obs['seating.json'];N=j['names'];sols=[]
    def ok(c,a,b):
        k,v=c['kind'],c['value']
        if k=='distance': return abs(a-b)==v
        if k=='before': return a<b
        if k=='parity': return abs(a-b)%2==v
        if k=='gap': return abs(a-b)>=v
        raise Exception(k)
    for p in itertools.permutations(range(10)):
        pos=dict(zip(N,p))
        for c in j['constraints']:
            if not ok(c,pos[c['a']],pos[c['b']]): break
        else: sols.append(','.join(sorted(N,key=pos.get)))
    assert len(sols)==1,len(sols)
    return sols[0]
SOLVERS['Fragmented Seating']=seating

def datum(title,text,obs):
    c=obs['relative-control.json'];br=obs['beacon-ranges.json'];ties=c['ties']
    SP=[(p,s) for p in itertools.permutations(range(3)) for s in itertools.product((1,-1),repeat=3)]
    ap=lambda T,x: tuple(T[2]*T[1][i]*x[T[0][i]]+T[3][i] for i in range(3))
    known={'F0':((0,1,2),(1,1,1),1,(0,0,0))}
    while len(known)<len(c['frames']):
        best=(0,)
        for U in c['frames']:
            if U in known: continue
            pairs=[]
            for t in ties:
                if t['a']==U and t['b'] in known: pairs.append((t['a_local'],ap(known[t['b']],t['b_local'])))
                if t['b']==U and t['a'] in known: pairs.append((t['b_local'],ap(known[t['a']],t['a_local'])))
            for p,s in SP:
                for sc in c['scales']:
                    cnt=collections.Counter(tuple(g[i]-sc*s[i]*u[p[i]] for i in range(3)) for u,g in pairs)
                    if cnt:
                        t,k=cnt.most_common(1)[0]
                        if k>best[0]: best=(k,U,(p,s,sc,t))
        assert best[0]>=10,best
        known[best[1]]=best[2]
    badt=sorted(t.get('id') for t in ties if ap(known[t['a']],t['a_local'])!=ap(known[t['b']],t['b_local']))
    perpair=len(ties)//13
    assert len(badt)==3*perpair,(len(badt),perpair)
    St=[(s['id'],ap(known[s['frame']],s['local']),s['squared_range']) for s in br['stations']]
    d2=lambda p,X: sum((a-b)**2 for a,b in zip(p,X))
    rng=random.Random(0);found={}
    lo,hi=br['bounds']
    for it in range(4000):
        q=rng.sample(St,4);p0,d0=q[0][1],q[0][2]
        A=[[2*(p[i]-p0[i]) for i in range(3)] for _,p,_ in q[1:]]
        b=[sum(v*v for v in p)-sum(v*v for v in p0)-d+d0 for _,p,d in q[1:]]
        X=rsolve(A,b)
        if X is None or any(v.denominator!=1 for v in X): continue
        X=tuple(int(v) for v in X)
        inl=[i for i,p,d in St if d2(p,X)==d]
        if len(inl)>=15: found[X]=inl
    print({k:len(v) for k,v in found.items()})
    true=[X for X,v in found.items() if len(v)==br['genuine_ranges'] and all(lo<=a<=hi for a in X)]
    assert len(true)==1
    badr=sorted(i for i,_,_ in St if i not in found[true[0]])
    assert len(badr)==18,badr
    return ','.join(map(str,true[0]))+'|'+','.join(badt)+'|'+','.join(badr)
SOLVERS['Relative Datum']=datum

def scans(title,text,obs):
    j=obs['clouds.json'];G={tuple(p) for p in j['global']};out=[]
    for sc in sorted(j['scans'],key=lambda s:s['id']):
        sols=[]
        for p in itertools.permutations(range(3)):
            for s in itertools.product((1,-1),repeat=3):
                c=collections.Counter(tuple(g[i]-s[i]*u[p[i]] for i in range(3)) for u in sc['points'] for g in G)
                sols+=[(p,s,t) for t,k in c.items() if k>=21]
        assert len(sols)==1,len(sols)
        p,s,t=sols[0];out.append(sc['id']+':'+','.join(map(str,[*p,*s,*t])))
    return ';'.join(out)
SOLVERS['Anonymous Scans']=scans

def ledger(title,text,obs):
    b=obs['balances.json'];cl=obs['clearing.json'];me=obs['merchant.json']
    def dd(L):
        d={}
        for r in L: assert d.setdefault(r['id'],r)==r
        return d
    offs=collections.defaultdict(collections.Counter)
    for c in cl['clock_calibration']: offs[c['terminal']][c['raw']-c['trusted']]+=1
    off={t:v.most_common(1)[0][0] for t,v in offs.items()}
    pay=dd(me['events']);cr=dd(cl['credits']);ref=dd(me['refunds']);R=cl['rates']
    conv=lambda r,a:(2*R[r][0]*a+R[r][1])//(2*R[r][1])
    gp=collections.defaultdict(list);gc=collections.defaultdict(list)
    for p in pay.values(): gp[p['terminal'],p['auth'],p['rate'],conv(p['rate'],p['minor'])].append((p['time'],p['id']))
    for c in cr.values(): gc[c['terminal'],c['auth'],c['rate'],c['settled_minor']].append((c['raw_time']-off[c['terminal']],c['id']))
    assert gp.keys()==gc.keys()
    bal=dict(b['opening']);dest={}
    for k in gp:
        P=sorted(gp[k]);C=sorted(gc[k]);assert len(P)==len(C)
        for (tp,pi),(tc,ci) in zip(P,C):
            assert tc-tp in (0,1),(k,P,C)
            p=pay[pi];c=cr[ci];dest[pi]=c['destination']
            bal[p['source']]-=p['minor'];bal[c['destination']]+=c['settled_minor']
    for r in ref.values():
        p=pay[r['payment']];bal[p['source']]+=r['minor'];bal[dest[p['id']]]-=conv(p['rate'],r['minor'])
    diff=[(a,b['reported_close'][a]-bal[a]) for a in sorted(bal) if b['reported_close'][a]!=bal[a]]
    assert len(diff)==11,len(diff)
    return ','.join(f"{a}:{d}" for a,d in diff)
SOLVERS['Copper Ledger: Split Settlement']=ledger

def placement(title,text,obs):
    j=obs['placement.json'];D=j['distance'];P=j['placement'];W=j['interaction'];n=len(P)
    mind=min(D[a][b] for a in range(n) for b in range(n) if a!=b)
    order=sorted(range(n),key=lambda i:sum(v is not None for v in P[i]))
    low={i:min(v for v in P[i] if v is not None) for i in range(n)}
    best=[float('inf'),None];asg={}
    def rec(k,cost,used):
        if k==n:
            r=tuple(asg[i] for i in range(n))
            if cost<best[0]: best[0],best[1]=cost,r
            return
        rest=order[k:]
        lb=sum(min((P[i][s]+sum(W[i][q]*D[s][t] for q,t in asg.items()) for s in range(n) if P[i][s] is not None and s not in used),default=10**9) for i in rest)
        lb+=mind*sum(W[a][b] for a,b in itertools.combinations(rest,2))
        if cost+lb>best[0]: return
        i=order[k]
        opts=sorted((P[i][s]+sum(W[i][q]*D[s][t] for q,t in asg.items()),s) for s in range(n) if P[i][s] is not None and s not in used)
        for c,s in opts:
            asg[i]=s;rec(k+1,cost+c,used|{s});del asg[i]
    rec(0,0,frozenset())
    return ','.join(map(str,best[1]))+f"|{best[0]}"
SOLVERS['Coupled Placement']=placement

def alignment(title,text,obs):
    j=obs['alignment.json'];A=j['first'];B=j['second'];S,D,I=j['substitution'],j['deletion'],j['insertion']
    n,m=len(A),len(B);T={(n,m):(0,'')}
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            if (i,k)==(n,m): continue
            c=[]
            for ok_,nx,w,op in ((i<n,(i+1,k),lambda:D[A[i]],'D'),(k<m,(i,k+1),lambda:I[B[k]],'I'),(i<n and k<m,(i+1,k+1),lambda:S[A[i]][B[k]],'M')):
                if ok_: c.append((w()+T[nx][0],op+T[nx][1]))
            T[i,k]=min(c)
    return f"{T[0,0][0]}|{T[0,0][1]}"
SOLVERS['Sequence Alignment']=alignment

def cargo(title,text,obs):
    j=obs['cargo.json'];w=j['weights'];cap=j['capacity'];n=len(w)
    bad={frozenset(p) for p in j['incompatibilities']}
    fit=[]
    for r in range(1,n+1):
        for c in itertools.combinations(range(n),r):
            if sum(w[i] for i in c)<=cap and not any(frozenset(p) in bad for p in itertools.combinations(c,2)): fit.append(c)
    by=collections.defaultdict(list)
    for c in sorted(fit): by[c[0]].append(c)
    @functools.lru_cache(None)
    def go(rem):
        if not rem: return (0,())
        first=(rem&-rem).bit_length()-1;best=None
        for c in by[first]:
            mk=sum(1<<i for i in c)
            if mk&rem!=mk: continue
            k,v=go(rem^mk);cand=(k+1,(c,)+v)
            if best is None or cand<best: best=cand
        return best
    k,v=go((1<<n)-1)
    return f"{k}|"+';'.join(','.join(map(str,c)) for c in v)
SOLVERS['Sealed Cargo']=cargo

def notices(title,text,obs):
    j=obs['observations.json'];M=10007;cal=collections.defaultdict(list)
    print([k for k in j])
    for c,g,l in j['calibration']: cal[c].append((g,l))
    mdl={};badn=0
    for c,P in cal.items():
        cand=[]
        for s in range(2,8):
            o,k=collections.Counter((l-s*g)%M for g,l in P).most_common(1)[0];cand.append((k,s,o))
        k,s,o=max(cand);mdl[c]=(s,o);badn+=len(P)-k
    assert badn==10,badn
    ev=collections.defaultdict(list)
    for c,e,l in j['logs']:
        s,o=mdl[c];ev[e].append((l-o)*pow(s,-1,M)%M)
    res=[]
    for e,ts in ev.items():
        cnt=collections.Counter(t for t in ts if 1000<=t<=4000).most_common(2)
        if cnt and cnt[0][1]>=2:
            assert len(cnt)<2 or cnt[1][1]<cnt[0][1],(e,cnt)
            res.append((cnt[0][0],e,cnt[0][1],len(ts)))
    res.sort();print(res,[e for e in ev if e not in {r[1] for r in res}])
    return ','.join(r[1] for r in res)
SOLVERS['The Twelve Notices']=notices

def rig(title,text,obs):
    j=obs['schedule.json'];J=j['jobs'];C=j['crews'];F=j['fees'];IT=j['initial_travel'];TT=j['transfer_time']
    tf=j.get('transfer_fee',j.get('transfer_fees'));tc=j['travel_charge']
    order=sorted(range(len(C)),key=lambda i:C[i]['id']);opts={}
    for c in order:
        L=[]
        for a,b in itertools.permutations(range(len(J)),2):
            if F[c][a] is None or F[c][b] is None or tf[a][b] is None or TT[a][b] is None: continue
            s1=max(J[a]['earliest'],C[c]['ready']+IT[c][a]);f1=s1+J[a]['duration']
            s2=max(J[b]['earliest'],f1+TT[a][b]);f2=s2+J[b]['duration']
            if f1>J[a]['latest_finish'] or f2>J[b]['latest_finish']: continue
            use=set()
            if J[a]['equipment']: use|=set(range(s1,f1))
            if J[b]['equipment']: use|=set(range(s2,f2))
            tch=tc[c] if isinstance(tc,list) else tc
            L.append(((J[a]['id'],J[b]['id']),a,b,F[c][a]+F[c][b]+tf[a][b]+IT[c][a]*tch,use))
        opts[c]=sorted(L,key=lambda o:o[0])
    def build(fix):
        m=cp_model.CpModel();V={c:[m.NewBoolVar('') for _ in opts[c]] for c in order}
        jobs=collections.defaultdict(list);times=collections.defaultdict(list)
        for c in order:
            m.AddExactlyOne(V[c])
            for v,o in zip(V[c],opts[c]):
                jobs[o[1]].append(v);jobs[o[2]].append(v)
                for t in o[4]: times[t].append(v)
        for k in range(len(J)): m.AddExactlyOne(jobs[k])
        for L in times.values(): m.AddAtMostOne(L)
        for c,i in fix.items(): m.Add(V[c][i]==1)
        obj=sum(o[3]*v for c in order for v,o in zip(V[c],opts[c]))
        return m,V,obj
    m,V,obj=build({});m.Minimize(obj);s=cpsolve(m);best=int(round(s.ObjectiveValue()))
    fix={}
    for c in order:
        m,V,obj=build(fix);m.Add(obj==best)
        rank=sum(i*v for i,v in enumerate(V[c]));m.Minimize(rank);s=cpsolve(m)
        fix[c]=int(round(s.ObjectiveValue()))
    return '|'.join(f"{C[c]['id']}:{opts[c][fix[c]][0][0]}>{opts[c][fix[c]][0][1]}" for c in order)+f"|{best}"
SOLVERS['Red Dispatch: Shared Rig']=rig

def sight(title,text,obs):
    j=obs['observations.json'];R=j['rays']
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    pts=collections.defaultdict(set)
    for (i,p,d),(k,q,e) in itertools.combinations(R,2):
        w=[a-b for a,b in zip(p,q)];a,b,c=dot(d,d),dot(d,e),dot(e,e);den=a*c-b*b
        if den==0: continue
        t=Fr(b*dot(e,w)-c*dot(d,w),den);u=Fr(a*dot(e,w)-b*dot(d,w),den)
        X=tuple(p[n]+t*d[n] for n in range(3))
        if t>=0 and u>=0 and X==tuple(q[n]+u*e[n] for n in range(3)): pts[X]|={i,k}
    good=[(X,v) for X,v in pts.items() if len(v)==18]
    assert len(good)==1,sorted(len(v) for v in pts.values())[-4:]
    X,v=good[0]
    ans=','.join(str(x) for x in X)+'|'+','.join(sorted(r[0] for r in R if r[0] not in v));assert sha(ans)==j['answer_sha256'];return ans
SOLVERS['Line of Sight']=sight

def blackout(title,text,obs):
    g=obs['gate-experiments.json'];lo,hi=g['period_range'];sch={}
    for G in g['gates']:
        sols=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p)
              if sum(((t-a)%p<s)!=bool(o) for t,o in G['observations'])==G['faults']]
        assert len(sols)==1,sols
        sch[G['gate']]=sols[0]
    n=dict(obs['network.json']);n['edges']=[e[:8]+list(sch[e[8]]) for e in n['edges']]
    r=transit(title,text,{'network.json':n})
    return ';'.join(f"{k}:{v[0]},{v[1]},{v[2]}" for k,v in sorted(sch.items()))+'|'+r
SOLVERS['Blackout Timetable']=blackout

def alias(title,text,obs):
    j=obs['observations.json'];L=j['locations'];out=[]
    for name,v in j['aliases']:
        m=[l for l,s in L if sum(a!=b for a,b in zip(s,v))==11]; assert len(m)==1,(name,m); out.append(m[0])
    assert len(set(out))==len(out)
    return ','.join(out)
SOLVERS['Alias Notebooks']=alias

def aniso(title,text,obs):
    j=obs['observations.json'];B=j['base'];P={tuple(p) for p in j['unlabelled']}
    sc=[s for k in (2,3,4,5,6) for s in (k,-k)]
    for sw in (0,1):
        for a in sc:
            for b in sc:
                T=[(a*(y if sw else x),b*(x if sw else y)) for _,x,y in B]
                c=collections.Counter((p[0]-t[0],p[1]-t[1]) for p in P for t in T)
                (dx,dy),k=c.most_common(1)[0]
                if k>=23:
                    ans=','.join(sorted(B[i][0] for i,t in enumerate(T) if (t[0]+dx,t[1]+dy) in P))
                    if sha(ans)==j['answer_sha256']: return ans
    raise Exception('aniso')
SOLVERS['Anisotropic Survey']=aniso
