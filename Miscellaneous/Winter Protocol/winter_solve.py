#!/usr/bin/env python3
"""Winter Protocol - complete solver (single file).

usage:  python3 winter_solve.py Winter_Protocol.txt
needs:  pip install numpy ortools

Line 1: spec + layered dispatch route -> dispatch key (max reward within budget, lexicographic tie-break)
Lines 2..56: base85 stages; stage n = zlib(ct XOR SHAKE256('WP'||u32be(n)||previous answers)).
Stages 1-54 hold two puzzles each; stage 55 decrypts to the flag.
Intermediate files are written to ./work_winter/
"""
import json, glob, os, hashlib, hmac, zlib, struct, itertools, collections, math, base64, random, re, sys, time
from fractions import Fraction as Fr
from functools import lru_cache
sys.setrecursionlimit(20000)

# =====================================================================
# Puzzle solvers (one per record title), registered into S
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

@reg('Last Logbook: Anonymous Media')
def logbook(d):
    A=J(d,'amber');O=J(d,'obsidian');H=J(d,'headers')
    fr=lambda q:{(f['raw_time'],f['fragment']) for f in q['fragments'] if len(f['fragment'])==18}
    fa,fb=fr(A),fr(O);res={}
    for h in H['headers']:
        pre=hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|".encode())
        for a in fa:
            q=pre.copy();q.update(a[1].encode())
            for b in fb:
                z=q.copy();z.update(f"{b[1]}|{h['parent']}".encode())
                if z.hexdigest()==h['digest']:res.setdefault(h['digest'],[]).append((h,a[1]+b[1]))
    x=H['terminal'];ch=[]
    while x in res: ch.append(res[x][0]);x=ch[-1][0]['parent']
    ch.reverse()
    return ','.join(c[0]['id'] for c in ch)+'|'+sha(''.join(c[1] for c in ch))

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

@reg('Archive of Echoes: Broken Directory')
def echoes(d):
    C=J(d,'card');B={}
    for f in files(d,'.bin'):
        b=open(f,'rb').read()
        for rv in 'AB':
            if rv=='A': pt,od,ln,cr=struct.unpack('<BBHI',b[:8])
            else: cr,od,pt,ln=struct.unpack('>IBBH',b[:8])
            if ln!=len(b)-8 or ln%2: continue
            w=(pt^(od*29))&255;p=[x^w for x in b[8:]];o=bytearray();pr=0;ok=1
            for i in range(0,ln,2):
                c,v=(p[i],p[i+1]) if rv=='A' else (p[i+1],p[i])
                if not c: ok=0;break
                for _ in range(c): pr^=v;o.append(pr)
            if ok and zlib.crc32(o)==cr: B[(cr,od,pt)]=bytes(o)
    n=C['blocks'];sol=[]
    def back(pos,k,acc):
        if k[1]!=pos%8: return
        acc=[B[k]]+acc
        if pos==0:
            if k[2]==0 and sha(b''.join(acc))==C['archive_sha256']: sol.append(b''.join(acc))
            return
        for q in B:
            if q[0]&255==k[2]: back(pos-1,q,acc)
    for k in list(B):
        if k[0]==C['terminal_crc32']: back(n-1,k,[])
    return sol[0].decode()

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

def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]

@reg('Scarred Inscription')
def scarred(d):
    D=J(d);al=D['alphabet'];n=D['original_length'];out={}
    for t in D['records']:
        cs=t['copies'];seen={}
        def Sc(z):
            if z not in seen: seen[z]=sum(ed(z,c) for c in cs)
            return seen[z]
        good=set()
        for c in cs:
            st=[c[:i]+c[i+1:] for i in range(len(c))] if len(c)==n+1 else [c[:i]+x+c[i:] for i in range(len(c)+1) for x in al] if len(c)==n-1 else [c]
            z=min(st,key=Sc)
            while 1:
                nb=min((z[:i]+x+z[i+1:] for i in range(n) for x in al),key=Sc)
                if Sc(nb)<Sc(z): z=nb
                else:break
            for w in {z}|{z[:i]+x+z[i+1:] for i in range(n) for x in al}:
                if zlib.crc32(w.encode())==t['crc32'] and all(ed(w,c)<=2 for c in cs): good.add(w)
            if good:break
        assert len(good)==1;out[t['index']]=good.pop()
    return ''.join(out[k] for k in sorted(out))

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

@reg('Drifted Public Clocks')
def clocks(d):
    D=J(d);P=collections.defaultdict(list)
    for c,t,v in D['tie_points']:P[c].append((t,v))
    Q={}
    for c,p in P.items():
        b=(0,)
        for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(p,3):
            if len({x1,x2,x3})<3:continue
            A=(Fr(y3-y1,x3-x1)-Fr(y2-y1,x2-x1))/(x3-x2)
            if A.denominator!=1 or A<=0:continue
            B=Fr(y2-y1,x2-x1)-A*(x1+x2)
            if B.denominator!=1:continue
            A,B=int(A),int(B);C=y1-A*x1*x1-B*x1
            b=max(b,(sum(A*x*x+B*x+C==y for x,y in p),A,B,C))
        Q[c]=b
    r=[]
    for c,v in D['targets']:
        _,A,B,C=Q[c];dd=B*B-4*A*(C-v);q=math.isqrt(dd);assert q*q==dd
        x=[(-B+s*q)//(2*A) for s in(1,-1) if (-B+s*q)%(2*A)==0];x=[z for z in set(x) if 0<=z<100000];assert len(x)==1;r.append(x[0])
    return ','.join(map(str,r))

@reg('Reordered Alphabet')
def reordered(d):
    C=J(d,'card');R=J(d,'records');m={}
    for e in C['examples']:
        for a,b in zip(e['encoded'],base64.b32encode(bytes.fromhex(e['raw'])).decode()): assert m.setdefault(a,b)==b
    g={r['order']:r['content'] for r in R if zlib.crc32(r['content'].encode())==r['crc32']}
    t=''.join(m[c] for k in sorted(g) for c in g[k]);dd=base64.b32decode(t+'='*(-len(t)%8))
    assert sha(dd)==C['archive_sha256'];return dd[256:304].decode()

@reg('Causal Order')
def causal(d):
    from ortools.sat.python import cp_model
    D=J(d);m=cp_model.CpModel();E=D['events'];n=len(E);p={e:m.NewIntVar(0,n-1,e) for e in E};m.AddAllDifferent(list(p.values()))
    for a,b in D['precedence']:m.Add(p[a]<p[b])
    for g in D['groups']:
        M=sorted(g['members']);m.Add(sum(p[e] for e in M)==g['slot_sum']);m.Add(sum((i+1)*p[e] for i,e in enumerate(M))==g['weighted'])
    sol=[]
    class CB(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(s):
            t=','.join(sorted(E,key=lambda e:s.Value(p[e])))
            if zlib.crc32(t.encode())==D['order_crc32']: sol.append(t);s.StopSearch()
    s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True;s.parameters.num_workers=1;s.parameters.max_time_in_seconds=300
    s.Solve(m,CB());return sol[0]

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

@reg('Erased Stripes')
def stripes(d):
    C=J(d,'card');L={}
    for f in files(d,'.bin'):
        b=open(f,'rb').read()
        if zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big'):L[b[0]*256+b[1],b[2]]=b[3:-4]
    o=b'';k=C['data_lanes']
    for s in range(C['stripes']):
        ms=[i for i in range(k) if (s,i) not in L]
        if ms:
            x=0
            for i in range(k+1):
                if i!=ms[0]:x^=int.from_bytes(L[s,i],'big')
            L[s,ms[0]]=x.to_bytes(C['block_bytes'],'big')
        o+=b''.join(L[s,i] for i in range(k))
    o=o[:C['size']];assert sha(o)==C['archive_sha256'];return o[256:304].decode()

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

@reg('Signed Road Register')
def road(d):
    D=J(d);E=D['constraints'];V=sorted({x for a,b,_ in E for x in(a,b)});g=collections.defaultdict(list)
    for a,b,dd in E:g[a].append((b,dd));g[b].append((a,-dd))
    random.seed(7);best=None
    for _ in range(400000):
        p={V[0]:0};fr=[(V[0],v,dd) for v,dd in g[V[0]]]
        while len(p)<len(V):
            u,v,dd=fr.pop(random.randrange(len(fr)))
            if v not in p:p[v]=p[u]+dd;fr+=[(v,x,e) for x,e in g[v]]
        bad=sum(p[b]-p[a]!=dd for a,b,dd in E)
        if best is None or bad<best[0]:best=(bad,p)
        if bad<=D.get('false_constraints',6):break
    o=sorted(V,key=best[1].get)
    if 'answer_sha256' in D and sha(','.join(o))!=D['answer_sha256']:o=o[::-1]
    return ','.join(o)

@reg('Sable Grammar: Fractured Dialects')
def grammar(d):
    D=J(d);X=D['examples']
    T={'um':('present','qzv'),'es':('future','vqz'),'ak':('past','zvq')};N={'or':'many','il':'one'}
    def parse(u):
        w=u.split();r=[]
        for s,(t,o) in T.items():
            dd=dict(zip(o,w))
            if dd['v'][-2:]==s and dd['q'][:2]=='qu' and dd['z'][:2]=='za' and dd['q'][-2:] in N and dd['z'][-2:] in N:r.append((dd['q'][2:-2],N[dd['q'][-2:]],dd['v'][:-2],dd['z'][2:-2],N[dd['z'][-2:]],t))
        assert len(r)==1,(u,r);return r[0]
    L=collections.defaultdict(collections.Counter)
    for e in X:
        p=parse(e['utterance']);g=e['gloss']
        if g[0]!='?':L['n',p[0],p[1]][g[0]]+=1
        if g[3]!='?':L['n',p[3],p[4]][g[3]]+=1
        if g[2]!='?':L['v',p[2]][g[2]]+=1
    out=[]
    for u in D['queries']:
        s,sn,v,o,on,t=parse(u);out.append('-'.join([L['n',s,sn].most_common(1)[0][0],sn,L['v',v].most_common(1)[0][0],L['n',o,on].most_common(1)[0][0],on,t]))
    return '|'.join(out).lower()

@reg('Overlapping Export')
def overlap(d):
    D=J(d);c={}
    for s,r,f in D['records']:
        k=len(f)
        for i in range(k):
            v=f[(i-r)%k];assert c.setdefault((s+i)%101,v)==v
    return ','.join(str(c[i]) for i in D['indices'])

@reg('Fragmented Seating')
def seating(d):
    S_=J(d);N=S_['names'];sol=[];C=S_['constraints']
    ok={'distance':lambda x,y,v:abs(x-y)==v,'before':lambda x,y,v:x<y,'parity':lambda x,y,v:abs(x-y)%2==v,'gap':lambda x,y,v:abs(x-y)>=v}
    def go(p):
        if len(p)==len(N):sol.append(','.join(sorted(N,key=p.get)));return
        a=N[len(p)]
        for s in set(range(len(N)))-set(p.values()):
            p[a]=s
            if all(ok[c['kind']](p[c['a']],p[c['b']],c['value']) for c in C if a in(c['a'],c['b']) and c['a'] in p and c['b'] in p):go(p)
            del p[a]
    go({});assert len(sol)==1;return sol[0]

def gsolve(pts,n,p):
    M=[[pow(x,j,p) for j in range(n)]+[y] for x,y in pts[:n]]
    for i in range(n):
        q=next(r for r in range(i,n) if M[r][i]);M[i],M[q]=M[q],M[i];v=pow(M[i][i],-1,p);M[i]=[a*v%p for a in M[i]]
        for r in range(n):
            if r!=i and M[r][i]:z=M[r][i];M[r]=[(a-z*b)%p for a,b in zip(M[r],M[i])]
    c=[m[n] for m in M];return c,all(sum(a*pow(x,j,p) for j,a in enumerate(c))%p==y for x,y in pts)

@reg('Mosaic of Salt: Damaged Tesserae')
def mosaic(d):
    import numpy as np
    C=J(d,'card');T={}
    for f in files(d,'.ppm'):
        b=open(f,'rb').read();h=b.split(b'\n',3);w,hh=map(int,h[1].split());T[base(f)]=np.frombuffer(b[-w*hh*3:],np.uint8).reshape(hh,w,3).astype(int)
    E={}
    for t in sorted(T):
        for k in range(4):
            a=np.rot90(T[t],-k);E[t,k]=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
    st=list(E);n=C['size'];th=C['threshold']
    R=np.array([E[s][1] for s in st]).reshape(len(st),-1);Lr=np.array([E[s][3][::-1] for s in st]).reshape(len(st),-1)
    B=np.array([E[s][2] for s in st]).reshape(len(st),-1);Tr=np.array([E[s][0][::-1] for s in st]).reshape(len(st),-1)
    H=[set(np.nonzero(np.abs(Lr-R[i]).sum(1)<=th)[0]) for i in range(len(st))];V=[set(np.nonzero(np.abs(Tr-B[i]).sum(1)<=th)[0]) for i in range(len(st))]
    dk=[tuple(bool(x.max()<=6) for x in E[s]) for s in st];sol=[]
    def go(pos,g,used):
        if pos==n*n:sol.append(','.join(f'{st[i][0]}:{st[i][1]}' for i in g));return
        r,c=divmod(pos,n);w=(r==0,c==n-1,r==n-1,c==0)
        X=range(len(st)) if not pos else (H[g[-1]] if c else V[g[-n]])
        if r and c:X=X&V[g[-n]]
        for i in X:
            if dk[i]==w and st[i][0] not in used and (pos or st[i][0]==C['anchor']):go(pos+1,g+[i],used|{st[i][0]})
    go(0,[],frozenset());assert len(sol)==1;return sol[0]

@reg('Drift Register')
def drift(d):
    D=J(d);c=collections.defaultdict(list)
    for x in D['calibration']:c[x['device']].append((x['reference'],x['raw']))
    P={};g0=D.get('gain_options',range(1,15));pb=D.get('step_period_bounds',[2,1500])
    for dv in sorted(c):
        r=[]
        for g in g0:
            for q in range(pb[0],pb[1]+1):
                b,nn=collections.Counter(y-g*t-t//q for t,y in c[dv]).most_common(1)[0];r.append((nn,g,b,q))
        r.sort(reverse=True);P[dv]=r[0][1:]
    R=[]
    for e in D['events']:
        g,b,q=P[e['device']];y=e['raw']
        z=[t for t in range(max(0,(y-b)//(g+1)-3),max(0,(y-b)//g)+3) if g*t+b+t//q==y];assert len(z)==1;R.append((z[0],e['id']))
    R.sort()
    return ','.join(i for _,i in R)+'|'+';'.join(f'{dv}:{g},{b},{q}' for dv,(g,b,q) in sorted(P.items()))

@reg('Circular Bloom: Repeated Islands')
def bloom(d):
    Sx=J(d,'short');BR=J(d,'paired')['bridges'];k=Sx['k'];N=Sx['length'];A=Sx['anchor']
    rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'));can=lambda s:min(s,rc(s))
    c=collections.Counter(can(r) for r in Sx['reads']);m={x:int(v/Sx['nominal_depth']+.5) for x,v in c.items()};left={x:v for x,v in m.items() if v}
    def ok(s):
        t=s+s+s
        for b in BR:
            dd=b['start_distance'];L,R=b['left'],b['right']
            if not any(t[i:i+k]==l and t[i+dd:i+dd+k]==r for l,r in((L,R),(rc(R),rc(L))) for i in range(N)):return False
        return True
    sols=[];seq=list(A);left[can(A)]-=1
    def nxt():
        s=''.join(seq[-(k-1):]);return [b for b in 'ACGT' if left.get(can(s+b),0)>0]
    stack=[nxt()]
    while stack:
        if len(seq)==N+k-1:
            if ''.join(seq[N:])==A[:k-1]:
                s=''.join(seq[:N])
                if ok(s):sols.append(s)
            stack[-1]=[]
        if stack[-1]:
            b=stack[-1].pop();seq.append(b);left[can(''.join(seq[-k:]))]-=1;stack.append(nxt() if len(seq)<N+k-1 else [])
        else:
            stack.pop()
            if stack:left[can(''.join(seq[-k:]))]+=1;seq.pop()
    assert len(set(sols))==1;return sols[0]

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

@reg('Unglossed Register')
def unglossed(d):
    D=J(d,'compound');L=J(d,'long');X=[(e['gloss'],e['encoded']) for e in D['examples']];sy=sorted({c for g,_ in X for c in g})
    lo,hi=D.get('minimum_lexeme_length',2),D.get('maximum_lexeme_length',4);R=range(lo,hi+1)
    def prop(cand):
        ch=True
        while ch:
            ch=False
            for g,e in X:
                keep=[set() for _ in g]
                for a in R:
                    for b in R:
                        if lo<=len(e)-a-b<=hi:
                            p=(e[:a],e[a:a+b],e[a+b:])
                            if all(cand[c] is None or q in cand[c] for c,q in zip(g,p)) and all((g[i]==g[j])<=(p[i]==p[j]) for i in range(3) for j in range(i)):
                                for i in range(3):keep[i].add(p[i])
                for c,s in zip(g,keep):
                    n=s if cand[c] is None else cand[c]&s
                    if not n:return None
                    if cand[c] is None or len(n)<len(cand[c]):cand[c]=n;ch=True
            for c in sy:
                if cand[c] and len(cand[c])==1:
                    w=next(iter(cand[c]))
                    for dd in sy:
                        if dd!=c and cand[dd]:
                            n={x for x in cand[dd] if not(x.startswith(w) or w.startswith(x))}
                            if not n:return None
                            if len(n)<len(cand[dd]):cand[dd]=n;ch=True
        return cand
    sol=[]
    def rec(c):
        c=prop(c)
        if c is None:return
        o=[x for x in sy if len(c[x])>1]
        if not o:
            W={next(iter(v)):k for k,v in c.items()};e=L['encoded'];i=0;r=''
            while i<len(e):
                for l in R:
                    if e[i:i+l] in W:r+=W[e[i:i+l]];i+=l;break
                else:return
            if len(r)==L['symbol_count'] and zlib.crc32(r.encode())==L['crc32']:sol.append((r,{v:k for k,v in W.items()}))
            return
        x=min(o,key=lambda x:len(c[x]))
        for w in c[x]:rec({**{k:set(v) for k,v in c.items()},x:{w}})
    rec({c:None for c in sy});order=D.get('symbols',sy)
    return sol[0][0]+'|'+','.join(sol[0][1][c] for c in order)

@reg('Stripe Morgue')
def morgue(d):
    Cc=J(d,'card');p=Cc['field'];deg=Cc['degree']+1;nc=Cc['value_columns'];tg=Cc['classification_tag_bytes'];G=collections.defaultdict(list)
    for f in files(d,'.bin'):
        b=open(f,'rb').read();G[b[:tg]].append((base(f),b[tg],[int.from_bytes(b[tg+1+2*i:tg+3+2*i],'big') for i in range(nc)]))
    ch={};bad=[]
    for g,s in G.items():
        for cb in itertools.combinations(s,deg):
            Cm=[gsolve([(x[1],x[2][c]) for x in cb],deg,p)[0] for c in range(nc)]
            b=[x[0] for x in s if any(sum(Cm[c][j]*pow(x[1],j,p) for j in range(deg))%p!=x[2][c] for c in range(nc))]
            if len(b)==Cc['corrupt_per_group']:break
        bad+=b;t=bytes(Cm[c][r] for r in range(deg) for c in range(nc))
        for iw in(1,2,4):
            l=t[iw];e=iw+1+l
            if zlib.crc32(t[:e])==int.from_bytes(t[e:e+4],'big') and not any(t[e+4:]):ch[int.from_bytes(t[:iw],'big')]=t[iw+1:e];break
        else:raise Exception('frame')
    return b''.join(ch[k] for k in sorted(ch)).decode()+'|'+','.join(sorted(bad))

@reg('Differential Stream')
def diffstream(d):
    C=J(d,'card');F={}
    for f in files(d,'.dat'):
        dd=open(f,'rb').read();s,pc,l,c=struct.unpack('>HIHI',dd[:12]);dd=dd[12:]
        if len(dd)!=l:continue
        k=(pc^(s*41))&255;p=0;r=bytearray()
        for y in dd:p^=y^k;r.append(p)
        if zlib.crc32(r)==c:F[s,pc]=(c,bytes(r))
    s=pc=0;o=b''
    while (s,pc) in F:pc,r=F[s,pc];o+=r;s+=1
    assert pc==C['terminal_crc'] and sha(o)==C['archive_sha256'];return o[256:304].decode()

@reg('Column Cipher')
def column(d):
    D=J(d);pr=D['probes'];B=7
    def cons(i,j):
        m={};r={}
        for p,c in pr:
            for k in range(0,len(p),B):
                a,b=p[k+i],c[k+j]
                if m.setdefault(a,b)!=b or r.setdefault(b,a)!=a:return None
        return m
    perm={}
    for j in range(B):
        c=[i for i in range(B) if cons(i,j) is not None];assert len(c)==1,c;perm[j]=c[0]
    inv={}
    for j,i in perm.items():
        for a,b in cons(i,j).items():inv[b]=a
    t=D['target'];o=['?']*len(t)
    for k in range(0,len(t),B):
        for j in range(B):o[k+perm[j]]=inv.get(t[k+j],'?')
    o=''.join(o)
    if 'answer_sha256' in D:
        for L in range(len(o),0,-1):
            if sha(o[:L])==D['answer_sha256']:return o[:L]
    return o[:D.get('length',len(o))]

@reg('State Bus')
def statebus(d):
    D=J(d);T={(s,o):(i,n) for s,i,o,n in D['probes']};s=0;r=''
    for o in D['target']:i,s=T[s,o];r+=str(i)
    return r

@reg('Serpentine Film')
def serpentine(d):
    D=J(d);w=D['width'];best=None
    for xm in(17,0):
        for rev in(1,0):
            img={}
            for y,px,m in D['rows']:
                k=m^xm;row=[v^k for v in px]
                if y%2==rev:row=row[::-1]
                img[y]=row
            flat=[v for y in sorted(img) for v in img[y]]
            try:a=''.join(D['alphabet'][flat[i]] for i in D['indices'])
            except IndexError:continue
            if sha(a)==D.get('answer_sha256'):return a
            best=best or a
    return best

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

@reg('Latent Channel')
def latent(d):
    D=J(d);T=D['transition_cost'];Em=D['emission_cost'];O_=D['observations'];n=len(T);L=len(O_);INF=float('inf')
    g=[[INF]*n for _ in range(L)]
    for j in range(n):g[L-1][j]=Em[j][O_[L-1]] if j==D['terminal'] else INF
    for t in range(L-2,-1,-1):
        for j in range(n):g[t][j]=Em[j][O_[t]]+min(T[j][k]+g[t+1][k] for k in range(n))
    p=D['start'];tot=min(T[p][j]+g[0][j] for j in range(n));path=[];c=0
    for t in range(L):
        best=min(T[p][j]+g[t][j] for j in range(n))
        j=min(j for j in range(n) if T[p][j]+g[t][j]==best);path.append(j);p=j
    return f"{tot}|"+''.join(D['states'][j] for j in path)

@reg('Fractional Press')
def press(d):
    D=J(d);W=D['weights'];tot=sum(W);x=Fr(int(D['tag_hex'],16),2**D['denominator_power']);lo=Fr(0);w=Fr(1);r=''
    cum=[0]
    for v in W:cum.append(cum[-1]+v)
    for _ in range(D['length']):
        y=(x-lo)/w*tot;i=max(k for k in range(len(W)) if cum[k]<=y)
        r+=D['alphabet'][i];lo+=w*Fr(cum[i],tot);w*=Fr(W[i],tot)
    assert zlib.crc32(r.encode())==D['crc32'];return r

def bmp(f):
    import numpy as np
    b=open(f,'rb').read();off=struct.unpack('<I',b[10:14])[0];w,h=struct.unpack('<ii',b[18:26]);bpp=struct.unpack('<H',b[28:30])[0]
    rs=(w*bpp//8+3)&~3;a=np.frombuffer(b[off:off+rs*abs(h)],np.uint8).reshape(abs(h),rs)[:,:w*3].reshape(abs(h),w,3)
    return a[::-1] if h>0 else a

@reg('Glass Orchard: False Plates')
def glass(d):
    import numpy as np
    C=J(d,'card');fid=[tuple(c) for c in C['fiducial_bgr']];frames=set()
    for k in range(10):
        fr=[f for f in files(d,'.bmp') if f'-{k}-' in os.path.basename(f) or base(f).startswith(f'{k}-')]
        ex=[f for f in glob.glob(d+f'/*{k}-exposed.bmp')];rf=[f for f in glob.glob(d+f'/*{k}-reference.bmp')]
        if not ex:continue
        E=bmp(ex[0]).astype(int);R=bmp(rf[0]).astype(int);H,W=R.shape[:2]
        pts=[list(zip(*np.nonzero(np.all(R==np.array(c),axis=2)))) for c in fid]
        for p0 in pts[0]:
            for p1 in pts[1]:
                e1=(p1[0]-p0[0],p1[1]-p0[1])
                if (e1[0]!=0)==(e1[1]!=0):continue
                for p2 in pts[2]:
                    e2=(p2[0]-p0[0],p2[1]-p0[1])
                    if (e2[0]!=0)==(e2[1]!=0) or e1[0]*e2[0]+e1[1]*e2[1] or abs(sum(e1))!=abs(sum(e2)):continue
                    pos=lambda x,y:(p0[0]+x*e1[0]+y*e2[0],p0[1]+x*e1[1]+y*e2[1])
                    cs=[pos(x,y) for x in (0,15) for y in (0,15)]
                    if not all(0<=r<H and 0<=c<W for r,c in cs):continue
                    for off in range(3):
                        bits=[]
                        for y in range(1,16):
                            for x in range(1,16):
                                r,c=pos(x,y);ch=(x+2*y+off)%3;bits.append((E[r,c,ch]^R[r,c,ch])&1)
                        by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                        if by[1]==20 and zlib.crc32(by[:22])==int.from_bytes(by[22:26],'big'):frames.add(by[:22])
    P=collections.defaultdict(set)
    for f in frames:P[f[0]].add(f[2:22])
    for c in itertools.product(*[P[i] for i in range(3)]):
        m=b''.join(c)
        if zlib.crc32(m)==C['combined_crc32'] or any(zlib.crc32(b''.join(x))==C['combined_crc32'] for x in []):return m.decode()
    for c in itertools.product(*[[f for f in frames if f[0]==i] for i in range(3)]):
        if zlib.crc32(b''.join(c))==C['combined_crc32']:return b''.join(x[2:] for x in c).decode()
    raise Exception(f'frames {frames}')

def canon(lens):
    code={};c=0;pl=None
    for ch,l in sorted(lens.items(),key=lambda x:(x[1],x[0])):
        if pl is not None:c=(c+1)<<(l-pl)
        code[format(c,f'0{l}b')]=ch;pl=l
    return code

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

@reg('Mutual Preference')
def stable(d):
    D=J(d);L=D['left_preferences'];R=D['right_preferences'];C=D['costs'];n=len(L)
    lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R];best=None
    for m in itertools.permutations(range(n)):
        w=[0]*n
        for i,j in enumerate(m):w[j]=i
        if any(lr[i][j]<lr[i][m[i]] and rr[j][i]<rr[j][w[j]] for i in range(n) for j in range(n)):continue
        c=sum(C[i][m[i]] for i in range(n))
        if best is None or (c,m)<best:best=(c,m)
    return f"{best[0]}|"+','.join(map(str,best[1]))

def gf2solve(rows,n):
    # rows: list of (int vec over n bits, rhs bit); returns solution int or None (unique)
    piv={}
    for v,b in rows:
        for p in sorted(piv,reverse=True):
            if v>>p&1:v^=piv[p][0];b^=piv[p][1]
        if v:
            p=v.bit_length()-1
            for q in list(piv):
                if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^b)
            piv[p]=(v,b)
        elif b:return None
    if len(piv)<n:return None
    return sum(piv[p][1]<<p for p in piv)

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

@reg('Subset Transcript')
def subsetT(d):
    D=J(d);W=D['weights'];n=len(W);h=n//2;k=None
    m=re.search(r'exactly (\d+) set',json.load(open(d+'/hdr.json'))['specification']);k=int(m.group(1)) if m else None
    def en(lo,hi):
        r=[(0,0,0,0)]
        for i in range(lo,hi):r+=[(a+W[i],b+(i+1)**3,c+1,msk|1<<i) for a,b,c,msk in r]
        return r
    A={}
    for a,b,c,m_ in en(0,h):A.setdefault((a,b,c),[]).append(m_)
    for a,b,c,m_ in en(h,n):
        for q in A.get((D['sum']-a,D['check']-b,(k-c) if k else None),[]) if k else [x for key,v in A.items() if key[0]==D['sum']-a and key[1]==D['check']-b for x in v]:
            s=','.join(str(i) for i in range(n) if (q|m_)>>i&1)
            if sha(s)==D.get('answer_sha256',sha(s)):return s

def ransac_poly(pts,k,p,tries=3000,seed=5):
    random.seed(seed);best=(0,None)
    for _ in range(tries):
        s=random.sample(pts,k)
        if len({x for x,_ in s})<k:continue
        c,_=gsolve(s,k,p);sc=sum(sum(a*pow(x,j,p) for j,a in enumerate(c))%p==y for x,y in pts)
        if sc>best[0]:best=(sc,c)
    return best

@reg('Numbered Shares')
def nshares(d):
    D=J(d);p=D['p'];sp=json.load(open(d+'/hdr.json'))['specification']
    deg=int(re.search(r'degree-(\d+)',sp).group(1))
    f1=lambda x:(x*x+17*x+9)%p;f2=lambda x:(x**3+3*x)%p
    pts=[]
    for a,b,y in D['shares']:
        xs=[x for x in range(1,101) if f1(x)==a and f2(x)==b]
        if len(xs)==1:pts.append((xs[0],y))
    sc,c=ransac_poly(pts,deg+1,p)
    return ','.join(map(str,c))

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

def crt(rs):
    x,M=0,1
    for r,m in rs:
        t=((r-x)*pow(M,-1,m))%m;x+=M*t;M*=m
    return x,M

@reg('Residue Mirror')
def rmirror(d):
    D=J(d);rs=[]
    for p,s,pr,a,b,qt,ct in D['rows']:
        c=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v)%p==qt and (v**3+3*v+5)%p==ct]
        assert len(c)==1;rs.append((c[0],p))
    return str(crt(rs)[0])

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

@reg('Rotated Bit Bus')
def rbitbus(d):
    D=J(d);Pr=D['probes'];w=32;m={}
    for j in range(w):
        c,i,p=max((sum(((x>>i)&1)^p==(y>>j)&1 for x,y in Pr),i,p) for i in range(w) for p in(0,1));m[j]=(i,p)
    o=b''
    for y in D['target']:
        x=0
        for j,(i,p) in m.items():x|=(((y>>j)&1)^p)<<i
        o+=x.to_bytes(4,'little')
    return o.decode().rstrip('\0')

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

@reg('Unwritten Parities')
def uparities(d):
    D=J(d);w=D['width'];n=w*w;K={int(k):v for k,v in D['known'].items()};U=[i for i in range(n) if i not in K];ui={c:k for k,c in enumerate(U)}
    rows=[]
    for p in D['parities']:
        v=0;b=p['parity']
        for c in p['cells']:
            if c in K:b^=K[c]
            else:v|=1<<ui[c]
        rows.append((v,b))
    x=gf2solve(rows,len(U));assert x is not None
    s=''.join(str(K[i]) if i in K else str((x>>ui[i])&1) for i in range(n))
    assert zlib.crc32(s.encode())==D['checksum'];return s

@reg('State Echo')
def stateecho(d):
    from ortools.sat.python import cp_model
    T=J(d,'compound');R=J(d,'recording');Sx=T['states'];A=T['input_symbols'];ns=len(Sx);si={s:i for i,s in enumerate(Sx)};ai={a:i for i,a in enumerate(A)}
    out={}
    for t in T['traces']:out[si[t['start']],ai[t['inputs'][0]]]=t['outputs'][0]
    assert len(out)==ns*len(A),len(out)
    M=cp_model.CpModel();nx=[M.NewIntVar(0,ns-1,'') for _ in range(ns*len(A))]
    for t in T['traces']:
        st=[M.NewIntVar(0,ns-1,'') for _ in range(len(t['inputs'])+1)];M.Add(st[0]==si[t['start']]);M.Add(st[-1]==si[t['end']])
        for k,a in enumerate(t['inputs']):
            a=ai[a];idx=M.NewIntVar(0,ns*len(A)-1,'');M.Add(idx==st[k]*len(A)+a);M.AddElement(idx,nx,st[k+1])
            if k!=1:
                ok=[s for s in range(ns) if out[s,a]==t['outputs'][k]]
                M.AddAllowedAssignments([st[k]],[(s,) for s in ok])
    res=[]
    class CB(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(cb):
            N=[cb.Value(v) for v in nx];s=si[R['initial']];r=''
            for o in R['encoded']:
                a=[a for a in range(len(A)) if out[s,a]==o]
                if len(a)!=1:return
                r+=A[a[0]];s=N[s*len(A)+a[0]]
            if Sx[s]==R['terminal'] and zlib.crc32(r.encode())==R['crc32']:
                tab='\n'.join(f'{Sx[s]},{A[a]},{out[s,a]},{Sx[N[s*len(A)+a]]}' for s in range(ns) for a in range(len(A)))
                res.append(r+'|'+sha(tab))
                if len(res)>=2:cb.StopSearch()
    s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True;s.parameters.num_workers=1;s.parameters.max_time_in_seconds=300
    s.Solve(M,CB());assert len(set(res))==1,len(set(res));return res[0]

@reg('Ghost Instrument: Coupled Sensors')
def ghost(d):
    import numpy as np
    C=J(d,'calibration');A=J(d,'instrument-a');B=J(d,'instrument-b');q=C['quantum']
    nf=8;perm=[]
    for j in range(nf):
        perm.append(max(range(nf),key=lambda i:sum(p['canonical'][i]==p['sensor_b'][j] for p in C['feature_pairs'])))
    g,b=max(((g,b) for g in C['gain_options'] for b in range(C['bias_bounds'][0],C['bias_bounds'][1]+1)),key=lambda gb:sum(((gb[0]*r['level']+gb[1])//q)*q==r['reading'] for r in C['gain_calibration']))
    X=np.array([[1]+r['features'] for r in A['rows']],float);Y=np.array([r['reading'] for r in A['rows']],float)
    models={};rng=np.random.default_rng(1)
    for _ in range(30000):
        s=rng.choice(len(X),9,replace=False)
        try:c=np.linalg.solve(X[s],Y[s])
        except np.linalg.LinAlgError:continue
        ci=np.round(c).astype(int)
        if np.abs(c-ci).max()>1e-6 or np.abs(ci).max()>27:continue
        k=tuple(ci)
        if k in models:continue
        models[k]=int((X@ci==Y).sum())
        if len(models)>=2 and all(v>=6 for v in models.values()) and sum(models.values())>=len(X):break
    def bmodel(c,f):
        canon=[0]*nf
        for j,i in enumerate(perm):canon[i]=f[j]
        v=c[0]+sum(a*x for a,x in zip(c[1:],canon));return ((g*v+b)//q)*q
    for c in sorted(models,key=lambda c:-models[c]):
        ra=[r['id'] for r in A['rows'] if c[0]+sum(a*x for a,x in zip(c[1:],r['features']))!=r['reading']]
        rb=[r['id'] for r in B['rows'] if bmodel(c,r['features'])!=r['reading']]
        if len(ra)==A['bad_count'] and len(rb)==B['bad_count']:
            return ','.join(map(str,c))+'|'+','.join(map(str,perm))+f'|{g},{b}|'+','.join(sorted(ra+rb))
    raise Exception(f'models {models}')

@reg('Interaction Ghost')
def ighost(d):
    import numpy as np
    D=J(d);nf=D['features'];R=D['rows'];Y=np.array([r['output'] for r in R],float);rng=np.random.default_rng(2);sols=set()
    for a,b in itertools.combinations(range(nf),2):
        X=np.array([[1]+r['features']+[r['features'][a]*r['features'][b]] for r in R],float)
        for _ in range(3000):
            s=rng.choice(len(X),nf+2,replace=False)
            try:c=np.linalg.solve(X[s],Y[s])
            except np.linalg.LinAlgError:continue
            ci=np.round(c).astype(int)
            if np.abs(c-ci).max()>1e-6 or np.abs(ci).max()>D['bound'] or ci[-1]==0:continue
            bad=[R[i]['id'] for i in np.nonzero(X@ci!=Y)[0]]
            if len(bad)==D['corrupt_rows']:sols.add((a,b,tuple(ci),tuple(sorted(bad))));break
    assert len(sols)==1,sols;a,b,c,bad=sols.pop()
    return f'{a},{b}|'+','.join(map(str,c))+'|'+','.join(bad)

@reg('Lane Permutation')
def laneperm(d):
    C=J(d,'card');w=C['width'];cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in C['calibration']];m=[]
    for j in range(w):
        m.append(max(((i,k) for i in range(w) for k in range(256)),key=lambda ik:sum(o[ik[0]]^ik[1]==e[j] for o,e in cal)))
    L=[open([f for f in files(d,'.bin') if base(f)==str(j)][0],'rb').read() for j in range(w)];n=len(L[0]);o=bytearray(n*w)
    for j,(i,k) in enumerate(m):
        for t in range(n):o[t*w+i]=L[j][t]^k
    o=bytes(o[:C['size']]);assert sha(o)==C['archive_sha256'];return o[256:304].decode()

def fsolve(M,y):
    n=len(M);A=[list(map(Fr,r))+[Fr(v)] for r,v in zip(M,y)]
    for i in range(n):
        q=next((r for r in range(i,n) if A[r][i]!=0),None)
        if q is None:return None
        A[i],A[q]=A[q],A[i];A[i]=[v/A[i][i] for v in A[i]]
        for r in range(n):
            if r!=i and A[r][i]!=0:f=A[r][i];A[r]=[a-f*b for a,b in zip(A[r],A[i])]
    return [A[i][n] for i in range(n)]

@reg('Perspective Survey')
def perspective(d):
    D=J(d);P=[(x,y,Fr(u),Fr(v)) for x,y,u,v in D['control']];random.seed(4);best=(0,)
    for _ in range(3000):
        s=random.sample(P,4);M=[];Y=[]
        for x,y,u,v in s:
            M.append([x,y,1,0,0,0,-u*x,-u*y]);Y.append(101*u)
            M.append([0,0,0,x,y,1,-v*x,-v*y]);Y.append(101*v)
        h=fsolve(M,Y)
        if h is None:continue
        a,b,c,dd,e,f,g,hh=h
        def mp(x,y):
            den=g*x+hh*y+101
            return None if den==0 else ((a*x+b*y+c)/den,(dd*x+e*y+f)/den)
        sc=sum(mp(x,y)==(u,v) for x,y,u,v in P)
        if sc>best[0]:best=(sc,mp)
        if sc>=len(P)-5:break
    mp=best[1];t=(Fr(D['photograph'][0]),Fr(D['photograph'][1]))
    c=[(x,y) for x in range(1,12) for y in range(1,12) if mp(x,y)==t];assert len(c)==1
    return f'{c[0][0]},{c[0][1]}'

@reg('Projection Calc')
def projcalc(d):
    from ortools.sat.python import cp_model
    D=J(d);w,h=D['width'],D['height'];M=cp_model.CpModel();x=[M.NewIntVar(0,D['max_cell'],'') for _ in range(w*h)]
    for r in range(h):M.Add(sum(x[r*w:(r+1)*w])==D['row_totals'][r])
    for c in range(w):M.Add(sum(x[c::w])==D['column_totals'][c])
    ok=[]
    for m in D['measurements']:
        b=M.NewBoolVar('');M.Add(sum(a*v for a,v in zip(m['mask'],x))==m['reading']).OnlyEnforceIf(b);ok.append(b)
    M.Add(sum(ok)==len(ok)-D['faults'])
    s=cp_model.CpSolver();s.parameters.max_time_in_seconds=300;assert s.Solve(M) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    g=[s.Value(v) for v in x]
    bad=[m['id'] for m in D['measurements'] if sum(a*v for a,v in zip(m['mask'],g))!=m['reading']]
    return ''.join(map(str,g))+'|'+','.join(sorted(bad))

@reg('Sequence Alignment')
def align(d):
    D=J(d);A=D['first'];B=D['second'];n,m=len(A),len(B);INF=10**18
    g=[[INF]*(m+1) for _ in range(n+1)];g[n][m]=0
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m:continue
            v=INF
            if i<n:v=min(v,D['deletion'][A[i]]+g[i+1][j])
            if j<m:v=min(v,D['insertion'][B[j]]+g[i][j+1])
            if i<n and j<m:v=min(v,D['substitution'][A[i]][B[j]]+g[i+1][j+1])
            g[i][j]=v
    i=j=0;ops=''
    while (i,j)!=(n,m):
        if i<n and D['deletion'][A[i]]+g[i+1][j]==g[i][j]:ops+='D';i+=1
        elif j<m and D['insertion'][B[j]]+g[i][j+1]==g[i][j]:ops+='I';j+=1
        else:ops+='M';i+=1;j+=1
    return f'{g[0][0]}|{ops}'

def modsolve(M,y,p):
    n=len(M[0]);A=[[v%p for v in r]+[b%p] for r,b in zip(M,y)];r=0;piv=[]
    for c in range(n):
        q=next((i for i in range(r,len(A)) if A[i][c]),None)
        if q is None:return None
        A[r],A[q]=A[q],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:f=A[i][c];A[i]=[(a-f*b)%p for a,b in zip(A[i],A[r])]
        r+=1
    return [A[i][n] for i in range(n)]

@reg('Congruence Matrix')
def congmat(d):
    D=J(d);res=[[] for _ in range(5)];random.seed(11)
    for t in D['tables']:
        p=t['p'];R=t['rows'];nv=len(R[0])-1;best=(0,)
        for _ in range(4000):
            s=random.sample(R,nv);x=modsolve([r[:nv] for r in s],[r[nv] for r in s],p)
            if x is None:continue
            sc=sum(sum(a*b for a,b in zip(r[:nv],x))%p==r[nv]%p for r in R)
            if sc>best[0]:best=(sc,x)
            if sc==len(R)-3:break
        for i in range(nv):res[i].append((best[1][i],p))
    return ','.join(str(crt(r)[0]) for r in res)

@reg('Interference Spectrum')
def spectrum(d):
    D=J(d);C=D['costs'];n=len(C);k=len(C[0]);adj=collections.defaultdict(set)
    for a,b in D['edges']:adj[a].add(b);adj[b].add(a)
    mins=[min(c) for c in C];suf=[sum(mins[i:]) for i in range(n+1)];best=[float('inf'),None];a=[]
    def go(i,cost):
        if cost+suf[i]>=best[0]:return
        if i==n:best[:]=[cost,list(a)];return
        for c in range(k):
            if all(a[j]!=c for j in adj[i] if j<i):a.append(c);go(i+1,cost+C[i][c]);a.pop()
    go(0,0);return f"{best[0]}|"+''.join(map(str,best[1]))

def signed_perms(n=3):
    for p in itertools.permutations(range(n)):
        for s in itertools.product((1,-1),repeat=n):yield p,s

@reg('Relative Datum')
def datum(d):
    RC=J(d,'relative');BR=J(d,'beacon');ties=RC['ties'];T={RC['global_frame']:((0,1,2),(1,1,1),1,(0,0,0))}
    def ap(t,v):
        p,s,k,o=t;return tuple(k*s[i]*v[p[i]]+o[i] for i in range(3))
    pairs=collections.defaultdict(list)
    for t in ties:pairs[t['a'],t['b']].append(t)
    ch=True
    while ch:
        ch=False
        for (a,b),L in pairs.items():
            for kn,un,kk,uk in((a,b,'a_local','b_local'),(b,a,'b_local','a_local')):
                if kn in T and un not in T:
                    best=(0,)
                    for p,s in signed_perms():
                        for k in RC['scales']:
                            cnt=collections.Counter(tuple(g-k*s[i]*t[uk][p[i]] for i,g in enumerate(ap(T[kn],t[kk]))) for t in L)
                            o,c=cnt.most_common(1)[0]
                            if c>best[0]:best=(c,(p,s,k,o))
                    if best[0]>=RC['genuine_per_pair']:T[un]=best[1];ch=True
    assert len(T)==len(RC['frames']),T.keys()
    badt=sorted(t['id'] for t in ties if ap(T[t['a']],t['a_local'])!=ap(T[t['b']],t['b_local']))
    St=[(s['id'],ap(T[s['frame']],s['local']),s['squared_range']) for s in BR['stations']];lo,hi=BR['bounds']
    random.seed(13);found={}
    for _ in range(20000):
        q=random.sample(St,4);(i0,g0,r0)=q[0];M=[];y=[]
        for _,g,r in q[1:]:
            M.append([2*(g[k]-g0[k]) for k in range(3)]);y.append(r0-r+sum(v*v for v in g)-sum(v*v for v in g0))
        X=fsolve(M,y)
        if X is None or any(v.denominator!=1 for v in X):continue
        X=tuple(int(v) for v in X)
        if X in found:continue
        m=[i for i,g,r in St if sum((X[k]-g[k])**2 for k in range(3))==r];found[X]=m
        if len([1 for v in found.values() if len(v)>=10])>=2:break
    tru=[X for X,m in found.items() if len(m)==BR['genuine_ranges'] and all(lo<=v<=hi for v in X)];assert len(tru)==1,(tru,{k:len(v) for k,v in found.items() if len(v)>4})
    X=tru[0];fal=max((m for Y,m in found.items() if Y!=X),key=len)
    badr=sorted(i for i,_,_ in St if i not in found[X])
    datum.extra=(sorted(found[X]),sorted(fal),badr,len(fal),[i for i,_,_ in St])
    return f'{X[0]},{X[1]},{X[2]}|'+','.join(badt)+'|'+','.join(badr)

@reg('Network Projection')
def netproj(d):
    import numpy as np
    D=J(d);N=D['nodes'];n=len(N);perm=[]
    for j in range(n):perm.append(collections.Counter(c.index(e[j]) for c,e in D['label_calibration'] if e[j] in c).most_common(1)[0][0])
    P=np.array([t['probe'] for t in D['probe_tests']],float);Mm=np.array([t['measured'] for t in D['probe_tests']],float);rng=np.random.default_rng(5)
    adj=np.zeros((n,n),int)
    for j in range(n):
        y=Mm[:,j];best=(-1,)
        for _ in range(3000):
            s=rng.choice(len(P),n+4,replace=False);c,*_=np.linalg.lstsq(P[s],y[s],rcond=None);c=np.round(c)
            if not np.all((c==0)|(c==1)):continue
            sc=int((P@c==y).sum())
            if sc>best[0]:best=(sc,c)
            if sc>=len(P)-D['max_corrupt_per_channel']:break
        adj[perm[j]]=best[1].astype(int)
    assert (adj==adj.T).all() and not adj.trace()
    E=sorted(f'{N[i]}>{N[k]}' for i in range(n) for k in range(i+1,n) if adj[i,k])
    return ','.join(E)+'|'+','.join(map(str,perm))

def ransac_lin(rows,nv,p,tries=2000,seed=1):
    random.seed(seed);best=(-1,)
    for _ in range(tries):
        s=random.sample(rows,nv);c=modsolve([r[0] for r in s],[r[1] for r in s],p)
        if c is None:continue
        sc=sum(sum(a*b for a,b in zip(r[0],c))%p==r[1]%p for r in rows)
        if sc>best[0]:best=(sc,c)
    return best[1]

@reg('Composite Register')
def compreg(d):
    D=J(d);p=D['p'];Pr=D['probes'];n=len(Pr[0][0]);A=[];b=[]
    for j in range(n):
        c=ransac_lin([(x+[1],y[j]) for x,y in Pr],n+1,p);A.append(c[:n]);b.append(c[n])
    o=[]
    for y in D['target']:o+=modsolve(A,[(v-bb)%p for v,bb in zip(y,b)],p)
    while o and o[-1]==0:o.pop()
    return bytes(o).decode()

@reg('Circular Multiplication')
def circmul(d):
    D=J(d);p=D['p'];Pr=D['probes'];n=len(Pr[0][0])
    rows=[([x[(i-k)%n] for k in range(n)],y[i]) for x,y in Pr for i in range(n)]
    h=ransac_lin(rows,n,p,tries=300)
    Cm=[[h[(i-j)%n] for j in range(n)] for i in range(n)];o=[]
    for y in D['target']:o+=modsolve(Cm,y,p)
    while o and o[-1]==0:o.pop()
    return bytes(o).decode()

def beacon_fit(St,dim,need,lim,tries=40000,seed=17):
    random.seed(seed);found={}
    for _ in range(tries):
        q=random.sample(St,dim+1);(i0,g0,r0)=q[0];M=[];y=[]
        for _,g,r in q[1:]:
            M.append([2*(g[k]-g0[k]) for k in range(dim)]);y.append(r0-r+sum(v*v for v in g)-sum(v*v for v in g0))
        X=fsolve(M,y)
        if X is None or any(v.denominator!=1 for v in X):continue
        X=tuple(int(v) for v in X)
        if X in found:continue
        found[X]=[i for i,g,r in St if sum((X[k]-g[k])**2 for k in range(dim))==r]
        if any(len(v)==need and all(abs(c)<=lim for c in k) for k,v in found.items()) and sum(len(v)>=6 for v in found.values())>=2:break
    tru=[X for X,m in found.items() if len(m)==need and all(abs(c)<=lim for c in X)];assert len(tru)==1,tru
    return tru[0],found[tru[0]]

@reg('Meridian Ash: Broken Datum')
def meridian(d):
    C=J(d,'control');Sv=J(d,'surveys');dim=len(C['ties'][0]['local']);fr=collections.defaultdict(list)
    for t in C['ties']:fr[t['frame']].append(t)
    T={}
    for f,L in fr.items():
        best=(0,)
        for p,s in signed_perms(dim):
            for k in C['scales']:
                cnt=collections.Counter(tuple(t['global'][i]-k*s[i]*t['local'][p[i]] for i in range(dim)) for t in L);o,c=cnt.most_common(1)[0]
                if c>best[0]:best=(c,(p,s,k,o))
        assert best[0]==C['valid_per_frame'],best;T[f]=best[1]
    ap=lambda t,v:tuple(t[2]*t[1][i]*v[t[0][i]]+t[3][i] for i in range(dim))
    badt=sorted(t['id'] for t in C['ties'] if ap(T[t['frame']],t['local'])!=tuple(t['global']))
    St=[(s['id'],ap(T[s['frame']],s['local']),s['square_range']) for s in Sv['stations']]
    X,g=beacon_fit(St,dim,Sv['valid_ranges'],Sv['limit'])
    return ','.join(map(str,X))+'|'+','.join(badt)+'|'+','.join(sorted(i for i,_,_ in St if i not in g))

@reg('Single-Pass Itinerary')
def itinerary(d):
    from functools import lru_cache
    D=J(d);C=D['costs'];n=len(C);pre=collections.defaultdict(int)
    for a,b in D['precedence']:pre[b]|=1<<a
    full=(1<<n)-1;INF=float('inf')
    @lru_cache(None)
    def g(mask,u):
        if mask==full:return 0
        best=INF
        for v in range(n):
            if mask>>v&1 or C[u][v] is None or (pre[v]&~mask):continue
            if v==n-1 and mask|1<<v!=full:continue
            best=min(best,C[u][v]+g(mask|1<<v,v))
        return best
    tot=g(1,0);path=[0];mask=1;u=0
    while mask!=full:
        for v in range(n):
            if mask>>v&1 or C[u][v] is None or (pre[v]&~mask) or (v==n-1 and mask|1<<v!=full):continue
            if C[u][v]+g(mask|1<<v,v)==g(mask,u):path.append(v);mask|=1<<v;u=v;break
    return f'{tot}|'+','.join(map(str,path))

@reg('Residue Chronicle')
def rchron(d):
    Cl=J(d,'channel');Cp=J(d,'captures');cal={}
    for c in Cl['channels']:
        p=c['modulus'];best=(0,)
        for (x1,y1),(x2,y2) in itertools.combinations(c['test_vectors'],2):
            if (x1-x2)%p==0:continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
            sc=sum((g*x+b)%p==y for x,y in c['test_vectors'])
            if sc>best[0]:best=(sc,g,b,p)
        cal[c['channel']]=best[1:]
    rs={r['channel']:((r['captured']-cal[r['channel']][1])*pow(cal[r['channel']][0],-1,cal[r['channel']][2])%cal[r['channel']][2],cal[r['channel']][2]) for r in Cp['records']}
    ch=sorted(rs);L=Cp['bit_limit'];random.seed(19)
    for _ in range(200000):
        s=random.sample(ch,len(ch)-Cp['faults'])
        X,M=crt([rs[c] for c in s])
        if X<2**L and sha(X.to_bytes((L+7)//8,'big'))==Cp['sha256']:
            bad=sorted(c for c in ch if X%rs[c][1]!=rs[c][0]);return f'{X}|'+','.join(bad)

@reg('Prism Matrix')
def prism(d):
    C=J(d,'calibration');Cp=J(d,'capture');p=C['modulus'];n=6
    perm=[collections.Counter(l['canonical'].index(l['exported'][j]) for l in C['channel_labels'] if l['exported'][j] in l['canonical']).most_common(1)[0][0] for j in range(n)]
    unp=lambda e:[e[perm.index(i)] for i in range(n)]
    S_=[(s['id'],s['stimulus'],unp(s['exported'])) for s in C['samples']];random.seed(23);best=(-1,)
    for _ in range(3000):
        q=random.sample(S_,n+1);Ab=[]
        for j in range(n):
            c=modsolve([x+[1] for _,x,_ in q],[y[j] for _,_,y in q],p)
            if c is None:break
            Ab.append(c)
        else:
            f=lambda x:[(sum(a*b for a,b in zip(r[:n],x))+r[n])%p for r in Ab]
            good=[i for i,x,y in S_ if f(x)==y]
            if len(good)>best[0]:best=(len(good),Ab,good)
    _,Ab,good=best;A=[r[:n] for r in Ab];b=[r[n] for r in Ab];prev=Cp['initial_feedback'];m=[]
    for blk in Cp['blocks']:
        c=unp(blk);z=modsolve(A,[(v-bb)%p for v,bb in zip(c,b)],p);m+=[(zz-pp)%p for zz,pp in zip(z,prev)];prev=c
    msg=''.join(Cp['alphabet'][v] for v in m)
    if zlib.crc32(msg.encode())!=Cp['crc32']:
        for L in range(len(msg),0,-1):
            if zlib.crc32(msg[:L].encode())==Cp['crc32']:msg=msg[:L];break
    return msg+'|'+','.join(sorted(i for i,_,_ in S_ if i not in good))

@reg('Adjacent Powers')
def adjpow(d):
    D=J(d);P={a:b for _,a,b in D['probes']};inv={b:a for a,b in P.items()}
    return ','.join(str(inv[t]) for t in D['target'])

@reg('Phase Mesh')
def phasemesh(d):
    D=J(d);p=D['modulus'];N=D['nodes'];E={}
    for r in D['readings']:E[r['a'],r['b']]=r['delta'];E[r['b'],r['a']]=(-r['delta'])%p
    a0,v0=D['anchor'];ph={a0:v0}
    for v in N:
        if v==a0:continue
        c=collections.Counter([(v0+E[a0,v])%p]+[(v0+E[a0,w]+E[w,v])%p for w in N if w not in(a0,v)]);ph[v]=c.most_common(1)[0][0]
    for _ in range(3):
        for v in N:
            if v==a0:continue
            ph[v]=collections.Counter((ph[w]+E[w,v])%p for w in N if w!=v).most_common(1)[0][0]
    bad=sorted(r['id'] for r in D['readings'] if (ph[r['b']]-ph[r['a']])%p!=r['delta'])
    assert len(bad)==D['faults'],len(bad)
    return ','.join(str(ph[v]) for v in N)+'|'+','.join(bad)

@reg('Anonymous Scans')
def anonscans(d):
    D=J(d);G=D['global'];out=[]
    for s in sorted(D['scans'],key=lambda s:s['id']):
        best=(0,)
        for p,sg in signed_perms(3):
            c=collections.Counter(tuple(g[i]-sg[i]*l[p[i]] for i in range(3)) for l in s['points'] for g in G)
            t,k=c.most_common(1)[0]
            if k>best[0]:best=(k,p,sg,t)
        assert best[0]==D['matching_points'],best[0]
        _,p,sg,t=best;out.append(f"{s['id']}:"+','.join(map(str,list(p)+list(sg)+list(t))))
    return ';'.join(out)

def orients(cells):
    out=set()
    for fl in(1,-1):
        pts=[(fl*x,y) for x,y in cells]
        for _ in range(4):
            pts=[(y,-x) for x,y in pts];mx=min(x for x,_ in pts);my=min(y for _,y in pts)
            out.add(tuple(sorted((x-mx,y-my) for x,y in pts)))
    return out

def exact_cover(X,Y):
    # X: dict col->set(rows); Y: row->list cols. Algorithm X, yields solutions
    def sel(r):
        cols=[]
        for j in Y[r]:
            for i in X[j]:
                for k in Y[i]:
                    if k!=j:X[k].discard(i)
            cols.append(X.pop(j))
        return cols
    def desel(r,cols):
        for j in reversed(Y[r]):
            X[j]=cols.pop()
            for i in X[j]:
                for k in Y[i]:
                    if k!=j:X[k].add(i)
    def solve(sol):
        if not X:yield list(sol);return
        c=min(X,key=lambda c:len(X[c]))
        for r in list(X[c]):
            sol.append(r);cols=sel(r)
            yield from solve(sol)
            desel(r,cols);sol.pop()
    yield from solve([])

@reg('Polyform Foundry')
def foundry(d):
    D=J(d);W,H=D['width'],D['height'];holes={tuple(h) for h in D['holes']};cells={(x,y) for x in range(W) for y in range(H)}-holes
    Y={}
    for pid,sh in D['pieces'].items():
        an=tuple(D['anchors'][pid])
        for o in orients(sh):
            for dx in range(W):
                for dy in range(H):
                    pl=[(x+dx,y+dy) for x,y in o]
                    if all(c in cells for c in pl) and an in pl:Y[(pid,tuple(pl))]=[pid]+pl
    X={c:set() for c in list(cells)+list(D['pieces'])}
    for r,cs in Y.items():
        for c in cs:X[c].add(r)
    sols=[];g=exact_cover(X,Y)
    for s in g:
        sols.append(s)
        if len(sols)>1:break
    assert len(sols)==1,len(sols)
    return '|'.join(f'{pid}:'+','.join(f'{x}.{y}' for x,y in sorted(pl,key=lambda c:(c[1],c[0]))) for pid,pl in sorted(sols[0]))

def route_search(nodes,edges,cp,energy,risk,deadline,permit_color,discount,change_fee,gate_ok):
    import heapq
    src,dst=nodes[0],nodes[-1];adj=collections.defaultdict(list)
    for e in edges:adj[e['o']].append(e)
    cols=sorted({e['color'] for e in edges});full=(1<<len(cols))-1;ci={c:i for i,c in enumerate(cols)}
    p0=1 if src==cp[0] else 0
    h=[(0,0,[src],'',src,p0,0,-1,0,0,0)];seen=collections.defaultdict(list)
    while h:
        toll,tm,path,vid,u,pg,vu,lc,mask,en,rk=heapq.heappop(h)
        if u==dst and pg==2 and vu and mask==full:return path,vid,toll,tm
        k=(u,pg,vu,lc,mask)
        if any(a<=tm and b<=en and c<=rk for a,b,c in seen[k]):continue
        seen[k].append((tm,en,rk))
        for e in adj[u]:
            v=e['d']
            if en+e['energy']>energy or rk+e['risk']>risk:continue
            t=tm
            while not gate_ok(e,t):t+=1
            t+=e['dur']
            if t>deadline:continue
            base=e['toll']+(change_fee if lc!=-1 and lc!=e['color'] else 0)
            npg=pg+1 if pg<2 and v==cp[pg] else pg
            opts=[(base,vu,vid)]
            if pg>=1 and not vu and e['color']==permit_color:opts.append((base-e['toll']+max(0,e['toll']-discount),1,e['id']))
            for c,nv,nid in opts:heapq.heappush(h,(toll+c,t,path+[v],nid,v,npg,nv,e['color'],mask|1<<ci[e['color']],en+e['energy'],rk+e['risk']))

@reg('Blackout Timetable')
def blackout(d):
    Gx=J(d,'gate');Nw=J(d,'network');lo,hi=Gx['period_range'];sch={}
    for g in Gx['gates']:
        c=[(sum(((t-a)%p<s)!=bool(o) for t,o in g['observations']),p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p)]
        m=min(c)[0];c=[x for x in c if x[0]==m];assert m==g.get('faults',m) and len(c)==1,(g['gate'],c[:4],m);sch[g['gate']]=c[0][1:]
    E=[dict(id=e[0],o=e[1],d=e[2],toll=e[3],dur=e[4],energy=e[5],risk=e[6],color=e[7],gate=e[8]) for e in Nw['edges']]
    ok=lambda e,t:(t-sch[e['gate']][1])%sch[e['gate']][0]<sch[e['gate']][2]
    path,vid,toll,tm=route_search(Nw['nodes'],E,Nw['checkpoints'],Nw['energy'],Nw['risk'],Nw['deadline'],Nw['permit_color'],Nw['permit_discount'],Nw['change_fee'],ok)
    return ';'.join(f'{k}:{p},{a},{s}' for k,(p,a,s) in sorted(sch.items()))+'|'+'>'.join(path)+f'|{vid}|{toll}|{tm}'

@reg('Copper Ledger: Split Settlement')
def copper(d):
    Bl=J(d,'balances');Cl=J(d,'clearing');Me=J(d,'merchant');R=Cl['rates']
    cv=lambda r,a:(2*R[r][0]*a+R[r][1])//(2*R[r][1])
    off={}
    for t in {c['terminal'] for c in Cl['clock_calibration']}:
        off[t]=collections.Counter(c['raw']-c['trusted'] for c in Cl['clock_calibration'] if c['terminal']==t).most_common(1)[0][0]
    def dedup(L):
        s={};[s.setdefault(x['id'],x) for x in L];return list(s.values())
    P=dedup(Me['events']);C=dedup(Cl['credits']);RF=dedup(Me['refunds'])
    gp=collections.defaultdict(list);gc=collections.defaultdict(list)
    for p in P:gp[p['terminal'],p['auth'],p['rate'],cv(p['rate'],p['minor'])].append(p)
    for c in C:gc[c['terminal'],c['auth'],c['rate'],c['settled_minor']].append((c['raw_time']-off[c['terminal']],c))
    dest={}
    for k,ps in gp.items():
        ps=sorted(ps,key=lambda p:(p['time'],p['id']));cs=sorted(gc[k],key=lambda x:(x[0],x[1]['id']))
        assert len(ps)==len(cs),k
        for p,(t,c) in zip(ps,cs):
            assert t-p['time'] in(0,1),(k,p,t);dest[p['id']]=c['destination']
    bal=dict(Bl['opening']);pid={p['id']:p for p in P}
    for p in P:bal[p['source']]-=p['minor'];bal[dest[p['id']]]+=cv(p['rate'],p['minor'])
    for r in RF:
        p=pid[r['payment']];bal[p['source']]+=r['minor'];bal[dest[p['id']]]-=cv(p['rate'],r['minor'])
    diff=sorted((a,Bl['reported_close'][a]-bal[a]) for a in bal if Bl['reported_close'][a]!=bal[a])
    assert len(diff)==11,len(diff)
    return ','.join(f'{a}:{v}' for a,v in diff)

@reg('Black Pendulum: Phantom Clock')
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

@reg('Cipher Cages')
def killerlatin(d):
    from ortools.sat.python import cp_model
    D=J(d);n=D['size'];M=cp_model.CpModel();x=[M.NewIntVar(1,n,'') for _ in range(n*n)]
    for r in range(n):M.AddAllDifferent(x[r*n:(r+1)*n]);M.AddAllDifferent(x[r::n])
    for c in D['cages']:M.Add(sum(x[i] for i in c['cells'])==c['sum'])
    for i,v in D['givens']:M.Add(x[i]==v)
    s=cp_model.CpSolver();assert s.Solve(M)==cp_model.OPTIMAL
    g=[s.Value(v) for v in x];M.AddBoolOr([M.NewBoolVar('') for _ in range(0)] or [x[0]!=g[0]] if False else [])
    return ''.join(map(str,g))

@reg('Reservoir Relay')
def pipeflow(d):
    from ortools.graph.python import min_cost_flow
    D=J(d);n=D['nodes'];amt=next(v for k,v in D.items() if k not in('nodes','edges') and isinstance(v,int))
    f=min_cost_flow.SimpleMinCostFlow();ids=[]
    for e in D['edges']:ids.append(e[0]);f.add_arc_with_capacity_and_unit_cost(e[1],e[2],e[3],e[4])
    for i in range(n):f.set_node_supply(i,amt if i==0 else -amt if i==n-1 else 0)
    assert f.solve()==f.OPTIMAL
    fl=[(ids[a],f.flow(a)) for a in range(f.num_arcs()) if f.flow(a)>0]
    return f"{f.optimal_cost()}|"+','.join(f'{i}:{v}' for i,v in sorted(fl))

@reg('Fracture Plane')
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

@reg('Resonance Kernel')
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

@reg('Carry Cipher')
def carry(d):
    D=J(d);p=D['p'];P=D['probes'];sols=[]
    for a in range(1,p):
        cs={(y[0]-a*x[0])%p for x,y in P}
        if len(cs)!=1:continue
        c=cs.pop()
        for S0 in range(p):
            b=(c-S0)%p
            if b==0:continue
            ok=True
            for x,y in P:
                S=S0
                for xi,yi in zip(x,y):
                    if (a*xi+b+S)%p!=yi:ok=False;break
                    S=(3*S+5*xi+yi)%p
                if not ok:break
            if ok:sols.append((a,b,S0))
    assert len(sols)==1,sols;a,b,S=sols[0];ia=pow(a,-1,p);m=[]
    for y in D['target']:x=(y-b-S)*ia%p;m.append(x);S=(3*S+5*x+y)%p
    return bytes(m).decode().rstrip('\0')

@reg('Road Time Audit')
def roadaudit(d):
    from ortools.sat.python import cp_model
    D=J(d);E=D['edges'];idx={frozenset(e):i for i,e in enumerate(E)};sp=json.load(open(d+'/hdr.json'))['specification']
    lo,hi=map(int,re.search(r'\[(\d+),(\d+)\]',sp).groups());nf=int(re.search(r'(\w+)(?:-\w+)? totals are false',sp).group(1)) if re.search(r'(\d+) totals',sp) else None
    words={'Twenty-two':22};nf=nf or next((v for k,v in words.items() if k in sp),None)
    m=re.search(r'([\w-]+) totals are false',sp);w=m.group(1)
    num={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'seventeen':17,'eighteen':18,'nineteen':19,'twenty':20,'thirty':30,'forty':40}
    nf=int(w) if w.isdigit() else sum(num[p] for p in w.lower().split('-'))
    M=cp_model.CpModel();t=[M.NewIntVar(lo,hi,'') for _ in E];ok=[]
    for path,tot in D['itineraries']:
        b=M.NewBoolVar('');M.Add(sum(t[idx[frozenset((a,c))]] for a,c in zip(path,path[1:]))==tot).OnlyEnforceIf(b);ok.append(b)
    M.Add(sum(ok)==len(ok)-nf);s=cp_model.CpSolver();s.parameters.max_time_in_seconds=300;assert s.Solve(M) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ','.join(str(s.Value(v)) for v in t)

@reg('Quiet Carrier: Overlapping Frames')
def quietcarrier(d):
    import numpy as np
    R=J(d,'receiver');cap=np.frombuffer(open(d+'/capture.i16','rb').read(),'<i2').astype(np.int64)
    pl=np.frombuffer(open(d+'/pilot.i16','rb').read(),'<i2');s=np.sign(pl);runs=[];c=1
    for a,b in zip(s,s[1:]):
        if a==b:c+=1
        else:runs.append(c);c=1
    runs.append(c);base=min(runs);ext=[i+1 for i,r in enumerate(runs) if r>base];per=ext[0]
    sync=[int(c) for c in R['sync']];nb=R['payload_bytes'];ncw=nb*2;nbits=len(sync)+7*ncw;L=len(R['chip_candidates'][0])
    nch=nbits*L;lens=np.array([base+1 if (k+1)%per==0 else base for k in range(nch)]);offs=np.concatenate([[0],np.cumsum(lens)])
    seg=np.repeat(np.arange(nch),lens)
    out=None
    for code in R['chip_candidates']:
        cv=np.tile(np.array(code),nbits)
        w=cv[seg]
        for st in range(R['start_interval'][0],R['start_interval'][1]+1):
            if st+len(seg)>len(cap):break
            x=cap[st:st+len(seg)]*w
            # sum per bit
            bitsum=np.add.reduceat(x,offs[np.arange(0,nch,L)])
            b=(bitsum>0).astype(int)
            for pol in(0,1):
                bb=b^pol
                if list(bb[:len(sync)])!=sync:continue
                pay=bb[len(sync):]
                cw=[[pay[j*ncw+i] for j in range(7)] for i in range(ncw)]
                nib=[]
                for c in cw:
                    c=list(c);sy=(c[0]^c[2]^c[4]^c[6])|(c[1]^c[2]^c[5]^c[6])<<1|(c[3]^c[4]^c[5]^c[6])<<2
                    if sy:c[sy-1]^=1
                    nib.append(c[2]<<3|c[4]<<2|c[5]<<1|c[6])
                by=bytes(nib[i]<<4|nib[i+1] for i in range(0,ncw,2))
                if zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'):return by[:-4].decode()
    raise Exception('none')

@reg('Walking Survey')
def walking(d):
    D=J(d);G=D['base'];H,W=len(G),len(G[0]);Mv=D['moves'];Ob=D['observations'];sp=json.load(open(d+'/hdr.json'))['specification']
    m=re.search(r'Exactly (\w+) terrain',sp);num={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10}
    nf=int(m.group(1)) if m.group(1).isdigit() else num[m.group(1).lower()]
    base_dirs=[(0,-1),(1,0),(0,1),(-1,0)];maps=set()
    for r in range(4):
        for f in(1,-1):maps.add(tuple(base_dirs[(r+f*i)%4] for i in range(4)))
    res=set()
    for mp in maps:
        for y0 in range(H):
            for x0 in range(W):
                x,y=x0,y0;bad=G[y][x]!=Ob[0];ok=True
                for k,mv in enumerate(Mv):
                    dx,dy=mp[mv];x+=dx;y+=dy
                    if not(0<=x<W and 0<=y<H):ok=False;break
                    bad+=G[y][x]!=Ob[k+1]
                    if bad>nf:ok=False;break
                if ok and bad==nf:res.add((x0,y0,x,y))
    out=[f'{a},{b}|{c},{e}' for a,b,c,e in res]
    h=D.get('answer_sha256')
    for o in out+[f'{b},{a}|{e},{c}' for a,b,c,e in res]:
        if h and sha(o)==h:return o
    assert len(out)==1,out;return out[0]

@reg('Two Half-Rounds')
def halfrounds(d):
    D=J(d);h=D.get('answer_sha256');cands=[]
    for hiL in(1,0):
        sp=(lambda v:(v>>4,v&15)) if hiL else (lambda v:(v&15,v>>4));jn=(lambda L,R:L<<4|R) if hiL else (lambda L,R:R<<4|L)
        F={};G={};ok=True
        for x,y in D['probes']:
            L,R=sp(x);L2,R2=sp(y)
            if F.setdefault(R,L2^L)!=L2^L or G.setdefault(L2,R2^R)!=R2^R:ok=False
        if not ok:continue
        try:
            m=[]
            for y in D['target']:
                L2,R2=sp(y);R=R2^G[L2];L=L2^F[R];m.append(jn(L,R))
            s=bytes(m).decode().rstrip('\0');cands.append(s)
            if h and sha(s)==h:return s
        except (KeyError,UnicodeDecodeError):pass
    return cands[0]

@reg('Orphan Recurrence')
def orphanrec(d):
    D=J(d);p=D['p'];k=9;cs=collections.Counter()
    for s in D['probes']:
        rows=[(s[n-k:n][::-1],s[n]) for n in range(k,len(s))]
        c=modsolve([r for r,_ in rows[:k]],[y for _,y in rows[:k]],p)
        if c and all(sum(a*b for a,b in zip(r,c))%p==y for r,y in rows):cs[tuple(c)]+=1
    c=list(cs.most_common(1)[0][0]);T=list(D['terminal']);Ln=D.get('length',120);ic=pow(c[-1],-1,p)
    s=T[:]
    while len(s)<Ln:
        # s[n]=sum c_i s[n-i]; solve oldest: s[n-9]=(s[n]-sum_{i<9}c_i s[n-i])/c9
        nxt=s[k-1+1-1] if False else None
        new=(s[k-1]-sum(c[i]*s[k-2-i] for i in range(k-1)))*ic%p
        s=[new]+s
    h=D.get('answer_sha256');opts=[','.join(map(str,s[:9])),','.join(map(str,T[:9]))]
    for o in opts:
        if h and sha(o)==h:return o
    return opts[0]

@reg('Oblique Datum')
def oblique(d):
    D=J(d);sp=json.load(open(d+'/hdr.json'))['specification'];fr=collections.defaultdict(list)
    for t in D['calibration']:fr[t[1]].append(t)
    num={'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'eighteen':18,'nineteen':19,'twenty':20,'twenty-four':24,'twenty-two':22,'twenty-five':25,'twenty-six':26,'twenty-one':21,'twenty-three':23,'eleven':11,'ten':10,'seventeen':17}
    gen=num[re.search(r'(\w+) of \w+ calibration',sp).group(1).lower()];ntrue=num[re.search(r'([\w-]+) ranges give',sp).group(1).lower()]
    T={};random.seed(31)
    for f,L in fr.items():
        best=(0,)
        for _ in range(3000):
            q=random.sample(L,3);M=[];y=[]
            for _,_,lx,ly,gx,gy in q:M+= [[lx,ly,1,0,0,0],[0,0,0,lx,ly,1]];y+=[gx,gy]
            h=fsolve(M,y)
            if h is None or any(v.denominator!=1 for v in h):continue
            h=[int(v) for v in h]
            if h[0]*h[4]-h[1]*h[3]==0:continue
            sc=sum(h[0]*lx+h[1]*ly+h[2]==gx and h[3]*lx+h[4]*ly+h[5]==gy for _,_,lx,ly,gx,gy in L)
            if sc>best[0]:best=(sc,h)
            if sc==gen:break
        assert best[0]==gen,(f,best[0]);T[f]=best[1]
    ap=lambda h,x,y:(h[0]*x+h[1]*y+h[2],h[3]*x+h[4]*y+h[5])
    badc=sorted(t[0] for t in D['calibration'] if ap(T[t[1]],t[2],t[3])!=(t[4],t[5]))
    St=[(r[0],ap(T[r[1]],r[2],r[3]),r[4]) for r in D['ranges']]
    random.seed(37);found={}
    for _ in range(40000):
        q=random.sample(St,3);(i0,g0,r0)=q[0];M=[];y=[]
        for _,g,r in q[1:]:M.append([2*(g[k]-g0[k]) for k in range(2)]);y.append(r0-r+sum(v*v for v in g)-sum(v*v for v in g0))
        X=fsolve(M,y)
        if X is None or any(v.denominator!=1 for v in X):continue
        X=tuple(int(v) for v in X)
        if X in found:continue
        found[X]=[i for i,g,r in St if sum((X[k]-g[k])**2 for k in range(2))==r]
        if any(len(v)==ntrue for v in found.values()):break
    X=next(k for k,v in found.items() if len(v)==ntrue)
    return f'{X[0]},{X[1]}|'+','.join(badc)+'|'+','.join(sorted(i for i,_,_ in St if i not in found[X]))

@reg('Phantom Choir: Detuned Pilot')
def phantomchoir(d):
    import wave,numpy as np
    C=J(d,'receiver-card')
    def rd(f):
        w=wave.open(f);a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float);return a[:,0]-a[:,1],w.getframerate()
    pd,fs=rd(d+'/pilot.wav');nz=np.nonzero(np.abs(pd)>0)[0];g=np.nonzero(np.diff(nz)>20)[0][0]
    m1=nz[g]-nz[0]+1;m2=nz[-1]-nz[g+1]+1;f=Fr(m1,C['nominal_pilot_samples'][0]);assert Fr(m2,C['nominal_pilot_samples'][1])==f,(m1,m2)
    Dur=[int(n*f) for n in C['nominal_pilot_samples']];x,_=rd(d+'/receiver.wav')
    lo=[h/float(f) for h in C['low_nominal_hz']];hi=[h/float(f) for h in C['high_nominal_hz']];A=C['alphabet']
    def pw(seg,fr):
        t=np.arange(len(seg));return abs(np.dot(seg,np.exp(-2j*np.pi*fr*t/fs)))
    nsym=len(C['sync'])+C['payload_symbols']+7
    def demod(st,first):
        out='';pos=st
        for k in range(nsym):
            L=Dur[(first+k)%2];seg=x[pos:pos+L];pos+=L
            if len(seg)<L:return None
            r=max(range(4),key=lambda i:pw(seg,lo[i]));c=max(range(8),key=lambda i:pw(seg,hi[i]));out+=A[r*8+c]
            if k==len(C['sync'])-1 and out!=C['sync']:return None
        return out
    for first in(0,1):
        for st in range(C['start_interval'][0],C['start_interval'][1]+1):
            o=demod(st,first)
            if o:
                msg=o[6:6+C['payload_symbols']];crc=0
                for ch in o[6+C['payload_symbols']:]:crc=crc*32+A.index(ch)
                if zlib.crc32(msg.encode())==crc:return msg
    raise Exception('none')

@reg('Spectrum Card')
def spectrumcard(d):
    import wave,numpy as np
    C=J(d,'terminal-card')
    def rd(f):
        w=wave.open(f);return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
    tr,fs=rd(d+'/training.wav');x,_=rd(d+'/recording.wav');ts=C['training_symbols'];N=len(tr)//len(ts);F=Fr(N,C['nominal_training_samples'])
    cand=C['nominal_frequency_candidates']
    def powers(seg,fac):
        t=np.arange(len(seg));return np.array([abs(np.dot(seg,np.exp(-2j*np.pi*(c/fac)*t/fs))) for c in cand])
    best=None
    for fac in(float(F),1/float(F)):
        book={};score=0
        for i,ch in enumerate(ts):
            pw=powers(tr[i*N:(i+1)*N],fac);top=np.argsort(pw)[-2:];score+=pw[top].sum()/pw.sum();book[ch]=tuple(sorted(cand[j] for j in top))
        if len(set(book.values()))==32 and (best is None or score>best[0]):best=(score,fac,book)
    _,fac,book=best;A=C['alphabet'];inv={v:k for k,v in book.items()};ci={c:i for i,c in enumerate(cand)}
    nsym=len(C['sync'])+C['payload_symbols']+7
    def sym(seg):
        pw=powers(seg,fac);return max(book,key=lambda ch:pw[ci[book[ch][0]]]+pw[ci[book[ch][1]]])
    for dl in C['actual_duration_delta_candidates']:
        for first in(0,1):
            Ds=[N,N+dl] if first==0 else [N+dl,N]
            for st in range(C['start_interval'][0],C['start_interval'][1]+1):
                pos=st;out=''
                for k in range(nsym):
                    L=Ds[k%2];seg=x[pos:pos+L];pos+=L
                    if len(seg)<L:break
                    out+=sym(seg)
                    if k<len(C['sync']) and out[-1]!=C['sync'][k]:break
                if len(out)==nsym:
                    msg=out[6:6+C['payload_symbols']];crc=0
                    for ch in out[-7:]:crc=crc*32+A.index(ch)
                    if zlib.crc32(msg.encode())==crc:
                        return msg+'|'+','.join(f'{book[ch][0]}/{book[ch][1]}' for ch in A)
    raise Exception('none')

@reg('Cold Constellation: Twin Plates')
def coldconst(d):
    import numpy as np
    Ca=J(d,'catalog');P=J(d,'plate');st={s[0]:complex(s[1],s[2]) for s in Ca['stars']};tol=P['matching_tolerance'];lo,hi=P['scale_bounds']
    fid=[complex(*f) for f in P['fiducials']];cands=P['possible_fiducial_ids'];det=np.array([complex(*p) for p in P['detected_stars']])
    ids=list(st);cz=np.array([st[i] for i in ids]);sols=set()
    for refl in(0,1):
        cv=lambda z:z.conjugate() if refl else z
        for i in cands:
            for j in cands:
                if i==j:continue
                a=(fid[1]-fid[0])/(cv(st[j])-cv(st[i]))
                if not lo<=abs(a)<=hi:continue
                b=fid[0]-a*cv(st[i])
                m=[]
                for f in fid:
                    near=[k for k in cands if abs(a*cv(st[k])+b-f)<=tol*2]
                    if len(near)!=1:break
                    m.append(near[0])
                else:
                    if len(set(m))<5:continue
                    # refine by least squares on 5 fiducials
                    Z=np.array([cv(st[k]) for k in m]);F=np.array(fid);Mx=np.vstack([Z,np.ones(5)]).T
                    (a2,b2),*_=np.linalg.lstsq(Mx,F,rcond=None)
                    if max(abs(a2*Z+b2-F))>tol:continue
                    mp=a2*(cz.conj() if refl else cz)+b2
                    gen=[]
                    for k,z in zip(ids,mp):
                        if k in m:continue
                        dist=np.abs(det-z)
                        if dist.min()<=tol:gen.append(k)
                    sols.add((tuple(sorted(gen)),tuple(sorted(m))))
    good=[s for s in sols if len(s[0])==P['genuine_stars']]
    assert len(good)==1,[(len(a),b) for a,b in sols];g,m=good[0]
    return ','.join(g)+'|'+','.join(m)

@reg('Sparse Quadratic Instrument')
def sparsequad(d):
    D=J(d);p=D['p'];Pr=D['probes'];n=len(Pr[0][0]);prs=list(itertools.combinations(range(n),2))
    sp=json.load(open(d+'/hdr.json'))['specification'];num={'eighteen':18,'twelve':12,'fifteen':15,'sixteen':16,'twenty':20,'ten':10,'fourteen':14,'seventeen':17,'nineteen':19,'thirteen':13,'eleven':11}
    nf=num[re.search(r'(\w+) observations are false',sp).group(1).lower()]
    rows=[([1]+x+[x[i]*x[j]%p for i,j in prs],y) for x,y in Pr];nv=len(rows[0][0]);random.seed(41)
    for _ in range(200000):
        s=random.sample(rows,nv);c=modsolve([r for r,_ in s],[y for _,y in s],p)
        if c is None:continue
        sc=sum(sum(a*b for a,b in zip(r,c))%p==y for r,y in rows)
        if sc==len(rows)-nf:return ','.join(map(str,c))

@reg('Line of Sight')
def lineofsight(d):
    D=J(d);R=D['rays'];sp=json.load(open(d+'/hdr.json'))['specification']
    num={'eighteen':18,'twelve':12,'fifteen':15,'sixteen':16,'twenty':20,'fourteen':14,'seventeen':17,'nineteen':19,'thirteen':13}
    need=num[re.search(r'(\w+) rays have',sp).group(1).lower()]
    def on(X,s,dv):
        v=[X[i]-s[i] for i in range(3)];cr=(v[1]*dv[2]-v[2]*dv[1],v[2]*dv[0]-v[0]*dv[2],v[0]*dv[1]-v[1]*dv[0])
        return cr==(0,0,0) and sum(a*b for a,b in zip(v,dv))>0
    pts=collections.Counter()
    for (_,s1,d1),(_,s2,d2) in itertools.combinations(R,2):
        # solve s1+t d1 = s2+u d2 via least squares on 3 eq
        for (a,b) in((0,1),(0,2),(1,2)):
            det=d1[a]*(-d2[b])-(-d2[a])*d1[b]
            if det:break
        else:continue
        t=Fr((s2[a]-s1[a])*(-d2[b])-(-d2[a])*(s2[b]-s1[b]),det)
        X=[s1[i]+t*d1[i] for i in range(3)]
        if t>0 and all(v.denominator==1 for v in X):
            X=tuple(int(v) for v in X)
            if on(X,s2,d2):pts[X]+=1
    for X,_ in pts.most_common(10):
        g=[r[0] for r in R if on(X,r[1],r[2])]
        if len(g)==need:return f'{X[0]},{X[1]},{X[2]}|'+','.join(sorted(r[0] for r in R if r[0] not in g))
    raise Exception(pts.most_common(5))

@reg('Feedback Alphabet')
def feedbackalpha(d):
    D=J(d);Pr=D['probes'];q=251;best=None
    for a in range(q):
        for P in range(5,11):
            K=collections.defaultdict(collections.Counter);
            for m,c in Pr:
                K['iv'][(c[0]-m[0])%q]+=1
                for i in range(1,len(c)):K[i%P][(c[i]-m[i]-a*c[i-1])%q]+=1
            bad=sum(sum(v.values())-v.most_common(1)[0][1] for v in K.values())
            if best is None or bad<best[0]:best=(bad,a,P,{k:v.most_common(1)[0][0] for k,v in K.items()})
    bad,a,P,K=best;t=D['target'];m=[(t[0]-K['iv'])%q]+[(t[i]-K[i%P]-a*t[i-1])%q for i in range(1,len(t))]
    s=bytes(m).decode().rstrip('\0');return s

@reg('Locked Circuit: Clockwork Labyrinth')
def labyrinth(d):
    import heapq
    D=J(d);G=D['rows'];H,W=len(G),len(G[0]);TL=D['time_limit']
    find=lambda ch:[(r,c) for r in range(H) for c in range(W) if G[r][c]==ch]
    s=find('S')[0];keys=[k for k in 'abc' if find(k)];doors=[k for k in 'ABC' if find(k)]
    allk=sum(1<<'abc'.index(k) for k in keys);alld=sum(1<<'ABC'.index(k) for k in doors)
    mv={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0)}
    h=[(0,'',s,0,0,0)];seen=set()
    while h:
        t,path,(r,c),pk,op,bits=heapq.heappop(h)
        if G[r][c]=='X':return f'{t}|{path}'
        k=((r,c),pk,op,bits,t%5)
        if k in seen:continue
        seen.add(k)
        if t+1<=TL:heapq.heappush(h,(t+1,path+'W',(r,c),pk,op,bits))
        for m,(dr,dc) in mv.items():
            nr,nc=r+dr,c+dc
            if not(0<=nr<H and 0<=nc<W):continue
            ch=G[nr][nc]
            if ch=='#':continue
            nt=t+(3 if ch=='~' else 1)
            if nt>TL:continue
            npk,nop,nb=pk,op,bits
            if ch in 'abc':npk|=1<<'abc'.index(ch)
            elif ch in 'ABC':
                i='ABC'.index(ch)
                if not op>>i&1:
                    if not (pk>>i&1):continue
                    nop|=1<<i
            elif ch in '1234':nb^=1<<(int(ch)-1)
            elif ch=='!' and bits!=15:continue
            elif ch=='%' and (bits&5)!=5:continue
            elif ch=='?' and nt%5 not in(0,1):continue
            elif ch=='X' and not(pk==allk and op==alld and bits==15):continue
            heapq.heappush(h,(nt,path+m,(nr,nc),npk,nop,nb))
    raise Exception('no route')

@reg('Projective Alphabet')
def projalpha(d):
    D=J(d);p=D['p'];Pr=D['probes'];INF=p;random.seed(43)
    def ap(m,x):
        a,b,c,dd=m
        if x==INF:return a*pow(c,-1,p)%p if c else INF
        den=(c*x+dd)%p;return INF if den==0 else (a*x+b)*pow(den,-1,p)%p
    best=(0,)
    fin=[(x,y) for x,y in Pr if x!=INF and y!=INF]
    for _ in range(3000):
        q=random.sample(fin,3)
        for norm in('d','c'):
            # unknowns a,b,c (d=1) or a,b,d (c=1)
            M=[];Y=[]
            for x,y in q:
                if norm=='d':M.append([x,1,(-x*y)%p]);Y.append(y)
                else:M.append([x,1,(-y)%p]);Y.append(x*y%p)
            s=modsolve(M,Y,p)
            if s is None:continue
            m=(s[0],s[1],s[2],1) if norm=='d' else (s[0],s[1],1,s[2])
            if (m[0]*m[3]-m[1]*m[2])%p==0:continue
            sc=sum(ap(m,x)==y for x,y in Pr)
            if sc>best[0]:best=(sc,m)
    m=best[1];inv={ap(m,x):x for x in range(p+1)}
    return bytes(inv[y] for y in D['target']).decode().rstrip('\0')

@reg('Feedback Cell')
def feedbackcell(d):
    D=J(d);p=D['p'];Pr=D['probes'];c=collections.Counter()
    for (s1,i1,o1),(s2,i2,o2) in itertools.combinations(Pr,2):
        M=[[s1,i1],[s2,i2]];sol=modsolve(M,[o1,o2],p)
        if sol:c[tuple(sol)]+=1
    a,b=c.most_common(1)[0][0];S=D['terminal'];ia=pow(a,-1,p)
    for x in reversed(D['inputs']):S=(S-b*x)*ia%p
    return str(S)

@reg('Root Register')
def rootreg(d):
    import numpy as np
    D=J(d);p=D['p'];C=D['coefficients'];h=D.get('answer_sha256')
    x=np.arange(p,dtype=np.int64);res=[]
    for cs in (C[::-1],C):
        v=np.zeros(p,np.int64)
        for c in cs:v=(v*x+c)%p
        r=np.nonzero(v==0)[0];o=','.join(map(str,sorted(r.tolist())));res.append(o)
        if h and sha(o)==h:return o
    return res[0]

@reg('Exponent Ledger')
def expledger(d):
    D=J(d);p=D['p'];n=p-1;E=[]
    for g,y in D['calibration']:
        tab={};v=1
        for e in range(n):tab.setdefault(v,e);v=v*g%p
        E.append(tab[y])
    k=len(E);m=[]
    for j,t in enumerate(D['target']):
        e=E[j%k];c=[x for x in range(256) if pow(x,e,p)==t]
        m.append(next((x for x in c if 32<=x<127),c[0] if c else 0))
    return bytes(m).decode()

@reg('Split Codeword')
def splitcw(d):
    D=J(d);p=D['p'];O=D['observations'];deg=9;random.seed(47)
    pts=[(x,(y-pow(x,deg,p))%p) for x,y in O]
    for _ in range(20000):
        q=random.sample(pts,deg)
        if len({x for x,_ in q})<deg:continue
        c,_=gsolve(q,deg,p);c=c+[1]
        sc=sum(sum(a*pow(x,j,p) for j,a in enumerate(c))%p==(y) for x,y in O)
        if sc==len(O)-5:
            r=[x for x in range(p) if sum(a*pow(x,j,p) for j,a in enumerate(c))%p==0]
            if len(r)==deg:return ','.join(map(str,r))

@reg('Trellis Echo')
def trellis(d):
    K=J(d,'known');Cp=J(d,'capture');nc=K['output_channels'];mem=K['memory'];ns=1<<mem;par=lambda v:bin(v).count('1')&1
    def enc_x(bits):
        h=0;xs=[]
        for b in bits:x=(h<<1)|b;xs.append(x);h=x&(ns-1)
        return xs
    data=[]
    for t in K['training']:
        xs=enc_x([int(c) for c in t['input']]);o=t['output'] if 'output' in t else t['encoded']
        data.append((xs,[int(c) for c in o]))
    ch=[]
    for j in range(nc):
        ch.append(max(((m,pp) for m in range(1,32) for pp in(0,1)),key=lambda mp:sum(par(x&mp[0])^mp[1]==o[k*nc+j] for xs,o in data for k,x in enumerate(xs))))
    E=[int(c) for c in Cp['encoded']];T=len(E)//nc;INF=10**9
    cost=[0]+[INF]*(ns-1);back=[]
    for k in range(T):
        r=E[k*nc:(k+1)*nc];nw=[INF]*ns;bp=[None]*ns
        for s in range(ns):
            if cost[s]>=INF:continue
            for b in(0,1):
                x=(s<<1)|b;ns_=x&(ns-1);cst=cost[s]+sum((par(x&m)^pp)!=r[j] for j,(m,pp) in enumerate(ch))
                if cst<nw[ns_]:nw[ns_]=cst;bp[ns_]=(s,b)
        cost=nw;back.append(bp)
    s=0;bits=[]
    for k in range(T-1,-1,-1):ps,b=back[k][s];bits.append(b);s=ps
    bits=bits[::-1][:T-Cp['tail_bits']]
    by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
    assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
    return by[:-4].decode()+'|'+','.join(str(m) for m,_ in ch)+'|'+''.join(str(pp) for _,pp in ch)

@reg('Triangular Function')
def trifunc(d):
    D=J(d);w=D['width'];Pr=D['probes'];F=[]
    for i in range(w):
        pairs=[None] if i<2 else list(itertools.combinations(range(i),2));found=None
        for pr in pairs:
            rows=[]
            for x,y in Pr:
                rhs=((y>>i)^(x>>i))&1
                if pr:rhs^=(x>>pr[0])&(x>>pr[1])&1
                rows.append(((x&((1<<i)-1))<<1|1,rhs))
            sol=gf2solve_any(rows,i+1)
            if sol is not None:found=(pr,sol);break
        assert found,i;F.append(found)
    out=bytearray()
    for y in D['target']:
        x=0
        for i,(pr,sol) in enumerate(F):
            v=((y>>i)&1)^(sol&1)^(bin((x&((1<<i)-1))&(sol>>1)).count('1')&1)
            if pr:v^=(x>>pr[0])&(x>>pr[1])&1
            x|=v<<i
        out+=x.to_bytes(3,'little')
    return bytes(out).rstrip(b'\0').decode()

def gf2solve_any(rows,n):
    piv={}
    for v,b in rows:
        for p_ in sorted(piv,reverse=True):
            if v>>p_&1:v^=piv[p_][0];b^=piv[p_][1]
        if v:
            p_=v.bit_length()-1
            for q in list(piv):
                if piv[q][0]>>p_&1:piv[q]=(piv[q][0]^v,piv[q][1]^b)
            piv[p_]=(v,b)
        elif b:return None
    return sum(piv[p_][1]<<p_ for p_ in piv)

@reg('Serial Operators')
def serialops(d):
    D=J(d);p=D['p'];G=collections.defaultdict(list);fn={}
    for L,x,y in D['probes']:G[L].append((x,y))
    for L,pts in G.items():
        c=collections.Counter()
        for (x1,y1),(x2,y2) in itertools.combinations(pts,2):
            if (x1-x2)%p:a=(y1-y2)*pow(x1-x2,-1,p)%p;c[(a,(y1-a*x1)%p)]+=1
        fn[L]=c.most_common(1)[0][0]
    v=D['terminal']
    for L in reversed(D['program']):a,b=fn[L];v=(v-b)*pow(a,-1,p)%p
    return str(v)

@reg('Anisotropic Survey')
def aniso(d):
    D=J(d);B=D['base'];U=[tuple(u) for u in D['unlabelled']];best=(0,)
    for sw in(0,1):
        for sx in [s*g for s in range(2,7) for g in(1,-1)]:
            for sy in [s*g for s in range(2,7) for g in(1,-1)]:
                c=collections.Counter()
                for _,x,y in B:
                    a,b=(y,x) if sw else (x,y)
                    for u,v in U:c[(u-sx*a,v-sy*b)]+=1
                o,k=c.most_common(1)[0]
                if k>best[0]:best=(k,sw,sx,sy,o)
    k,sw,sx,sy,o=best;Us=set(U);lab=[]
    for L,x,y in B:
        a,b=(y,x) if sw else (x,y)
        if (sx*a+o[0],sy*b+o[1]) in Us:lab.append(L)
    return ','.join(sorted(lab))

def solve_dir(d, aliases=None):
    h = json.load(open(d + '/hdr.json')); t = h['record']
    if t not in S and aliases: t = aliases.get(t) or aliases.get(h['specification'].strip(), t)
    t0 = time.time(); a = S[t](d)
    try: hv = J(d).get('answer_sha256')
    except Exception: hv = None
    tag = 'hash OK' if hv and hv == sha(a) else ('HASH MISMATCH' if hv else 'no hash')
    print(f'    {t[:40]:40} {time.time()-t0:6.1f}s  {tag:13} {a[:60]}', flush=True)
    return a


# =====================================================================
# Dispatch route + stage chain
# =====================================================================
L = open(sys.argv[1]).read().split('\n'); H = json.loads(L[0])
CT = {int(l.split('|', 1)[0]): base64.b85decode(l.split('|', 1)[1]) for l in L[1:] if l.strip()}
Y = H['layers']; n = len(Y)

@lru_cache(None)
def g(l, u, c):             # best total reward from layer l at node u with budget c left
    if l == n: return 0
    return max((r + g(l+1, v, c-k) for p, v, k, r in Y[l] if p == u and k <= c), default=-10**9)
u, c, seq = 0, H['budget'], []
for l in range(n):
    t = g(l, u, c)
    v, k, r = min((v, k, r) for p, v, k, r in Y[l] if p == u and k <= c and r + g(l+1, v, c-k) == t)
    seq.append(v); u = v; c -= k
prev = ''.join(H['glyphs'][l][v] for l, v in enumerate(seq)); print('dispatch:', prev)

def dec(s, prev):
    c = CT[s]; k = hashlib.shake_256(b'WP' + struct.pack('>I', s) + prev.encode()).digest(len(c))
    return zlib.decompress(bytes(a ^ b for a, b in zip(c, k)))

for s in range(1, max(CT) + 1):
    x = dec(s, prev)
    if s == max(CT): print('FLAG:', x.decode()); break
    print(f'stage {s}'); ans = []
    for ci, case in enumerate(json.loads(x)['cases']):
        d = f'work_winter/s{s}/c{ci}'; os.makedirs(d, exist_ok=True)
        ev = case['observations']; ev = json.loads(ev) if isinstance(ev, str) else ev
        for e in ev:
            nm = e['name'].replace('/', '_')
            if 'json' in e: json.dump(e['json'], open(f'{d}/{nm}', 'w'))
            elif 'base64' in e: open(f'{d}/{nm}', 'wb').write(base64.b64decode(e['base64']))
            elif 'hex' in e: open(f'{d}/{nm}', 'wb').write(bytes.fromhex(e['hex']))
        json.dump({'record': case['record'], 'specification': case['specification']}, open(f'{d}/hdr.json', 'w'))
        ans.append(solve_dir(d))
    prev = '\n'.join(ans)
