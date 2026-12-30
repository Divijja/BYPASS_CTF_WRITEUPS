#!/usr/bin/env python3
"""FEDRA Blackout Logs - complete solver (single file).

usage:  python3 fedra_solve.py FEDRA_Blackout_Logs.img
needs:  pip install numpy ortools

Layer 1: BLKCAP7 record image -> committed archive (tag unscrambling, hash tree, XOR parity)
Layer 2: BLKT2 sector disk    -> dispatch key (HIX2 hash chain + PLF2 fragment pairing)
Layer 3: PLX4 vault           -> 16 stages x 2 puzzles; stage 17 inflates to the flag
Intermediate stage files are written to ./work_fedra/
"""
import json, glob, os, hashlib, hmac, zlib, struct, itertools, collections, math, base64, random, re, sys, time
from fractions import Fraction as Fr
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

@reg('Carved Record Trail')
def carved(d):
    o=J(d);img=base64.b64decode(o['image']);M=bytes.fromhex('9d5352');rec={}
    i=img.find(M)
    while i>=0:
        p=i+3
        if p+23<=len(img):
            l=img[p+22];e=p+23+l
            if e+20<=len(img) and struct.unpack('>I',img[e+16:e+20])[0]==zlib.crc32(img[p:e+16]) and hashlib.sha256(img[p:e]).digest()[:16]==img[e:e+16]:
                rec[img[e:e+16]]=(struct.unpack('>H',img[p:p+2])[0],img[p+6:p+22],img[p+23:e])
        i=img.find(M,i+1)
    h=bytes.fromhex(o['terminal']);ch=[]
    while h!=bytes(16): ch.append(rec[h]);h=rec[h][1]
    return b''.join(c[2] for c in reversed(ch)).decode()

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

@reg('Calibration Film')
def film(d):
    C=J(d,'card');P=open(files(d,'.ppm')[0],'rb').read()
    w,h=C.get('width'),C.get('height');px=P[len(P)-w*h*3:];pr={}
    for c in C['calibration']:
        for s in c['samples']:pr[s]=c['nibble']
    sh=C['row_left_shifts'];n=[]
    for y in range(h):
        r=[pr[px[(y*w+x)*3]] for x in range(w)];s=sh[y]%w
        n+=r[-s:]+r[:-s] if s else r
    b=bytes(n[i]<<4|n[i+1] for i in range(0,len(n)-1,2))[:C['size']]
    assert sha(b)==C['archive_sha256'];return b[256:304].decode()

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

@reg('Textile Codec')
def textile(d):
    C=J(d,'codec');K=J(d,'archive')
    T={w['index']:collections.Counter(w['observations']).most_common(1)[0][0] for w in C['witnesses']}
    tab=[T[i] for i in range(len(T))];B={}
    for f in files(d,'.dat'):
        b=open(f,'rb').read();cr,sz,pt=struct.unpack('>IHB',b[:7]);r=b[7:]
        if len(r)%2 or 0 in r[::2] or sum(r[::2])!=sz or max(r[1::2])>=len(tab):continue
        t=tab[:];L=[]
        for c,i in zip(r[::2],r[1::2]):
            for _ in range(c):
                v=t.pop(i);t.insert(0,v);L.append(v)
        o=sorted(range(sz),key=lambda i:(L[i],i))
        for st in range(sz):
            x=[];q=st
            for _ in range(sz):q=o[q];x.append(L[q])
            if zlib.crc32(bytes(x))==cr:B[bytes(x)]=(cr,pt)
    sol=[]
    def back(k,ch):
        if int(ch[0][:2])!=k or ch[0][2:3]!=b'|':return
        if k==0:
            if B[ch[0]][1]==0:sol.append(ch)
            return
        for x,(c,pt) in B.items():
            if c&255==B[ch[0]][1]:back(k-1,[x]+ch)
    for x in B:
        if B[x][0]==K['terminal_crc32']:back(K['parts']-1,[x])
    for ch in sol:
        if K['archive_sha256'] in (sha(b''.join(ch)),sha(b''.join(c[3:] for c in ch))):return b''.join(c[3:] for c in ch).decode()

@reg('Transposed Bitplanes')
def bitplanes(d):
    C=J(d,'card');Sm=C['samples'];n=C['size'];P=[]
    for k in range(8):
        b=open([f for f in files(d,'.rle') if base(f)==str(k)][0],'rb').read();v=[]
        for i in range(0,len(b),5):v+=[b[i]]*struct.unpack('<I',b[i+1:i+5])[0]
        P.append(v)
    out=[0]*n
    for j in range(8):
        c,i,p=max((sum(((x>>i)&1)^p==(y>>j)&1 for x,y in Sm),i,p) for i in range(8) for p in(0,1))
        for t in range(n):out[t]|=(P[j][t]^p)<<i
    b=bytes(out);assert sha(b)==C['archive_sha256'];return b[256:304].decode()

@reg('Masked Parity Volume')
def parityvol(d):
    D=J(d);pr=D['probes'];m=[]
    for j in range(7):
        c,i,k=max(((q:=collections.Counter(a[i]^b[j] for a,b in pr).most_common(1)[0])[1],i,q[0]) for i in range(7));m.append((i,k))
    o=b''
    for r in D['target']:
        x=[None]*7
        for j,v in enumerate(r):
            if v is not None:x[m[j][0]]=v^m[j][1]
        if None in x:
            z=x.index(None);q=0
            for v in x:
                if v is not None:q^=v
            x[z]=q
        o+=bytes(x[:6])
    return o.decode().rstrip('\0')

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

@reg('Fragment Pool')
def fpool(d):
    D=J(d);P=collections.defaultdict(lambda:collections.defaultdict(set))
    for h in D['pages']:
        b=bytes.fromhex(h)
        if len(b)>10 and zlib.crc32(b[:-4])==struct.unpack('<I',b[-4:])[0]:P[b[:4],b[5]][b[4]].add(b[6:-4])
    F={}
    for (i,n),v in P.items():
        if len(v)<n:continue
        for c in itertools.product(*[v[k] for k in range(n)]):
            f=b''.join(c)
            if len(f)==38 and zlib.crc32(f[:34])==struct.unpack('<I',f[34:])[0] and hashlib.blake2s(f[:22],digest_size=12).digest()==f[22:34]:F[f[22:34]]=(struct.unpack('<H',f[:2])[0],f[2:14],f[14:22])
    t=bytes.fromhex(D['terminal']);c=[]
    while t in F:c.append(F[t]);t=F[t][1]
    return b''.join(x[2] for x in reversed(c)).decode()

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

@reg('Anonymous Erasure Rows')
def erasure(d):
    D=J(d);p=D['p'];LX=dict(map(tuple,D['lane_calibration']));G=collections.defaultdict(list)
    for s,l,v in D['packets']:G[s].append((LX[l],v))
    k=D.get('coefficients',6);o=b''
    for s in sorted(G):c,ok=gsolve(G[s],k,p);assert ok;o+=bytes(c)
    return o.decode()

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

@reg('Redundant Delta Log')
def deltalog(d):
    D=J(d);S_=collections.defaultdict(list);o=''
    for r in D['rows']:S_[r[0]].append(r)
    for s in sorted(S_):
        f=set()
        for w in itertools.product(*[sorted({r[3][i] for r in S_[s]}) for i in range(len(S_[s][0][3]))]):
            _,k,p,_,crc=S_[s][0];x=[]
            for v in w:p=v^p^k;x.append(p)
            if zlib.crc32(bytes(x))==crc:f.add(bytes(x))
        assert len(f)==1;o+=f.pop().decode()
    return o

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

@reg('Affine Transport')
def affine(d):
    C=J(d,'card');e=open(files(d,'.bin')[0],'rb').read();Sm=C['calibration']
    n,a,b=max((sum((a*x+b)%256==y for x,y in Sm),a,b) for a in range(1,256,2) for b in range(256))
    i=pow(a,-1,256);p=C['initial_feedback'];o=bytearray()
    for y in e:o.append(((y-b)*i%256)^p);p=y
    assert sha(bytes(o))==C['archive_sha256'];return o[256:304].decode()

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

# =====================================================================
# Container code: BLKT2 dispatch chain, PLX4 stages, PLR4 records
# =====================================================================

def sectors(d): return [d[i:i+512] for i in range(0, len(d), 512)]

def blkt_dispatch(d):
    S = sectors(d); h = d[6:38]; HX = {}
    for s in S:
        if s[:4] == b'HIX2':
            HX[s[50:82]] = (*struct.unpack('>HI', s[4:10]), s[10:18], s[18:50])
    chain = []
    while h in HX: chain.append((h, HX[h])); h = HX[h][3]
    chain.reverse()
    P = [(s[4], s[9:25]) for s in S if s[:4] == b'PLF2']
    A = [p[1] for p in P if p[0] == 0]; B = [p[1] for p in P if p[0] == 1]
    out = b''
    for dg, (q, t, id_, prev) in chain:
        pre = struct.pack('>HI', q, t) + id_ + prev; pi = int.from_bytes(prev, 'big')
        for a in A:
            for b in B:
                x = (int.from_bytes(a + b, 'big') ^ pi).to_bytes(32, 'big')
                if hashlib.sha256(pre + x).digest() == dg: out += x; break
            else: continue
            break
    recs = [out[i:i+32] for i in range(0, len(out), 32)]
    ch = {r[1]: r[3:3+r[2]] for r in recs if r[:1] == b'D'}
    return zlib.decompress(b''.join(ch[k] for k in sorted(ch))).decode()

def plx_load(d):
    G = {}
    for s in sectors(d):
        if s[:4] != b'PLX4': continue
        g, x, k, n = struct.unpack('>4H', s[4:12])
        if n <= 480 and zlib.crc32(s[:12+n]) == int.from_bytes(s[12+n:16+n], 'big'):
            G.setdefault(g, {})[x] = s[12:12+n]
    return {g: b''.join(v[j] for j in sorted(v)) for g, v in G.items()}

def plx_dec(G, seq, prev, dom):
    c = G[seq]; k = hashlib.shake_256(dom + struct.pack('>I', seq) + prev.encode()).digest(len(c))
    return bytes(a ^ b for a, b in zip(c, k))

def unpack_records(raw, out):
    assert raw[:4] == b'PLR4'
    p = 4; dirs = []
    while p < len(raw):
        hl, fc = struct.unpack('>II', raw[p:p+8]); p += 8
        hdr = json.loads(raw[p:p+hl]); p += hl
        o = f'{out}/r{len(dirs)+1}'; os.makedirs(o, exist_ok=True)
        json.dump(hdr, open(f'{o}/hdr.json', 'w'))
        for _ in range(fc):
            nl, sz = struct.unpack('>HI', raw[p:p+6]); p += 6
            nm = raw[p:p+nl].decode(); p += nl; b = raw[p:p+sz]; p += sz
            safe = re.sub(r'[^A-Za-z0-9._-]', '_', nm).lstrip('.') or 'x'
            open(f'{o}/{safe}', 'wb').write(b)
        dirs.append(o)
    return dirs

def solve_dir(d, aliases=None):
    h = json.load(open(d + '/hdr.json')); t = h['record']
    if t not in S and aliases: t = aliases.get(t) or aliases.get(h['specification'].strip(), t)
    t0 = time.time(); a = S[t](d)
    try: hv = J(d).get('answer_sha256')
    except Exception: hv = None
    tag = 'hash OK' if hv and hv == sha(a) else ('HASH MISMATCH' if hv else 'no hash')
    print(f'    {t[:40]:40} {time.time()-t0:6.1f}s  {tag:13} {a[:60]}', flush=True)
    return a

def run_plx_vault(img, dom, dispatch, work, last):
    """Stages 1..last-1 hold puzzles; stage `last` holds the flag."""
    G = plx_load(img); prev = dispatch
    for seq in range(1, last + 1):
        x = zlib.decompress(plx_dec(G, seq, prev, dom))
        if seq == last: return x.decode()
        print(f'stage {seq}')
        dirs = unpack_records(x, f'{work}/s{seq}')
        prev = '\n'.join(solve_dir(d) for d in dirs)


# =====================================================================
# Layer 1: BLKCAP7
# =====================================================================
H = lambda x: hashlib.sha256(x).hexdigest()

def layer1(d):
    jl, n = struct.unpack('<II', d[8:16]); m = json.loads(d[16:16+jl]); o = 16 + jl
    # physical tag = XOR of per-bit images of the logical address, plus a mask
    cal = m['calibration']; mask = dict(cal)[0]
    bits = {l: p ^ mask for l, p in cal if l and l & (l - 1) == 0}
    miss = [1 << i for i in range(16) if 1 << i not in bits]
    left = [1 << i for i in range(16) if 1 << i not in bits.values()]
    def enc(l, b):
        r = mask
        for k, v in b.items():
            if l & k: r ^= v
        return r
    wiring = next({**bits, **dict(zip(miss, p))} for p in itertools.permutations(left)
                  if all(enc(l, {**bits, **dict(zip(miss, p))}) == q for l, q in cal))
    inv = {enc(l, wiring): l for l in range(65536)}
    rec = collections.defaultdict(list)
    for i in range(n):
        r = d[o + i*1040: o + (i+1)*1040]
        mg, t, g, k, _, sz = struct.unpack('<4sHHBBH', r[:12])
        if mg == b'BSEC' and zlib.crc32(r[:1036]) == struct.unpack('<I', r[1036:])[0]:
            rec[inv[t], g].append((k, r[12:1036]))
    def get(l, g, h): return next(x for x in rec[l, g] if H(x[1]) == h)
    ext = []
    def walk(ref):                         # follow only blocks committed by the root
        k, body = get(*ref); j = json.loads(body.rstrip(b'\0'))
        if k == 3: ext.extend(j if isinstance(j, list) else [j]); return
        for r in (j if isinstance(j, list) else next(v for v in j.values() if isinstance(v, list))): walk(r)
    for r in m['root']: walk(r)
    ext.sort(key=lambda e: e['extent'])
    arc = b''
    for e in ext:
        g = e['generation']
        ch = [[b for k, b in rec.get((a, g), []) if k == 1] for a in e['lanes']]
        pc = [b for k, b in rec.get((e['parity'], g), []) if k == 2]
        ms = [i for i, c in enumerate(ch) if not c]
        def cands():
            if not ms: yield from (list(c) for c in itertools.product(*ch)); return
            for p in pc:                   # rebuild the single missing lane from parity
                for c in itertools.product(*[c or [None] for c in ch]):
                    c = list(c); x = int.from_bytes(p, 'big')
                    for z in c:
                        if z is not None: x ^= int.from_bytes(z, 'big')
                    c[ms[0]] = x.to_bytes(1024, 'big'); yield c
        arc += next(b''.join(c) for c in cands() if H(b''.join(c)) == e['digest'])
    arc = arc[:m['compressed_length']]
    raw = zlib.decompress(arc)
    assert m['archive_sha256'] in (H(arc), H(raw))
    return raw


if __name__ == '__main__':
    img = open(sys.argv[1], 'rb').read()
    inner = layer1(img); print('layer 1: archive', len(inner), 'bytes')
    disp = blkt_dispatch(inner); print('layer 2:', disp)
    print('FLAG:', run_plx_vault(inner, b'BA', disp, 'work_fedra', 17))
