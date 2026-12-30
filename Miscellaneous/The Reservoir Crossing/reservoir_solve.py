#!/usr/bin/env python3
"""The Reservoir Crossing - complete solver (single file).

usage:  python3 reservoir_solve.py The_Reservoir_Crossing.txt
needs:  pip install numpy ortools

1. Solve the three register tasks exactly; token = SHA256 of the compact JSON results.
2. Notebook page n: key = SHA256(prev_answer || salt), keystream = HMAC-SHA256(key, u16be(n)||u32be(ctr)).
   Pages 1-20 are puzzles (matched to a solver by their description); each answer keys the next page.
   Page 21 is the flag. Intermediate files are written to ./work_reservoir/
"""
import json, glob, os, hashlib, hmac, zlib, struct, itertools, collections, math, base64, random, re, sys, heapq
from fractions import Fraction as Fr
sys.setrecursionlimit(20000)

# =====================================================================
# Puzzle solvers (one per puzzle type), registered into S
# =====================================================================
S={}
def sha(x): return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()

def J(d,name=None):
    fs=sorted(f for f in glob.glob(d+'/*.json') if not f.endswith('hdr.json'))
    if name: fs=[f for f in fs if name in os.path.basename(f)]
    return json.load(open(fs[0]))

def files(d,ext): return sorted(glob.glob(d+'/*'+ext))

def base(f): return re.sub(r'^.*_','',os.path.basename(f)).rsplit('.',1)[0]

def reg(*names):
    def w(f):
        for n in names:S[n]=f
        return f
    return w

@reg('Red Dispatch: Shared Rig')
def rig(d):
    from functools import lru_cache
    S_=J(d);Jb=S_['jobs'];N=len(Jb);NC=len(S_['crews']);opt=[]
    for c in range(NC):
        L=[]
        for a in range(N):
            for b in range(N):
                if a==b or S_['fees'][c][a] is None or S_['fees'][c][b] is None: continue
                s=max(Jb[a]['earliest'],S_['crews'][c]['ready']+S_['initial_travel'][c][a]);f=s+Jb[a]['duration']
                if f>Jb[a]['latest_finish']:continue
                s2=max(Jb[b]['earliest'],f+S_['transfer_time'][a][b]);f2=s2+Jb[b]['duration']
                if f2>Jb[b]['latest_finish']:continue
                r=0
                for j,x,y in((a,s,f),(b,s2,f2)):
                    if Jb[j]['equipment']: r|=((1<<y)-(1<<x))
                L.append((S_['fees'][c][a]+S_['fees'][c][b]+S_['transfer_fee'][a][b]+S_['initial_travel'][c][a]*S_['travel_charge'],a,b,1<<a|1<<b,r))
        opt.append(sorted(L))
    INF=10**9
    @lru_cache(None)
    def lb(c,m):
        if c==NC:return 0
        return min((o[0]+lb(c+1,m|o[3]) for o in opt[c] if not m&o[3]),default=INF)
    best=[INF,None]
    def go(c,m,r,cost,p):
        if c==NC:
            if best[1] is None or (cost,p)<(best[0],best[1]): best[:]=[cost,p]
            return
        for o in opt[c]:
            if m&o[3] or r&o[4]:continue
            if cost+o[0]+lb(c+1,m|o[3])<=best[0]: go(c+1,m|o[3],r|o[4],cost+o[0],p+[(o[1],o[2])])
    go(0,0,0,0,[])
    return '|'.join(f"{S_['crews'][i]['id']}:{Jb[x]['id']}>{Jb[y]['id']}" for i,(x,y) in enumerate(best[1]))+f'|{best[0]}'

@reg('Matching Vault')
def vault(d):
    L=J(d,'left');R=J(d,'right');l=L['records'];r=R['records'];T=[]
    for j in range(5):
        b=max(((collections.Counter(y[j]-s*x[i] for x,y in R['calibration']).most_common(1)[0][::-1]),i,s) for i in range(5) for s in(1,-1))
        T.append((b[1],b[2],b[0][1]))
    m={}
    for x in l:
        c=[y['id'] for y in r if sum(y['signature'][j]==s*x['signature'][i]+o for j,(i,s,o) in enumerate(T))>=4]
        assert len(c)==1;m[x['id']]=c[0]
    return ','.join(f'{k}:{m[k]}' for k in sorted(m))

@reg('Factory Interlock')
def jobshop(d):
    S_=J(d);Jb=S_['jobs'];n=len(Jb);MM=S_['machines'];tot=sum(map(len,Jb))
    def solve(M):
        bad=set();seq=[]
        def go(c,jr,mr):
            if len(seq)==tot:return True
            k=(c,jr,mr)
            if k in bad:return False
            for j in range(n):
                if jr[j]+sum(dd for _,dd in Jb[j][c[j]:])>M: bad.add(k);return False
            for m in range(MM):
                if mr[m]+sum(dd for j in range(n) for q,dd in Jb[j][c[j]:] if q==m)>M: bad.add(k);return False
            for j in range(n):
                if c[j]<len(Jb[j]):
                    m,dd=Jb[j][c[j]];e=max(jr[j],mr[m])+dd;seq.append(j)
                    if go(c[:j]+(c[j]+1,)+c[j+1:],jr[:j]+(e,)+jr[j+1:],mr[:m]+(e,)+mr[m+1:]):return True
                    seq.pop()
            bad.add(k);return False
        return seq if go((0,)*n,(0,)*n,(0,)*MM) else None
    M=1
    while (s:=solve(M)) is None:M+=1
    return f"{M}|{','.join(map(str,s))}"

@reg('Trajectory Forge')
def traj(d):
    D=J(d);fs=[(f['tick'],[tuple(p) for p in f['points']]) for f in D['frames']];st=[set(p) for _,p in fs]
    p=tuple(D['anchored_position']);V=D['velocity_bounds'];A=D['acceleration_bounds'];q=lambda t:t*(t-1)//2;t1=fs[1][0];sol=set()
    P=[[],[]]
    for a in range(A[0],A[1]+1):
        for ax in (0,1):
            for z in st[1]:
                r=z[ax]-p[ax]-a*q(t1)
                if r%t1==0 and V[0]<=r//t1<=V[1]:P[ax].append((r//t1,a,z))
    for vx,axx,z in P[0]:
        for vy,ay,w in P[1]:
            if z!=w:continue
            c=[(p[0]+vx*t+axx*q(t),p[1]+vy*t+ay*q(t)) for t,_ in fs]
            if all(c[i] in st[i] for i in range(len(fs))):sol.add((p[0],p[1],vx,vy,axx,ay,tuple(c)))
    assert len(sol)==1;s=sol.pop()
    return ','.join(map(str,s[:6]))+'|'+';'.join(f'{x},{y}' for x,y in s[6])

@reg('Twofold Inventory')
def inventory(d):
    D=J(d);I=D['items'];M=D['total_mass'];X=D['total_flux'];C=D['class_counts']
    CC=sum(c*64**i for i,c in enumerate(C))
    def sums(L):
        r=[(0,0,0)]
        for x in L:
            w=(x['mass'],x['flux'],64**x['class']);r+=[(a+w[0],b+w[1],c+w[2]) for a,b,c in r]
        return r
    h=len(I)//2;A={s:i for i,s in enumerate(sums(I[:h]))};sol=[]
    for j,(a,b,c) in enumerate(sums(I[h:])):
        i=A.get((M-a,X-b,CC-c))
        if i is not None:sol.append(sorted([I[k]['id'] for k in range(h) if i>>k&1]+[I[h+k]['id'] for k in range(len(I)-h) if j>>k&1]))
    assert len(sol)==1;return ','.join(sol[0])

@reg('Threefold Budget')
def budget(d):
    from ortools.sat.python import cp_model
    D=J(d);I=sorted(D['items'],key=lambda x:x['id']);B=D['budgets'];nd=len(B)
    def opt(fix,target=None):
        M=cp_model.CpModel();x=[M.NewBoolVar(i['id']) for i in I]
        for dd in range(nd):M.Add(sum(i['costs'][dd]*y for i,y in zip(I,x))<=B[dd])
        for i,v in fix.items():M.Add(x[i]==v)
        o=sum(i['value']*y for i,y in zip(I,x))
        if target:M.Add(o>=target)
        else:M.Maximize(o)
        s=cp_model.CpSolver();r=s.Solve(M)
        return int(sum(i['value']*s.Value(y) for i,y in zip(I,x))) if r in(cp_model.OPTIMAL,cp_model.FEASIBLE) else None
    b=opt({});fix={}
    for i in range(len(I)):fix[i]=1 if opt({**fix,i:1},b)==b else 0
    return f"{b}|"+','.join(I[i]['id'] for i in fix if fix[i])

@reg('Balanced Severance')
def severance(d):
    D=J(d);n=D['vertices'];k=D['left_size'];E=D['edges'];Q=D['quotas'];best=None
    for c in itertools.combinations(range(1,n),k-1):
        L=set((0,)+c)
        if any(sum(v in L for v in q['vertices'])!=q['left_count'] for q in Q):continue
        w=sum(e[2] for e in E if (e[0] in L)!=(e[1] in L))
        if best is None or w<best[0]:best=(w,(0,)+c)
    return f"{best[0]}|"+','.join(map(str,best[1]))

@reg('Sealed Cargo')
def cargo(d):
    D=J(d);W=D['weights'];C=D['capacity'];n=len(W);bad={frozenset(p) for p in D['incompatibilities']}
    def subsets(cur,w,rem):
        yield cur
        for e in rem:
            if e>cur[-1] and w+W[e]<=C and all(frozenset((e,x)) not in bad for x in cur):
                yield from subsets(cur+[e],w+W[e],rem)
    def go(rem,k,acc):
        if not rem:return acc
        if k==0 or sum(W[i] for i in rem)>k*C:return None
        f=min(rem);r=sorted(rem-{f})
        for s in subsets([f],W[f],r):
            x=go(rem-set(s),k-1,acc+[s])
            if x:return x
    k=1
    while (sol:=go(set(range(n)),k,[])) is None:k+=1
    return f"{k}|"+';'.join(','.join(map(str,c)) for c in sol)

@reg('Weighted Syntax')
def wsyntax(d):
    D=J(d);t=D['terminals'];n=len(t);Sy=D['symbols'];R=D['rules'];h=D.get('answer_sha256')
    for lf in (lambda A,x:f'{A}({x})',lambda A,x:f'{A}(0)',lambda A,x:A):
        B={}
        for i in range(n):
            for A in Sy:B[i,i+1,A]=(D['leaf_costs'][A][t[i]],lf(A,t[i]))
        for L in range(2,n+1):
            for i in range(n-L+1):
                j=i+L
                for P,l,r,c in R:
                    for k in range(i+1,j):
                        if (i,k,l) in B and (k,j,r) in B:
                            v=(B[i,k,l][0]+B[k,j,r][0]+c,f'{P}({B[i,k,l][1]},{B[k,j,r][1]})')
                            if (i,j,P) not in B or v<B[i,j,P]:B[i,j,P]=v
        a=f"{B[0,n,D['root']][0]}|{B[0,n,D['root']][1]}"
        if not h or sha(a)==h:return a
    return a

@reg('Violet Transit: Curfew Network')
def violet(d):
    import heapq
    D=J(d);N=D['nodes'];src,dst=N[0],N[-1];cp=D['checkpoints'];adj=collections.defaultdict(list)
    for e in D['edges']:adj[e[1]].append(e)
    cols=sorted({e[7] for e in D['edges']});full=(1<<len(cols))-1;ci={c:i for i,c in enumerate(cols)}
    def dep(a,per,ph,op):
        t=a
        while (t-ph)%per>=op:t+=1
        return t
    p0=1 if src==cp[0] else 0
    h=[(0,0,[src],'',src,p0,0,-1,0,0,0)];seen=collections.defaultdict(list)
    while h:
        toll,tm,path,vid,u,pg,vu,lc,mask,en,rk=heapq.heappop(h)
        if u==dst and pg==2 and vu and mask==full:
            return '>'.join(path)+f'|{vid}|{toll}|{tm}'
        k=(u,pg,vu,lc,mask)
        if any(a<=tm and b<=en and c<=rk for a,b,c in seen[k]):continue
        seen[k].append((tm,en,rk))
        for e in adj[u]:
            iid,_,v,tl,du,ee,rr,co,per,ph,op=e
            if en+ee>D['energy'] or rk+rr>D['risk']:continue
            t=dep(tm,per,ph,op)+du
            if t>D['deadline']:continue
            base=tl+(D['change_fee'] if lc!=-1 and lc!=co else 0)
            npg=pg+1 if pg<2 and v==cp[pg] else pg
            opts=[(base,vu,vid)]
            if pg>=1 and not vu and co==D['permit_color']:opts.append((base-tl+max(0,tl-D['permit_discount']),1,iid))
            for c,nv,nid in opts:
                heapq.heappush(h,(toll+c,t,path+[v],nid,v,npg,nv,co,mask|1<<ci[co],en+ee,rk+rr))

@reg('Coupled Placement')
def qap(d):
    D=J(d);P=D['placement'];I=D['interaction'];Dm=D['distance'];n=len(P);best=[float('inf'),None]
    mins=[min(c for c in row if c is not None) for row in P]
    order=sorted(range(n),key=lambda i:sum(c is not None for c in P[i]))
    asg={};used=set()
    def go(k,cost):
        if k==n:
            if cost<best[0]:best[:]=[cost,dict(asg)]
            return
        if cost+sum(mins[order[j]] for j in range(k,n))>=best[0]:return
        i=order[k]
        for s in sorted(range(n),key=lambda s:P[i][s] if P[i][s] is not None else 1e9):
            if s in used or P[i][s] is None:continue
            c=P[i][s]+sum(I[i][j]*Dm[s][t] for j,t in asg.items())
            asg[i]=s;used.add(s);go(k+1,cost+c);del asg[i];used.discard(s)
    go(0,0)
    return ','.join(str(best[1][i]) for i in range(n))+f'|{best[0]}'

@reg('Mixed Radix')
def mradix(d):
    D=J(d);B=D['bases'];n=len(B)
    def digits(v):
        r=[]
        for b in B:r.append(v%b);v//=b
        return r
    perm={}
    for j in range(n):
        c=[i for i in range(n) if all(digits(v)[i]==e[j] for v,e in D['probes'])];assert len(c)==1;perm[j]=c[0]
    dg=[0]*n
    for j,i in perm.items():dg[i]=D['target'][j]
    v=0
    for i in reversed(range(n)):v=v*B[i]+dg[i]
    return str(v)

@reg('Hidden Dendrite')
def dendrite(d):
    D=J(d);c=collections.defaultdict(collections.Counter)
    for a,b,v in D['replicates']:c[tuple(sorted((a,b)))][v]+=1
    H={k:v.most_common(1)[0][0] for k,v in c.items()}
    cl={l:frozenset([l]) for l in D['leaves']};out=[]
    for h in sorted(set(H.values())):
        ps=[k for k,v in H.items() if v==h];roots=set()
        groups={}
        for a,b in ps:
            A,B=cl[a],cl[b]
            if A is B:continue
            U=A|B
            for l in U:cl[l]=U
        for a,b in ps:roots.add(cl[a])
        for U in roots:out.append(f"{h}:"+','.join(sorted(U)))
    return ';'.join(out)

def line_patterns(runs,total,n):
    miss=[i for i,r in enumerate(runs) if r is None];known=sum(r for r in runs if r is not None);out=set()
    def fills(k,rem):
        if k==len(miss):
            if rem==0:yield []
            return
        for v in range(1,rem-(len(miss)-k-1)+1):
            for t in fills(k+1,rem-v):yield [v]+t
    for f in fills(0,total-known):
        R=list(runs)
        for i,v in zip(miss,f):R[i]=v
        def place(i,pos,cur):
            if i==len(R):out.add(tuple(cur+[0]*(n-len(cur))));return
            need=sum(R[i:])+len(R)-i-1
            for s in range(pos,n-need+1):
                place(i+1,s+R[i]+1,cur+[0]*(s-len(cur))+[1]*R[i]+([0] if i<len(R)-1 else []))
        place(0,0,[])
    return [p for p in out if len(p)==n]

@reg('Ivory Mosaic: Missing Runs')
def nonogram(d):
    from ortools.sat.python import cp_model
    D=J(d);n=D['size'];M=cp_model.CpModel();x=[[M.NewBoolVar('') for _ in range(n)] for _ in range(n)]
    for i,r in enumerate(D['rows']):M.AddAllowedAssignments(x[i],line_patterns(r['runs'],r['total'],n))
    for j,c in enumerate(D['columns']):M.AddAllowedAssignments([x[i][j] for i in range(n)],line_patterns(c['runs'],c['total'],n))
    h=n//2;q=D['quadrants']
    for k,(a,b) in enumerate([(0,0),(0,h),(h,0),(h,h)]):M.Add(sum(x[i][j] for i in range(a,a+h) for j in range(b,b+h))==q[k])
    M.Add(sum(x[i][i] for i in range(n))==D['diagonals'][0]);M.Add(sum(x[i][n-1-i] for i in range(n))==D['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.max_time_in_seconds=600;r=s.Solve(M);assert r in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(s.Value(x[i][j])) for i in range(n) for j in range(n))

def fsolve(M,y):
    n=len(M);A=[list(map(Fr,r))+[Fr(v)] for r,v in zip(M,y)]
    for i in range(n):
        q=next((r for r in range(i,n) if A[r][i]!=0),None)
        if q is None:return None
        A[i],A[q]=A[q],A[i];A[i]=[v/A[i][i] for v in A[i]]
        for r in range(n):
            if r!=i and A[r][i]!=0:f=A[r][i];A[r]=[a-f*b for a,b in zip(A[r],A[i])]
    return [A[i][n] for i in range(n)]

@reg('Fixed-Point Sensor')
def fixedpoint(d):
    import numpy as np
    D=J(d);I=D['impulses'];N=len(I);sols=[]
    xs=np.arange(D['initial_x_bounds'][0],D['initial_x_bounds'][1]+1);vs=np.arange(D['initial_v_bounds'][0],D['initial_v_bounds'][1]+1)
    X0,V0=[a.ravel() for a in np.meshgrid(xs,vs,indexing='ij')]
    dl=D['divisors'];dset=range(dl[0],dl[1]+1) if len(dl)==2 and dl[1]-dl[0]>1 and not D.get('divisor_list') else dl
    R=D['readings']
    for dd in dset:
        x=X0.copy();v=V0.copy();traj=np.empty((N,len(x)),np.int64)
        for t in range(N):v=v+I[t]-np.floor_divide(x,dd);x=x+v;traj[t]=x
        ok=np.nonzero((x==D['final_position'])&(v>=D['final_velocity_bounds'][0])&(v<=D['final_velocity_bounds'][1]))[0]
        for c in ok:
            for k in range(D['clock_shifts'][0],D['clock_shifts'][1]+1):
                if any(not 0<=r['tick']+k<N for r in R):continue
                for g in D['gain_options']:
                    bs=collections.Counter(r['sensor']-g*int(traj[r['tick']+k,c]) for r in R);b,cnt=bs.most_common(1)[0]
                    if cnt==len(R)-D['corrupt_count'] and D['bias_bounds'][0]<=b<=D['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r in R if r['sensor']-g*int(traj[r['tick']+k,c])!=b)
                        sols.append(f"{X0[c]},{V0[c]},{dd},{v[c]},{k},{g},{b}|"+','.join(map(str,bad)))
    assert len(sols)==1,sols;return sols[0]

@reg('Killer Latin')
def killerlatin(d):
    from ortools.sat.python import cp_model
    D=J(d);n=D['size'];M=cp_model.CpModel();x=[M.NewIntVar(1,n,'') for _ in range(n*n)]
    for r in range(n):M.AddAllDifferent(x[r*n:(r+1)*n]);M.AddAllDifferent(x[r::n])
    for c in D['cages']:M.Add(sum(x[i] for i in c['cells'])==c['sum'])
    for i,v in D['givens']:M.Add(x[i]==v)
    s=cp_model.CpSolver();assert s.Solve(M)==cp_model.OPTIMAL
    g=[s.Value(v) for v in x];M.AddBoolOr([M.NewBoolVar('') for _ in range(0)] or [x[0]!=g[0]] if False else [])
    return ''.join(map(str,g))

@reg('Pipe Flow')
def pipeflow(d):
    from ortools.graph.python import min_cost_flow
    D=J(d);n=D['nodes'];amt=next(v for k,v in D.items() if k not in('nodes','edges') and isinstance(v,int))
    f=min_cost_flow.SimpleMinCostFlow();ids=[]
    for e in D['edges']:ids.append(e[0]);f.add_arc_with_capacity_and_unit_cost(e[1],e[2],e[3],e[4])
    for i in range(n):f.set_node_supply(i,amt if i==0 else -amt if i==n-1 else 0)
    assert f.solve()==f.OPTIMAL
    fl=[(ids[a],f.flow(a)) for a in range(f.num_arcs()) if f.flow(a)>0]
    return f"{f.optimal_cost()}|"+','.join(f'{i}:{v}' for i,v in sorted(fl))

@reg('Polygon Triangulation')
def polytri(d):
    from functools import lru_cache
    D=J(d);n=D['vertices'];W=D['diagonal_cost']
    @lru_cache(None)
    def g(i,j):
        if j-i<2:return (0,())
        best=None
        for k in range(i+1,j):
            a,b=g(i,k),g(k,j);ds=list(a[1])+list(b[1]);c=a[0]+b[0]
            for p in((i,k),(k,j)):
                if p[1]-p[0]>1 and not (p[0]==0 and p[1]==n-1):c+=W[p[0]][p[1]];ds.append(p)
            v=(c,tuple(sorted(ds)))
            if best is None or v<best:best=v
        return best
    c,ds=g(0,n-1);assert len(ds)==n-3
    return f'{c}|'+','.join(f'{a}-{b}' for a,b in ds)

def vm_op(name,r,a,b,inv=False):
    if name=='XOR':r[a]^=b
    elif name=='ADD':r[a]=(r[a]+(-b if inv else b))%256
    elif name=='ROL':
        s=b%8;s=(8-s)%8 if inv else s;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255 if s else r[a]
    elif name=='SWAP':r[a],r[b]=r[b],r[a]
    elif name=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))%256
    elif name=='MUL':m=b|1;r[a]=r[a]*(pow(m,-1,256) if inv else m)%256
    elif name=='XORMIX':r[a]^=r[b]

@reg('Reversible VM')
def revvm(d):
    C=J(d,'calibration');P=J(d,'program');nr=C['registers'];T=C['compound_traces']
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX'];ops=sorted({i[0] for t in T for i in t['instructions']}|{i[0] for i in P['instructions']})
    use=collections.defaultdict(list)
    for t in T:
        for o,a,b in t['instructions']:use[o].append((a,b))
    rr={'SWAP','MIX','XORMIX'};sols=[]
    for perm in itertools.permutations(names):
        mp=dict(zip(ops,perm))
        if any(mp[o] in rr and any(b>=nr or a==b for a,b in use[o]) for o in ops):continue
        cand=[set(range(nr)) for _ in range(nr)]
        for t in T:
            r=list(bytes.fromhex(t['before']))
            for o,a,b in t['instructions']:vm_op(mp[o],r,a,b)
            e=bytes.fromhex(t['exported_after'])
            for j in range(nr):cand[j]&={i for i in range(nr) if r[i]==e[j]}
            if not all(cand):break
        else:
            if all(len(c)==1 for c in cand):sols.append((mp,[next(iter(c)) for c in cand]))
    assert len(sols)==1,len(sols);mp,pm=sols[0]
    e=bytes.fromhex(P['exported_terminal']);r=[0]*nr
    for j,i in enumerate(pm):r[i]=e[j]
    for o,a,b in reversed(P['instructions']):vm_op(mp[o],r,a,b,inv=True)
    return bytes(r).hex()+'|'+','.join(map(str,pm))+'|'+','.join(f'{o}:{mp[o]}' for o in ops)

@reg('Discrete Filter')
def dfilter(d):
    C=J(d,'impulse');Rg=J(d,'shuffled');k=C['kernel_length'];Tr=C['trials'];random.seed(29);best=None
    lo,hi=C['coefficient_range'];blo,bhi=C['bias_range']
    for _ in range(4000):
        s=random.sample(Tr,k);h=fsolve([x[1:]+[1] for x,_ in s],[y-x[0] for x,y in s])
        if h is None or any(v.denominator!=1 for v in h):continue
        h=[int(v) for v in h]
        if not all(lo<=v<=hi for v in h[:-1]) or not blo<=h[-1]<=bhi:continue
        c=[1]+h[:-1];b=h[-1]
        if sum(sum(a*x for a,x in zip(c,xs))+b==y for xs,y in Tr)==len(Tr)-C['faults']:best=(c,b);break
    c,b=best;S=Rg['samples'];n=len(S)
    for r in range(n):
        y=S[r:]+S[:r];x=list(Rg['history_oldest_first']);m=[]
        for v in y:
            t=v-b-sum(c[i]*x[-i] for i in range(1,k));x.append(t);m.append(t)
        if all(0<=t<256 for t in m) and zlib.crc32(bytes(m))==Rg['message_crc32']:
            return bytes(m).decode()+'|'+','.join(map(str,c+[b]))

# =====================================================================
# Notebook descriptions -> solver
# =====================================================================
ALIAS = {
 "A directed route begins at the first node at time zero, ends at the last node, and must visit both checkpoints in order. Edge records are `[id,origin,destination,toll,duration,energy,risk,color,period,phase,open_span]`. Departure time t is permitted iff `(t-phase) mod period < open_span`. Take the earliest legal departure after arrival at a node; waiting has no toll or resource cost. Changing edge color incurs the stated change fee (no charge on the first edge). The first checkpoint grants a voucher, which must be used exactly once on a later edge of the designated color, reducing that edge's toll by the discount, floored at zero. Respect the energy budget, risk budget and final deadline, and use every color. Minimize total toll including transfer fees, then final arrival time, then lexicographic node sequence, then voucher edge ID.\n\nCanonical answer: nodes joined by `>`, `|voucher-edge-ID|total-cost|arrival-time`.": "Violet Transit: Curfew Network",
 "The instrument follows exact fixed-point mechanics: on tick t, update `v=v+impulse[t]-floor(x/d)` then `x=x+v`. Its secondary sensor samples positions after updates, but the recorded tick has an unknown constant shift k: a record labeled t measures physical tick t+k. A sensor reading is `gain*x+bias`; six readings were replaced by arbitrary different values. The terminal physical position is trusted. All unknown integer bounds and admissible gains appear in the file. Recover the initial state, divisor, terminal velocity, clock shift, sensor gain and bias, and the false readings.\n\nCanonical answer: `initial_x,initial_v,d,final_v,k,gain,bias|` followed by the six corrupted recorded ticks sorted numerically, comma-separated.": "Fixed-Point Sensor",
 "Reconstruct a 24-by-24 nonogram. Runs describe positive lengths of consecutive filled cells, in order, separated by at least one empty cell. A null is an erased positive run length. Every line retains its total filled-cell count. Seven rows and seven columns have two missing run lengths each. The four quadrant counts are in top-left, top-right, bottom-left, bottom-right order. Two additional counts are the main and anti-diagonals. All remaining clues and counts are exact. The combined constraints establish a unique board.\n\nCanonical answer: 576 binary digits, row-major, 1 for filled and 0 for empty.": "Ivory Mosaic: Missing Runs",
 "Fourteen tasks must be performed by seven fictional crews, exactly two tasks per crew, in chosen order. Every task is executed exactly once. The first task begins at max(job earliest, crew ready + initial travel). Its finishing time is start plus duration. The second task begins at max(second earliest, first finish + ordered transfer time). A task must finish by its latest_finish. Fees are crew/job-specific, and null means forbidden. An equipment-marked task reserves the single shared rig at every integer time in [start,finish); rig reservations may never overlap between crews. Start times follow these earliest-start formulas, with no discretionary waiting. Total cost = both fees + the ordered transfer fee + initial travel time times travel_charge, summed across crews. Minimize cost, breaking ties by the lexicographically smallest ordered-pair vector in crew ID order.\n\nCanonical answer: `C00:Jxx>Jyy|C01:Jxx>Jyy|...|C06:Jxx>Jyy|total-cost`, without spaces.": "Red Dispatch: Shared Rig",
 "An 8-by-8 grid uses every digit 1 through 8 exactly once per row and column. Cells are numbered row-major from zero. Each cage lists its member cells and their exact sum; repeats inside a cage are permitted when they do not violate row/column uniqueness. The sparse givens list cell indices and digits. Establish the unique complete grid.\n\nCanonical answer: 64 digits, row-major, no separators.": "Killer Latin",
 "A fictional hierarchical branching structure produces an ultrametric dissimilarity between leaf markers: each pair reports the positive height of its most recent common ancestor. All internal merge heights are distinct. The structure is binary. Seven shuffled measurements exist for each pair, including two altered values. Reconstruct the complete hierarchy and establish all internal merge heights. A cluster is represented by the full set of descendant leaf IDs.\n\nCanonical answer: each internal merge as `height:leaf,leaf,...` with leaf IDs sorted ascending, all merges joined by semicolons in increasing height order.": "Hidden Dendrite",
 "Move exactly the specified number of integral units through a fictional directed pipe network, from node zero to the last node. Each pipe record is `[id,from,to,capacity,cost_per_unit]`. Flow conservation applies to every intermediate node. Minimize total cost without exceeding capacities. The costs include fixed per-edge precision suffixes, chosen so the intended optimum is unique.\n\nCanonical answer: total cost, `|`, every positive-flow pipe as `id:amount` sorted by ID and joined by commas. Omit zero-flow pipes.": "Pipe Flow",
 "A fictional inventory records two exact integer measurements per object, together with a class label. A surviving audit provides total mass, total flux, and exact count from each of the five classes for the selected shipment. Identify the unique subset matching all constraints.\n\nCanonical answer: selected object IDs sorted ascending and comma-separated.": "Twofold Inventory",
 "Two anonymous fictional registries describe the same 23 objects. Each left record has five canonical integer channels. The right registry applies an unknown axis permutation, independent signs and fixed offsets, then corrupts one arbitrary channel of each record. Two calibration vectors are additionally damaged. Infer the axis transform and uniquely match records by agreement on the other four channels.\n\nCanonical answer: sorted left records as `leftID:rightID`, comma-separated.": "Matching Vault",
 "Place eleven fictional instruments bijectively at eleven sites. The placement matrix records fixed instrument-site cost (null means forbidden). Pairwise interactions incur additional cost equal to the symmetric interaction coefficient multiplied by Manhattan distance between assigned sites; count each unordered pair once. Establish the unique optimum.\n\nCanonical answer: eleven zero-based assigned site indices in instrument order, comma-separated, `|` minimum decimal cost.": "Coupled Placement",
 "Pack fifteen fictional cargo items into identical containers of given capacity. Incompatible item pairs cannot share a container. Minimize container count, then sort the zero-based item indices inside each container, sort container vectors lexicographically, and select the lexicographically smallest complete vector.\n\nCanonical answer: minimum count, `|`, comma-separated item indices in each container, containers separated by semicolons.": "Sealed Cargo",
 "Partition the fictional graph's vertices into two sets of eleven. Vertex zero lies on the left. Every quota group imposes its exact count of left vertices. Each weighted edge contributes its weight iff its endpoints are on opposite sides. Minimize the total cut weight, then choose the lexicographically smallest ascending left vertex vector among ties.\n\nCanonical answer: minimum cut cost, `|`, left vertex indices in ascending decimal comma-separated order.": "Balanced Severance",
 "A fictional convex 56-sided plate must be partitioned into triangles using noncrossing diagonals. Boundary segments are free; diagonal weights are supplied. Use exactly n-3 internal diagonals and minimize their sum. Resolve ties by lexicographic order of the sorted endpoint pairs.\n\nCanonical answer: optimum cost, `|`, all internal diagonals as `i-j`, sorted numerically by first then second endpoint, comma-separated.": "Polygon Triangulation",
 "A fictional parser uses weighted binary rules `[parent,left,right,cost]` and leaf costs indexed `[nonterminal][observed terminal]`. Build a full binary parse spanning the terminal sequence in order, with specified root. A leaf is `A(0)` or equivalent, a branch `A(left,right)`. Minimize total rule and leaf cost, then choose lexicographically smallest serialized tree.\n\nCanonical answer: optimum cost, `|`, parse tree with no spaces.": "Weighted Syntax",
 "Select a subset of fictional items. Each has three nonnegative costs and positive benefit. The sum in each cost dimension may not exceed its corresponding budget. Maximize total benefit, breaking ties by the lexicographically smallest sorted selected-ID list.\n\nCanonical answer: optimum benefit, `|`, selected item IDs in ascending comma-separated order.": "Threefold Budget",
 "The bases supply least-significant-first mixed-radix digits. A fixed unknown export permutation acts on all digit vectors.\n\nCanonical answer: decimal integer.": "Mixed Radix",
 "The fictional reversible VM has 20 byte registers. Its seven numeric opcodes are an unknown bijection to XOR (r[a] xor immediate b), ADD (add immediate b mod 256), ROL (rotate r[a] left by b mod 8), SWAP (exchange registers a,b), MIX (add r[b] to r[a] mod 256), MUL (multiply r[a] by odd immediate b OR 1 mod 256) and XORMIX (r[a] xor r[b]). Register-to-register operands are distinct. Instruction operands refer to canonical register indices. Every calibration trace contains a known canonical initial state, several consecutive instructions, and one terminal state exported through an unknown fixed permutation of register positions. There are no individual instruction traces. The main program's terminal state uses that same export permutation. Infer the bus mapping and numeric opcode semantics, then recover the original canonical initial state.\n\nCanonical answer: initial register bytes as lowercase hex, `|` the twenty zero-based canonical indices in export-slot order, comma-separated, `|` seven `numeric-opcode:OPNAME` pairs sorted numerically, comma-separated.": "Reversible VM",
 "A fictional discrete filter adds an unknown constant bias to a nine-tap weighted sum. Calibration stimuli are listed from newest sample to oldest sample. Nine of the calibration readings were replaced. The newest coefficient equals one, and all coefficients and bias are bounded as specified. The capture is a circularly rotated recording of the successive causal outputs for ASCII message samples; the eight history samples precede the start of the message. Recover the kernel, bias and chronological rotation, then invert the filter and validate the ASCII message by its CRC.\n\nCanonical answer: the complete message, `|`, the nine newest-first coefficients plus bias, comma-separated.": "Discrete Filter",
 "Anonymous exact two-dimensional detections contain fictional objects executing discrete constant acceleration, background clutter, and missing samples. The target and a false track share the known position at tick zero. Each axis obeys `position(t)=x0+v*t+a*t*(t-1)/2`. Initial velocity and acceleration lie within the listed bounds. Only the genuine anchored trajectory has a detection at every recorded tick. Recover its six parameters and all of its coordinates at the listed ticks.\n\nCanonical answer: `x0,y0,vx,vy,ax,ay|` then all target coordinates as `x,y` pairs joined by semicolons in chronological frame order.": "Trajectory Forge",
 "Five fictional jobs have three ordered operations `[machine,duration]`. Each machine performs one at a time. Build a dispatch sequence by selecting a job's next operation, scheduling it at max(job ready,machine ready), and updating both to completion. Every operation must appear. Minimize makespan, then select lexicographically smallest full dispatch sequence of job indices.\n\nCanonical answer: minimum makespan, `|`, fifteen zero-based job indices comma-separated.": "Factory Interlock"
}

# =====================================================================
# Register tasks + notebook
# =====================================================================
def fuel_route(T):          # Dijkstra over (node, fuel used, portal used)
    n = T['nodes']; B = T['budget']; P = set(T['portals']); adj = [[] for _ in range(n)]
    for a, b, t, f in T['edges']: adj[a].append((b, t, f))
    best = {}; h = [(0, 0, 0, 0)]
    while h:
        tm, fu, u, used = heapq.heappop(h)
        if (u, fu, used) in best: continue
        best[u, fu, used] = tm
        for v, t, f in adj[u]:
            if fu + f <= B: heapq.heappush(h, (tm + t, fu + f, v, used))
        if u in P and not used:
            for v in P:
                if v != u: heapq.heappush(h, (tm + 4, fu, v, 1))
    return min([tm, fu, us] for (u, fu, us), tm in best.items() if u == n - 1)

def dispatch_jobs(T):       # all subsets, EDF feasibility
    d, dl, p = T['durations'], T['deadlines'], T['profits']; n = len(d); best = None
    for m in range(1 << n):
        t = 0; ok = True
        for x, i in sorted((dl[i], i) for i in range(n) if m >> i & 1):
            t += d[i]
            if t > x: ok = False; break
        if ok:
            k = (-sum(p[i] for i in range(n) if m >> i & 1), t, m)
            if best is None or k < best: best = k
    return [-best[0], best[1], best[2]]

def relief(T):              # all assignments with the group-0 quota
    C, g, q = T['costs'], T['groups'], T['quota']; n = len(C); best = None
    for a in itertools.permutations(range(n)):
        if sum(g[i] == 0 and g[a[i]] == 0 for i in range(n)) != q: continue
        k = (sum(C[i][a[i]] for i in range(n)), list(a))
        if best is None or k < best: best = k
    return [best[0], best[1]]

D = json.load(open(sys.argv[1])); R = D['register']
res = [fuel_route(R[0]), dispatch_jobs(R[1]), relief(R[2])]
tok = hashlib.sha256(json.dumps(res, separators=(',', ':')).encode()).hexdigest()
print('register:', res); print('token:', tok)

NB = D['notebook']; salt = bytes.fromhex(NB['salt'])
def page(n, prev):
    pg = NB['pages'][n - 1]; c = base64.b64decode(pg['body'])
    key = hashlib.sha256(prev.encode() + salt).digest(); ks = b''; i = 0
    while len(ks) < len(c): ks += hmac.digest(key, struct.pack('>HI', n, i), 'sha256'); i += 1
    p = zlib.decompress(bytes(a ^ b for a, b in zip(c, ks)))
    assert hashlib.sha256(p).hexdigest() == pg['sha256']; return p

prev = tok
for n in range(1, len(NB['pages']) + 1):
    p = page(n, prev)
    if n == len(NB['pages']): print('FLAG:', p.decode()); break
    o = json.loads(p); d = f'work_reservoir/n{n}'; os.makedirs(d, exist_ok=True)
    for e in o['evidence']:
        nm = e['name'].replace('/', '_')
        if 'json' in e: json.dump(e['json'], open(f'{d}/{nm}', 'w'))
        elif 'base64' in e: open(f'{d}/{nm}', 'wb').write(base64.b64decode(e['base64']))
        elif 'hex' in e: open(f'{d}/{nm}', 'wb').write(bytes.fromhex(e['hex']))
    t = ALIAS[o['description'].strip()]
    json.dump({'record': t, 'specification': o['description']}, open(f'{d}/hdr.json', 'w'))
    prev = S[t](d); print(f'note {n:2} {t:32} {prev[:60]}')
