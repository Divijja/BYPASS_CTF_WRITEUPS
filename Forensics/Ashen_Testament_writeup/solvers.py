"""Ashen Testament: one function per puzzle, in the order the archives unlock.

stageNN_R solves archive NN, puzzle R (stageNN solves both). Each reads st/NN/R/ and
saves its answer as NN.R.ans, which solve.py uses to decrypt the next archive."""
import json,hashlib,itertools,collections
from ortools.sat.python import cp_model

# ---- shared helpers: linear algebra mod p, polynomial evaluation, answer/file access ----
def rref(M,n,p):
    M=[[x%p for x in r] for r in M];pv=[];k=0
    for c in range(n):
        j=next((j for j in range(k,len(M)) if M[j][c]),None)
        if j is None:continue
        M[k],M[j]=M[j],M[k];iv=pow(M[k][c],-1,p);M[k]=[x*iv%p for x in M[k]]
        for j in range(len(M)):
            if j!=k and M[j][c]:
                f=M[j][c];M[j]=[(x-f*y)%p for x,y in zip(M[j],M[k])]
        pv.append(c);k+=1
    return M,pv
def solve(M,n,p):
    M,pv=rref(M,n,p)
    if any(r[n] for r in M[len(pv):]):return None
    s=[0]*n
    for i,c in enumerate(pv):s[c]=M[i][n]
    return s
def ev(P,x,p):
    r=0
    for c in reversed(P):r=(r*x+c)%p
    return r
j=lambda v:','.join(map(str,v))
def save(q,r,o=None):
    b=r if isinstance(r,bytes) else r.encode()
    open(q+'.ans','wb').write(b);print(q,b[:300], 'sha '+str(hashlib.sha256(b).hexdigest()==o['answer_sha256']) if o and 'answer_sha256' in o else '')
def load(f):return json.load(open('st/'+f))

# ---- transit routing with vouchers, colours, budgets and gate times (14.2, 48.2, 54.2) ----
def route(n,S=None):
    """edges: id,o,d,toll,dur,en,risk,color,(gate | p,a,s)"""
    N=n['nodes'];A=collections.defaultdict(list);ix={v:i for i,v in enumerate(N)};cols=set()
    for e in n['edges']:
        g=S[e[8]] if S else e[8:11];A[e[1]].append((*e[:8],g));assert ix[e[1]]<ix[e[2]];cols.add(e[7])
    full=sum(1<<c for c in cols);cp=n['checkpoints'];B={v:collections.defaultdict(list) for v in N}
    B[N[0]][(-1,0,0,0)]=[(0,0,0,0,((N[0],),''))]
    def add(v,st,lab):
        c,t,en,rk,key=lab;q=B[v][st]
        for d in q:
            if d[0]<=c and d[1]<=t and d[2]<=en and d[3]<=rk and (d[0]<c or d[4]<=key):return
        q[:]=[d for d in q if not(c<=d[0] and t<=d[1] and en<=d[2] and rk<=d[3] and (c<d[0] or key<=d[4]))];q.append(lab)
    for u in N[:-1]:
        for (col,m,k,v),q in B[u].items():
            for i,_,w,toll,du,en,rk,cl,(p,a,s) in A[u]:
                if k<len(cp) and ix[w]>ix[cp[k]]:continue
                k2=k+(k<len(cp) and w==cp[k]);v2=1 if v==0 and k2>0 else v
                fee=n['change_fee'] if col not in(-1,cl) else 0
                for c,t,E,R,(P,vv) in q:
                    if E+en>n['energy'] or R+rk>n['risk']:continue
                    while (t-a)%p>=s:t+=1
                    t2=t+du
                    if t2>n['deadline']:continue
                    st=(cl,m|1<<cl,k2)
                    add(w,st+(v2,),(c+toll+fee,t2,E+en,R+rk,(P+(w,),vv)))
                    if v==1 and cl==n['permit_color']:
                        add(w,st+(2,),(c+max(0,toll-n['permit_discount'])+fee,t2,E+en,R+rk,(P+(w,),i)))
    F=sorted((c,t,key) for (col,m,k,v),q in B[N[-1]].items() if m==full and k==len(cp) and v==2 for c,t,E,R,key in q)
    print(F[:2]);c,t,(P,vv)=F[0];return '>'.join(P)+f'|{vv}|{c}|{t}'

# ---- polyform exact cover (19.2) ----
def cover(o):
    W,H=o['width'],o['height'];free={(x,y) for x in range(W) for y in range(H)}-{tuple(h) for h in o['holes']}
    m=cp_model.CpModel();C={c:[] for c in free};X={}
    for p,cells in o['pieces'].items():
        P=set();ax=tuple(o['anchors'][p]) if 'anchors' in o and p in o['anchors'] else None
        for f in(0,1):
            for r in range(4):
                q=[((-x if f else x),y) for x,y in cells]
                for _ in range(r):q=[(-y,x) for x,y in q]
                for dx in range(-9,W+9):
                    for dy in range(-9,H+9):
                        t=frozenset((x+dx,y+dy) for x,y in q)
                        if t<=free and(ax is None or ax in t):P.add(t)
        v=[]
        for t in P:
            b=m.NewBoolVar('');X[p,t]=b;v.append(b)
            for c in t:C[c].append(b)
        m.AddExactlyOne(v)
    for v in C.values():m.AddExactlyOne(v)
    s=cp_model.CpSolver();s.parameters.num_workers=8;sol=[]
    while len(sol)<2 and s.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE):
        z={p:t for (p,t),b in X.items() if s.Value(b)};sol.append(z);m.AddBoolOr([X[p,t].Not() for p,t in z.items()])
    print('solutions',len(sol));z=sol[0]
    return '|'.join(p+':'+','.join(f'{x}.{y}' for x,y in sorted(z[p],key=lambda c:(c[1],c[0]))) for p in sorted(z))

# ---- two-media logbook hash chain (29.2) ----
def logbook(d,A='amber',B='obsidian'):
    H=load(d+'/headers.json');print({k:(v if not isinstance(v,list) else len(v)) for k,v in H.items()})
    syn=next(v for k,v in H.items() if isinstance(v,list) and k!='headers');off={m:collections.Counter(s['raw']-s['trusted'] for s in syn if s['medium']==m).most_common(1)[0][0] for m in(A,B)}
    F={m:[(f['raw_time']-off[m],f['fragment']) for f in load(f'{d}/{m}.json')['fragments']] for m in(A,B)};V={}
    for h in H['headers']:
        a=[f for t,f in F[A] if abs(t-h['time'])<=2];b=[f for t,f in F[B] if abs(t-h['time'])<=2]
        for x in a:
            for y in b:
                if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{x+y}|{h['parent']}".encode()).hexdigest()==h['digest']:V[h['digest']]=(h,x+y)
    cur=next(v for k,v in H.items() if isinstance(v,str) and 'termin' in k);g=next((v for k,v in H.items() if 'genesis' in k),None);n=H.get('records',42);C=[]
    print(len(V),off)
    for i in range(n-1,-1,-1):
        h,p=V[cur];assert h['sequence']==i;C.append((h['id'],p));cur=h['parent']
    print('genesis',cur,g);C.reverse()
    return j(c[0] for c in C)+'|'+hashlib.sha256(''.join(c[1] for c in C).encode()).hexdigest()

# ---- unordered polynomial pairs with corrupted rows (35.1) ----
def twin(R,d,e,p):
    from sympy.ntheory import sqrt_mod
    s=solve([[pow(x,i,p) for i in range(d+e+1)]+[-(u+v)*pow(x,i,p) for i in range(e)]+[(u+v)*pow(x,e,p)] for x,u,v in R],d+2*e+1,p)
    E=s[d+e+1:]+[1];bad=sorted(x for x,u,v in R if ev(E,x,p)==0);G=[r for r in R if r[0] not in bad]
    S=solve([[pow(x,i,p) for i in range(d+1)]+[u+v] for x,u,v in G],d+1,p);P=solve([[pow(x,i,p) for i in range(2*d+1)]+[u*v] for x,u,v in G],2*d+1,p)
    mul=lambda A,B:[sum(A[i]*B[k-i] for i in range(len(A)) if 0<=k-i<len(B))%p for k in range(len(A)+len(B)-1)]
    D=[(x-4*y)%p for x,y in zip(mul(S,S),P)];q=[0]*(d+1);q[d]=sqrt_mod(D[2*d],p);iv=pow(2*q[d],-1,p)
    for i in range(d-1,-1,-1):
        k=d+i;q[i]=(D[k]-sum(q[a]*q[k-a] for a in range(i+1,d) if i<k-a<d))*iv%p
    i2=pow(2,-1,p);f=sorted([[(x+y)*i2%p for x,y in zip(S,q)],[(x-y)*i2%p for x,y in zip(S,q)]])
    print('twin',len(bad),mul(q,q)==D,all({ev(f[0],x,p),ev(f[1],x,p)}=={u,v} for x,u,v in G))
    return f,bad

# ---- reversible VM with unknown opcodes (36.1) ----
nm=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
rol=lambda x,n:((x<<(n%8))|(x>>(8-n%8)))&255
def step(r,o,a,b,mp):
    n=mp[o]
    if n==0:r[a]^=b
    elif n==1:r[a]=(r[a]+b)&255
    elif n==2:r[a]=rol(r[a],b)
    elif n==3:r[a],r[b]=r[b],r[a]
    elif n==4:r[a]=(r[a]+r[b])&255
    elif n==5:r[a]=r[a]*(b|1)&255
    else:r[a]^=r[b]
def infer(TT,ops,R):
    H=[]
    for p in itertools.permutations(range(7)):
        mp=dict(zip(ops,p));C=[set(range(R)) for _ in range(R)];ok=1
        for b,ins,e in TT:
            r=list(b)
            try:
                for i in ins:step(r,*i,mp)
            except IndexError:ok=0;break
            if sorted(r)!=sorted(e):ok=0;break
            C=[{q for q in C[i] if r[q]==e[i]} for i in range(R)]
            if not all(C):ok=0;break
        if ok:H.append((mp,C))
    print('models',len(H),[max(map(len,c)) for _,c in H]);return H[0][0],[min(c) for c in H[0][1]]
def back(P,e,perm,mp):
    r=[0]*len(e)
    for i in range(len(e)):r[perm[i]]=e[i]
    for o,a,b in reversed(P):
        n=mp[o]
        if n==1:r[a]=(r[a]-b)&255
        elif n==2:r[a]=rol(r[a],-b%8)
        elif n==4:r[a]=(r[a]-r[b])&255
        elif n==5:r[a]=r[a]*pow(b|1,-1,256)&255
        else:step(r,o,a,b,mp)
    q=r[:]
    for i in P:step(q,*i,mp)
    print('fwd ok',bytes(q[k] for k in perm)==bytes(e));return bytes(r)

# ---- nonogram with missing run lengths (44.2) ----
def nono(o):
    n=o['size'];m=cp_model.CpModel();x=[[m.NewBoolVar('') for _ in range(n)] for _ in range(n)]
    def line(v,c):
        T=[];s=0
        T.append((0,0,0));R=c['runs']
        for i,r in enumerate(R):
            T.append((s,1,s+1));s+=1
            if r is None:T.append((s,1,s))
            else:
                for _ in range(r-1):T.append((s,1,s+1));s+=1
            if i<len(R)-1:T.append((s,0,s+1));s+=1;T.append((s,0,s))
        end=[s]
        T.append((s,0,s+1));T.append((s+1,0,s+1));end.append(s+1)
        if not R:m.Add(sum(v)==0);return
        m.AddAutomaton(v,0,end,T);m.Add(sum(v)==c['total'])
    for i in range(n):line(x[i],o['rows'][i]);line([x[r][i] for r in range(n)],o['columns'][i])
    h=n//2;q=o['quadrants']
    for k,(a,b) in enumerate(((0,0),(0,h),(h,0),(h,h))):m.Add(sum(x[a+i][b+t] for i in range(h) for t in range(h))==q[k])
    m.Add(sum(x[i][i] for i in range(n))==o['diagonals'][0]);m.Add(sum(x[i][n-1-i] for i in range(n))==o['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.num_workers=8;s.parameters.max_time_in_seconds=50;r=[]
    for _ in range(2):
        st=s.Solve(m);print(s.StatusName(st),round(s.WallTime(),1))
        if st not in(cp_model.OPTIMAL,cp_model.FEASIBLE):break
        g=[s.Value(v) for row in x for v in row];r.append(''.join(map(str,g)));m.AddBoolOr([v.Not() if b else v for v,b in zip([v for row in x for v in row],g)])
    print('solutions',len(r));return r[0]

SHARED=dict(globals())

# ---- puzzle solvers ----

def stage01_1():
    """Phantom Choir: Detuned Pilot"""
    import numpy as np,wave,json,zlib
    c=json.load(open('st/1/1/receiver-card.json'));A=c['alphabet']
    w=wave.open('st/1/1/receiver.wav');a=np.frombuffer(w.readframes(9**9),'<i2').reshape(-1,2).astype(float)
    x=a[:,0]-a[:,1];t=np.arange(len(x));print(len(x))
    C=lambda f:np.concatenate([[0],np.cumsum(x*np.exp(-2j*np.pi*f*40/41/8000*t))])
    L=[C(f) for f in c['low_nominal_hz']];H=[C(f) for f in c['high_nominal_hz']]
    best=[]
    for d in((656,820),(820,656)):
      for s in range(1001):
        o=s;sc=0;r=''
        for i in range(61):
            e=o+d[i%2]
            if e>len(x):break
            l=[abs(k[e]-k[o]) for k in L];h=[abs(k[e]-k[o]) for k in H];o=e
            r+=A[8*int(np.argmax(l))+int(np.argmax(h))];sc+=max(l)+max(h)
        best.append((sc,d,s,r))
    best.sort(reverse=True)
    for b in best[:4]:
        m=b[3][6:54];v=0
        for ch in b[3][54:]:v=v*32+A.index(ch)
        print(b,v==zlib.crc32(m.encode()),m)
    if v==zlib.crc32(m.encode()): open('1.1.ans','w',newline='').write(m)

def stage01_2():
    """Archive of Echoes: Broken Directory"""
    import json,glob,struct,zlib,hashlib,collections
    c=json.load(open('st/1/2/directory-card.json'))
    def exp(p,B):
        if len(p)%2:return
        o=bytearray()
        for i in range(0,len(p),2):
            a,b=p[i],p[i+1]
            if B:a,b=b,a
            if a==0:return
            o+=bytes([b])*a
        s=0
        for i in range(len(o)):s^=o[i];o[i]=s
        return bytes(o)
    bl=set()
    for f in sorted(glob.glob('st/1/2/*.bin')):
        b=open(f,'rb').read()
        for B in(0,1):
            for off in range(1):
                if B:cr,o,t,l=struct.unpack('>IBBH',b[:8])
                else:t,o,l,cr=struct.unpack('<BBHI',b[:8])
                if l!=len(b)-8:continue
                k=(t^(o*29))&255;p=exp(bytes(x^k for x in b[8:]),B)
                if p is not None and zlib.crc32(p)==cr:bl.add((t,o,cr,p))
    print(len(bl))
    ix=collections.defaultdict(list)
    for t,o,cr,p in bl:ix[t,o].append((cr,p))
    K={k:v for k,v in c.items()};print(K.keys())
    N=next(v for k,v in c.items() if 'count' in k or 'blocks' in k);T=next(v for k,v in c.items() if 'crc' in k.lower());H=next(v for k,v in c.items() if 'sha' in k)
    T=int(T,16) if isinstance(T,str) else T
    import sys;sys.setrecursionlimit(9999);n=0
    def go(i,tag,acc,last):
        nonlocal n
        if i==N:
            n+=1
            if last==T and hashlib.sha256(b''.join(acc)).hexdigest()==H:
                open('1.2.ans','wb').write(b''.join(acc));print('OK',b''.join(acc)[:200],len(b''.join(acc)));return True
            return
        for cr,p in ix[tag,i%8]:
            if go(i+1,cr&255,acc+[p],cr):return True
    print(go(0,0,[],0),n)

def stage02():
    """Fragmented Seating / Residue Mirror"""
    import json,itertools
    from ortools.sat.python import cp_model
    c=json.load(open('st/2/1/seating.json'));N=c['names'];C=c['constraints']
    n=0
    for p in itertools.permutations(range(10)):
        P=dict(zip(N,p))
        for q in C:
            d=P[q['a']]-P[q['b']];k=q['kind'];v=q.get('value')
            if k=='distance' and abs(d)!=v or k=='before' and d>=0 or k=='parity' and abs(d)%2!=v or k=='gap' and abs(d)<v:break
        else:
            n+=1;s=','.join(sorted(N,key=P.get));print(s)
    if n==1:open('2.1.ans','w').write(s)
    R=json.load(open('st/2/2/observations.json'))['rows']
    sols=[]
    for p,s,pr,a,b,q,cu in R:
        r=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v)%p==q and (v**3+3*v+5)%p==cu]
        sols.append((p,r))
    print(sols)
    from sympy.ntheory.modular import crt
    import math
    M=math.prod(p for p,_ in sols);ok=[]
    for t in itertools.product(*[r for _,r in sols]):
        x=int(crt([p for p,_ in sols],t)[0])
        if x<2**105:ok.append(x)
    print(ok,M.bit_length())
    if len(ok)==1:open('2.2.ans','w').write(str(ok[0]))

def stage03():
    """Phase Mesh / Threefold Budget"""
    solve=SHARED['solve']
    import json,collections
    c=json.load(open('st/3/1/phase-mesh.json'));P=c['modulus'];N=c['nodes'];E=next(v for k,v in c.items() if isinstance(v,list) and v and isinstance(v[0],(dict,list)))
    print(E[0],len(E))
    def g(e):
        if isinstance(e,dict):
            v=[x for k,x in e.items() if k not in('id','a','b')][0];return e['id'],e['a'],e['b'],v
        return tuple(e)
    E=[g(e) for e in E];D={}
    for i,a,b,v in E:D[a,b]=v;D[b,a]=-v%P
    A,av=c['anchor'];best=None
    def refine(ph):
        for _ in range(30):
            new={A:av}
            for n in N:
                if n!=A:new[n]=collections.Counter((ph[m]+D[m,n])%P for m in N if m!=n and m in ph).most_common(1)[0][0]
            if new==ph:break
            ph=new
        return ph
    # two-hop voting for initial
    ph={A:av}
    for n in N:
        if n==A:continue
        k=collections.Counter((D[A,m]+D[m,n])%P for m in N if m not in(A,n));k[D[A,n]]+=1
        ph[n]=(av+k.most_common(1)[0][0])%P
    ph=refine(ph);bad=sorted(i for i,a,b,v in E if (ph[b]-ph[a]-v)%P);print(len(bad),len(E))
    open('3.1.ans','w').write(','.join(str(ph[n]) for n in N)+'|'+','.join(map(str,bad)))
    from ortools.sat.python import cp_model
    c=json.load(open('st/3/2/budgets.json'));I=sorted(c['items'],key=lambda x:x['id']);B=c.get('budgets') or c.get('budget') or c.get('limits')
    def solve(fix,tgt=None):
        m=cp_model.CpModel();x=[m.NewBoolVar('') for _ in I]
        for d in range(3):m.Add(sum(x[i]*I[i]['costs'][d] for i in range(len(I)))<=B[d])
        for i,v in fix.items():m.Add(x[i]==v)
        o=sum(x[i]*I[i]['value'] for i in range(len(I)))
        if tgt is None:m.Maximize(o)
        else:m.Add(o==tgt)
        s=cp_model.CpSolver();r=s.Solve(m)
        if r!=cp_model.OPTIMAL and r!=cp_model.FEASIBLE:return None
        return [s.Value(v) for v in x],sum(s.Value(v)*it['value'] for v,it in zip(x,I))
    s,opt=solve({});fix={}
    for i in range(len(I)):
        # lexicographically smallest list: prefer ending (if already optimal) else include smallest id
        if sum(I[j]['value'] for j in fix if fix[j])==opt:fix[i]=0;continue
        fix[i]=1
        if solve(fix,opt) is None:fix[i]=0
    r=f'{opt}|'+','.join(I[i]['id'] for i in fix if fix[i]);print(r);open('3.2.ans','w').write(r)

def stage04():
    """Meridian Ash: Broken Datum / Overlapping Export"""
    import json,itertools,collections
    c=json.load(open('st/4/1/control-points.json'));s=json.load(open('st/4/1/surveys.json'))
    fr=sorted({t['frame'] for t in c['ties']});T={}
    bad=[]
    for f in fr:
        t=[x for x in c['ties'] if x['frame']==f];r=[]
        for sc in c['scales']:
            for sw in(0,1):
                for a in(1,-1):
                    for b in(1,-1):
                        g=lambda l:((l[1] if sw else l[0])*a*sc,(l[0] if sw else l[1])*b*sc)
                        k=collections.Counter((x['global'][0]-g(x['local'])[0],x['global'][1]-g(x['local'])[1]) for x in t)
                        for o,n in k.most_common(2):r.append((n,sc,sw,a,b,o))
        r.sort(reverse=True);print(f,len(t),r[:3]);T[f]=r[0]
        n,sc,sw,a,b,o=r[0]
        for x in t:
            l=x['local'];p=((l[1] if sw else l[0])*a*sc+o[0],(l[0] if sw else l[1])*b*sc+o[1])
            if list(p)!=x['global']:bad.append(x['id'])
    S=[]
    for x in s['stations']:
        n,sc,sw,a,b,o=T[x['frame']];l=x['local'];S.append((x['id'],(l[1] if sw else l[0])*a*sc+o[0],(l[0] if sw else l[1])*b*sc+o[1],x['square_range']))
    import math
    k=collections.Counter()
    for X in range(-2048,2049):
        for i,a,b,r in S:
            q=r-(X-a)**2
            if q>=0:
                w=math.isqrt(q)
                if w*w==q:
                    for Y in {b+w,b-w}:
                        if abs(Y)<=2048:k[X,Y]+=1
    print(k.most_common(4),len(S))
    (X,Y),n=k.most_common(1)[0]
    br=[i for i,a,b,r in S if (X-a)**2+(Y-b)**2!=r]
    res=f"{X},{Y}|{','.join(sorted(bad))}|{','.join(sorted(br))}";print(res);open('4.1.ans','w').write(res)
    o=json.load(open('st/4/2/observations.json'));src={}
    q=next(v for kk,v in o.items() if kk!='records' and isinstance(v,list))
    for sg in(1,-1):
        src={};ok=1
        for st,rot,v in o['records']:
            for i in range(16):
                # v = left rotation of fragment => v[i]=frag[(i+rot)%16]
                p=(st+(i+sg*rot)%16)%101
                if src.setdefault(p,v[i])!=v[i]:ok=0
        print(sg,ok,len(src))
        if ok:r=','.join(str(src[i]) for i in q);print(r);open('4.2.ans','w').write(r)

def stage05():
    """Reversible Loom / Adjacent Powers"""
    import json
    c=json.load(open('st/5/1/loom.json'));W=c['width'];M=(1<<W)-1
    rl=lambda x,r:((x<<r)|(x>>(W-r)))&M if r else x
    def F(R,b,lr):
        l,r=rl(b,1),rl(b,W-1)   # l bit i = b[i-1]
        if lr:l,r=r,l
        o=0
        for k in range(8):
            if R>>k&1:o|=(l if k&4 else ~l)&(b if k&2 else ~b)&(r if k&1 else ~r)
        return o&M
    def run(R,a,b,n,lr):
        for _ in range(n):a,b=b,a^F(R,b,lr)
        return a,b
    for lr in(0,1):
      for R in range(256):
        cand=set(range(W))
        for e in c['calibration']:
            a,b=run(R,*e['initial'],e['steps'],lr);A,B=e['exported']
            cand={r for r in cand if rl(a,r)==A and rl(b,r)==B}
            if not cand:break
        for r in cand:
            m={'exported':c['exported_terminal'],'steps':c['main_steps']};A,B=[rl(x,(W-r)%W) for x in m['exported']]
            for _ in range(m['steps']):A,B=B^F(R,A,lr),A
            print(lr,R,r,A,B,run(R,A,B,m['steps'],lr)==tuple(rl(x,(W-r)%W) for x in m['exported']))
            if not lr:open('5.1.ans','w').write(f'{R},{r},{A},{B}')
    o=json.load(open('st/5/2/observations.json'));n=43
    K={x:(y,z) for x,y,z in o['probes']}
    P={y:z for y,z in K.values()} # p on image of p^k
    print(len(P),len(o['probes']))
    inv={v:k for k,v in P.items()};t=next(v for k,v in o.items() if k not in('probes','answer_sha256') and isinstance(v,list))
    r=','.join(str(inv[x]) for x in t);print(r);open('5.2.ans','w').write(r)
    import hashlib;print(hashlib.sha256(r.encode()).hexdigest(),o.get('answer_sha256'))

def stage06():
    """Feedback Alphabet / Frozen Recurrence"""
    solve=SHARED['solve']
    import json,collections,random,hashlib
    o=json.load(open('st/6/1/observations.json'));q=251;best=[]
    for per in range(5,11):
        for a in range(q):
            K=[collections.Counter() for _ in range(per)]
            for m,c in o['probes']:
                for i in range(1,64):K[i%per][(c[i]-m[i]-a*c[i-1])%q]+=1
            best.append((sum(k.most_common(1)[0][1] for k in K),a,per,[k.most_common(1)[0][0] for k in K]))
    best.sort(reverse=True);print(best[:2],9*63)
    _,a,per,k=best[0]
    iv=collections.Counter((c[0]-m[0]-k[0])*pow(a,-1,q)%q for m,c in o['probes']).most_common(1)[0][0]
    r=[];p=iv
    for i,c in enumerate(o['target']):r.append((c-k[i%per]-a*p)%q);p=c
    r=bytes(r);print(r,hashlib.sha256(r).hexdigest()==o['answer_sha256']);open('6.1.ans','wb').write(r)
    o=json.load(open('st/6/2/recurrence.json'));p=o['modulus'];n=11
    def solve(M):
        M=[r[:] for r in M]
        for c in range(n):
            j=next((j for j in range(c,len(M)) if M[j][c]),None)
            if j is None:return
            M[c],M[j]=M[j],M[c];iv=pow(M[c][c],-1,p);M[c]=[x*iv%p for x in M[c]]
            for j in range(len(M)):
                if j!=c and M[j][c]:
                    f=M[j][c];M[j]=[(x-f*y)%p for x,y in zip(M[j],M[c])]
        return [M[i][n] for i in range(n)]
    E=[t[:11][::-1]+[t[11]] for t in o['traces']]
    def err(k):
        z=[]
        for t in o['traces']:
            h=t[:11]
            for _ in range(7):h.append(sum(x*y for x,y in zip(k,h[::-1][:11]))%p)
            z.append(sum(x!=y for x,y in zip(h,t)))
        return z
    while 1:
        k=solve(random.sample(E,11))
        if k and err(k).count(1)>60:break
    print(k,collections.Counter(err(k)))
    h=o['terminal_seed'][:]
    for _ in range(32):h.append(sum(x*y for x,y in zip(k,h[::-1][:11]))%p)
    open('6.2.ans','w').write(','.join(map(str,k))+'|'+','.join(map(str,h[11:])))

def stage07():
    """Mutual Preference / Spectrum Card"""
    j=SHARED['j']
    import json,itertools,wave,numpy as np,zlib
    o=json.load(open('st/7/1/preferences.json'));L,R,C=o['left_preferences'],o['right_preferences'],o['costs']
    rl=[{x:i for i,x in enumerate(r)} for r in L];rr=[{x:i for i,x in enumerate(r)} for r in R];b=[]
    for p in itertools.permutations(range(9)):
        inv=[0]*9
        for i,x in enumerate(p):inv[x]=i
        if any(rl[i][j]<rl[i][p[i]] and rr[j][i]<rr[j][inv[j]] for i in range(9) for j in range(9)):continue
        b.append((sum(C[i][p[i]] for i in range(9)),p))
    b.sort();print(b[:3],len(b));open('7.1.ans','w').write(f"{b[0][0]}|"+','.join(map(str,b[0][1])))
    c=json.load(open('st/7/2/terminal-card.json'))
    rd=lambda f:np.frombuffer((w:=wave.open(f)).readframes(9**9),'<i2').astype(float)
    t=rd('st/7/2/training.wav');m=rd('st/7/2/recording.wav');F=c['nominal_frequency_candidates'];n=len(t)//32;fac=n/640;print(n,fac,len(m))
    f=np.array(F)/fac;pr={}
    for i,s in enumerate(c['training_symbols']):
        x=t[i*n:i*n+n];e=np.abs(np.exp(-2j*np.pi*np.outer(f,np.arange(n))/8000)@x);j=np.argsort(-e)
        pr[s]=tuple(sorted((F[j[0]],F[j[1]])));
        if e[j[1]]<1.5*e[j[2]]:print('weak',s,e[j[:4]])
    print(len(set(pr.values())))
    CU=np.concatenate([np.zeros((len(F),1)),np.cumsum(m*np.exp(-2j*np.pi*np.outer(f,np.arange(len(m)))/8000),axis=1)],axis=1)
    A=c['alphabet'];S=c['sync']
    P=np.array([[F.index(x) for x in pr[a]] for a in A]);best=[]
    for dl in c['actual_duration_delta_candidates']:
      for sh in {n,n-dl,n-dl//2}:
        for d in((sh,sh+dl),(sh+dl,sh)):
            ds=np.cumsum([0]+[d[i%2] for i in range(77)])
            for s in range(601):
                q=s+ds
                if q[-1]>len(m):break
                e=np.abs(CU[:,q[1:]]-CU[:,q[:-1]]);sc=e[P[:,0]]+e[P[:,1]]
                best.append((sc.max(0).sum(),d,s,''.join(A[k] for k in sc.argmax(0))))
    best.sort(reverse=True)
    for x in best[:40]:
        v=0
        for ch in x[3][70:]:v=v*32+A.index(ch)
        if x[3][:6]==S and zlib.crc32(x[3][6:70].encode())==v:
            print(x);r=x[3][6:70]+'|'+','.join('%d/%d'%pr[a] for a in A);print(r);open('7.2.ans','w').write(r);break
    else:print(best[:3])

def stage08():
    """Scarred Inscription / Sequence Alignment"""
    j=SHARED['j']
    import json,zlib
    o=json.load(open('st/8/1/inscriptions.json'));A=o['alphabet'];N=o['original_length']
    def ed(a,b):
        p=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            q=[i]
            for j,y in enumerate(b,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
            p=q
        return p[-1]
    out={}
    for r in o['records']:
        cp=r['copies'];sc={}
        def S(x):
            if x not in sc:sc[x]=sum(ed(x,c) for c in cp)
            return sc[x]
        seen=set();beam=sorted(set(cp),key=S);found=None
        for it in range(8):
            nx=set()
            for x in beam:
                if x in seen:continue
                seen.add(x)
                for i in range(len(x)+1):
                    nx.add(x[:i]+x[i+1:])
                    for a in A:nx.add(x[:i]+a+x[i:]);nx.add(x[:i]+a+x[i+1:])
            for x in nx:
                if len(x)==N and zlib.crc32(x.encode())==r['crc32'] and all(ed(x,c)<=2 for c in cp):found=x;break
            if found:break
            beam=sorted((x for x in nx if x not in seen and abs(len(x)-N)<=1),key=S)[:12]
        print(r['index'],found);out[r['index']]=found
    open('8.1.ans','w').write(''.join(out[i] for i in sorted(out)))
    o=json.load(open('st/8/2/alignment.json'));a,b=o['first'],o['second'];s,d,n=o['substitution'],o['deletion'],o['insertion']
    X,Y=len(a),len(b);INF=10**12;T=[[INF]*(Y+2) for _ in range(X+2)];T[X][Y]=0
    for i in range(X,-1,-1):
        for j in range(Y,-1,-1):
            if i<X:T[i][j]=min(T[i][j],T[i+1][j]+d[a[i]])
            if j<Y:T[i][j]=min(T[i][j],T[i][j+1]+n[b[j]])
            if i<X and j<Y:T[i][j]=min(T[i][j],T[i+1][j+1]+s[a[i]][b[j]])
    i=j=0;r=''
    while i<X or j<Y:
        if i<X and T[i][j]==T[i+1][j]+d[a[i]]:r+='D';i+=1
        elif j<Y and T[i][j]==T[i][j+1]+n[b[j]]:r+='I';j+=1
        else:r+='M';i+=1;j+=1
    r=f'{T[0][0]}|{r}';print(r);open('8.2.ans','w').write(r)

def stage09_1():
    """Fractional Press"""
    import json,zlib
    from fractions import Fraction as Q
    o=json.load(open('st/9/1/press.json'));A=o['alphabet'];w=o['weights'];t=Q(int(o['tag_hex'],16),2**o['denominator_power']);S=sum(w);r=''
    for _ in range(o['length']):
        t*=S;c=0
        for a,x in zip(A,w):
            if t<c+x:break
            c+=x
        r+=a;t=(t-c)/x
    print(r,zlib.crc32(r.encode())==o['crc32']);open('9.1.ans','w').write(r)

def stage09_2():
    """Resonance Kernel"""
    import json,zlib,random,numpy as np
    o=json.load(open('st/9/2/impulse-calibration.json'));T=o['trials']
    X=np.array([t[0]+[1] for t in T],float);y=np.array([t[1] for t in T],float)-X[:,0];X=X[:,1:]
    random.seed(1);k=None
    for _ in range(200000):
        s=random.sample(range(len(T)),9)
        try:k=np.linalg.solve(X[s],y[s])
        except Exception:continue
        k=np.rint(k)
        if (X@k==y).sum()>=len(T)-9:break
    print(k,(X@k==y).sum());k=[1]+[int(v) for v in k]
    o=json.load(open('st/9/2/shuffled-ring.json'));s=o['samples'];n=len(s)
    for r in range(n):
        h=o['history_oldest_first'][:]
        for i in range(n):
            v=s[(i+r)%n]-k[9]-sum(k[j]*h[-j] for j in range(1,9))
            if not 32<=v<127:break
            h.append(v)
        else:
            m=bytes(h[8:])
            if zlib.crc32(m)==o['message_crc32']:
                print(r,m);open('9.2.ans','wb').write(m+b'|'+','.join(map(str,k)).encode())

def stage10_1():
    """Packed Oracle"""
    nm,rol,step=SHARED['nm'],SHARED['rol'],SHARED['step']
    import json,itertools
    T=json.load(open('st/10/1/compound-traces.json'))['traces'];M=(213,16,128)
    ops=[217,126,159,75,128,87,15];nm=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def un(b):return [(b[i]^M[0],b[i+2]^M[2],b[i+1]^M[1]) for i in range(0,len(b),3)]
    TT=[(bytes.fromhex(t['before']),un(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in T]
    rol=lambda x,n:((x<<(n%8))|(x>>(8-n%8)))&255
    def step(r,o,a,b,mp):
        n=mp[o]
        if n==0:r[a]^=b
        elif n==1:r[a]=(r[a]+b)&255
        elif n==2:r[a]=rol(r[a],b)
        elif n==3:r[a],r[b]=r[b],r[a]
        elif n==4:r[a]=(r[a]+r[b])&255
        elif n==5:r[a]=r[a]*(b|1)&255
        else:r[a]^=r[b]
    print(len(TT))
    for p in itertools.permutations(range(7)):
        mp=dict(zip(ops,p));C=[set(range(16)) for _ in range(16)];ok=1
        for b,ins,e in TT:
            r=list(b)
            try:
                for i in ins:step(r,*i,mp)
            except IndexError:ok=0;break
            if sorted(r)!=sorted(e):ok=0;break
            for i in range(16):C[i]={j for j in C[i] if r[j]==e[i]}
            if not all(C):ok=0;break
        if not ok:continue
        print(mp,C);perm=[min(c) for c in C]
        e=bytes.fromhex(json.load(open('st/10/1/terminal.json'))['exported']);r=[0]*16
        for i in range(16):r[perm[i]]=e[i]
        P=un(open('st/10/1/program.bin','rb').read())
        for o,a,b in reversed(P):
            n=mp[o]
            if n==0:r[a]^=b
            elif n==1:r[a]=(r[a]-b)&255
            elif n==2:r[a]=rol(r[a],-b%8)
            elif n==3:r[a],r[b]=r[b],r[a]
            elif n==4:r[a]=(r[a]-r[b])&255
            elif n==5:r[a]=r[a]*pow(b|1,-1,256)&255
            else:r[a]^=r[b]
        q=r[:]
        for i in P:step(q,*i,mp)
        print(bytes(q[j] for j in perm)==e)
        s=f"{bytes(r).hex()}|0,2,1|213,16,128|{','.join(map(str,perm))}|{','.join(f'{o}:{nm[mp[o]]}' for o in sorted(mp))}"
        print(s);open('10.1.ans','w').write(s)

def stage10_2():
    """Field of Mirrors"""
    ev,j,solve=SHARED['ev'],SHARED['j'],SHARED['solve']
    import json,itertools,collections
    from sympy import primerange
    b=json.load(open('st/10/2/bench.json'));m=json.load(open('st/10/2/mirrors.json'))
    p=max(primerange(*b['prime_interval']),key=lambda p:sum((x*y+z-r)%p==0 for x,y,z,r in b['register_tests']))
    print(p,sum((x*y+z-r)%p==0 for x,y,z,r in b['register_tests']))
    T=b['tag_calibration'];c=collections.Counter()
    for (x,t),(y,u) in itertools.combinations(T,2):
        g=(t-u)*pow(x-y,-1,p)%p;c[g,(t-g*x)%p]+=1
    (g,h),n=c.most_common(1)[0];print(g,h,n)
    R=[((r['tag']-h)*pow(g,-1,p)%p,*r['pair']) for r in m['rows']];d=m['degree']
    def solve(M,n):
        M=[r[:] for r in M];pv=[];k=0
        for c in range(n):
            j=next((j for j in range(k,len(M)) if M[j][c]%p),None)
            if j is None:continue
            M[k],M[j]=M[j],M[k];iv=pow(M[k][c],-1,p);M[k]=[x*iv%p for x in M[k]]
            for j in range(len(M)):
                if j!=k and M[j][c]:
                    f=M[j][c];M[j]=[(x-f*y)%p for x,y in zip(M[j],M[k])]
            pv.append(c);k+=1
        s=[0]*n
        for i,c in enumerate(pv):s[c]=M[i][n]
        return s
    e=m['corrupted_pairs']
    # N(x)=y E(x), E monic degree e
    s=solve([[pow(x,i,p) for i in range(d+e+1)]+[-(u+v)*pow(x,i,p)%p for i in range(e)]+[(u+v)*pow(x,e,p)%p] for x,u,v in R],d+2*e+1)
    E=s[d+e+1:]+[1];ev=lambda P,x:sum(c*pow(x,i,p) for i,c in enumerate(P))%p
    bad=sorted(x for x,u,v in R if ev(E,x)==0);print(bad)
    G=[r for r in R if r[0] not in bad]
    S=solve([[pow(x,i,p) for i in range(d+1)]+[(u+v)%p] for x,u,v in G],d+1)
    P=solve([[pow(x,i,p) for i in range(2*d+1)]+[u*v%p] for x,u,v in G],2*d+1)
    print(all(ev(S,x)==(u+v)%p and ev(P,x)==u*v%p for x,u,v in G))
    mul=lambda A,B:[sum(A[i]*B[k-i] for i in range(len(A)) if 0<=k-i<len(B))%p for k in range(len(A)+len(B)-1)]
    D=[(x-4*y)%p for x,y in zip(mul(S,S),P)]
    from sympy.ntheory import sqrt_mod
    q=[0]*(d+1);q[d]=sqrt_mod(D[2*d],p);iv=pow(2*q[d],-1,p)
    for i in range(d-1,-1,-1):
        k=d+i;q[i]=(D[k]-sum(q[a]*q[k-a] for a in range(i+1,d) if i<k-a<d))*iv%p
    print(mul(q,q)==D);i2=pow(2,-1,p)
    f=sorted([[(x+y)*i2%p for x,y in zip(S,q)],[(x-y)*i2%p for x,y in zip(S,q)]])
    print(all({ev(f[0],x),ev(f[1],x)}=={u,v} for x,u,v in G))
    j=lambda v:','.join(map(str,v));r=f'{p},{g},{h}|{j(f[0])}|{j(f[1])}|{j(bad)}';print(r);open('10.2.ans','w').write(r)

def stage11():
    """State Bus / Rational Refraction"""
    o=load('11/1/observations.json');K={(s,y):(x,n) for s,x,y,n in o['probes']};s=0;r=''
    for y in o['target']:x,s=K[s,y];r+=str(x)
    save('11.1',r,o)
    o=load('11/2/fractional.json');p=o['prime'];a,b,e=o['numerator_degree'],o['denominator_degree'],o['faults'];R=o['rows']
    s=solve([[pow(x,i,p) for i in range(a+e+1)]+[-y*pow(x,i,p) for i in range(b+e)]+[y*pow(x,b+e,p)] for x,y in R],a+2*e+b+1,p)
    DE=s[a+e+1:]+[1];bad=sorted(x for x,y in R if ev(DE,x,p)==0);G=[r for r in R if r[0] not in bad];print(len(bad))
    s=solve([[pow(x,i,p) for i in range(a+1)]+[-y*pow(x,i,p) for i in range(b)]+[y*pow(x,b,p)] for x,y in G],a+1+b,p)
    save('11.2',j(s[:a+1])+'|'+j(s[a+1:]+[1])+'|'+j(bad))

def stage12_1():
    """Postfix Scriptorium"""
    import zlib
    o=load('12/1/experiments.json');N=['ADD','SUB','MUL','XOR','ROL','MIX']
    f=[lambda a,b:a+b,lambda a,b:a-b,lambda a,b:a*b,lambda a,b:a^b,lambda a,b:(a<<b%8)|(a>>(8-b%8)),lambda a,b:3*a+5*b]
    def run(e,m):
        s=[]
        for t in e:
            if isinstance(t,str):b=s.pop();a=s.pop();s.append(f[m[t]](a,b)&255)
            else:s.append(t)
        return s[0]
    b=max((sum(run(c['expression'],m)==c['result'] for c in o['calibration']),p) for p in itertools.permutations(range(6)) for m in [dict(zip(o['operators'],p))]);print(b,len(o['calibration']))
    m=dict(zip(o['operators'],b[1]));k=[x for x in o if x not in('operators','faults','calibration','crc32')];print(k)
    r=bytes(run(e['expression'] if isinstance(e,dict) else e,m) for e in o[k[0]]);print(zlib.crc32(r)==o['crc32'])
    save('12.1',r+b'|'+','.join(f'{t}:{N[m[t]]}' for t in sorted(m)).encode())

def stage12_2():
    """Coupled Placement"""
    o=load('12/2/placement.json');D,P,W=o['distance'],o['placement'],o['interaction'];n=11
    order=sorted(range(n),key=lambda i:sum(x is not None for x in P[i]))
    best=[10**9,[]];INF=10**9
    def go(k,used,asg,c):
        if k==n:
            if c<best[0]:best[0]=c;best[1]=[dict(asg)]
            elif c==best[0]:best[1].append(dict(asg))
            return
        # bound: every remaining item cheapest incremental cost to assigned items
        lb=c;opt=None
        for i in order[k:]:
            v=[(P[i][s]+sum(W[i][q]*D[s][t] for q,t in asg.items()),s) for s in range(n) if not used>>s&1 and P[i][s] is not None]
            if not v:return
            lb+=min(v)[0]
            if opt is None:opt=v
        if lb>best[0]:return
        i=order[k]
        for x,s in sorted(opt):
            asg[i]=s;go(k+1,used|1<<s,asg,c+x);del asg[i]
    go(0,0,{},0);print(best)
    save('12.2',j(best[1][0][i] for i in range(n))+f'|{best[0]}')

def stage13_1():
    """Stripe Morgue"""
    import glob,os,struct,zlib
    p=257;G=collections.defaultdict(list)
    for f in glob.glob('st/13/1/*.bin'):
        b=open(f,'rb').read();G[b[:10]].append((os.path.basename(f)[:-4],b[10],struct.unpack('>20H',b[11:51])))
    bad=[];ch={}
    def lag(P,x):  # weights
        r=[]
        for i in P:
            n=d=1
            for k in P:
                if k!=i:n=n*(x-k)%p;d=d*(i-k)%p
            r.append(n*pow(d,-1,p)%p)
        return r
    for g,R in G.items():
        n=len(R);xs=[r[1] for r in R];ok=None
        for drop in itertools.combinations(range(n),2):
            K=[i for i in range(n) if i not in drop];B,C=K[:8],K[8:]
            if all(sum(w*R[i][2][c] for w,i in zip(lag([xs[i] for i in B],xs[q]),B))%p==R[q][2][c] for q in C for c in (0,1,2)):ok=(drop,K);break
        drop,K=ok;bad+=[R[i][0] for i in drop]
        co=[solve([[pow(R[i][1],e,p) for e in range(8)]+[R[i][2][c]] for i in K],8,p) for c in range(20)]
        d=bytes(co[c][r] for r in range(8) for c in range(20))
        for il in(1,2,4):
            L=d[il];t=d[:il+1+L]
            if zlib.crc32(t)==struct.unpack('>I',d[il+1+L:il+5+L])[0]:ch[int.from_bytes(d[:il],'big')]=d[il+1:il+1+L].decode();print(n,il,int.from_bytes(d[:il],'big'),L)
    save('13.1',''.join(ch[i] for i in sorted(ch))+'|'+j(sorted(bad)))

def stage13_2():
    """Blackout Timetable"""
    o=load('13/2/gate-experiments.json');lo,hi=o['period_range'];S={}
    for g in o['gates']:
        c=sorted((sum(((t-a)%p<s)!=bool(v) for t,v in g['observations']),p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p))
        print(g['gate'],g['faults'],c[:2]);S[g['gate']]=c[0][1:]
    n=load('13/2/network.json');N=n['nodes'];A=collections.defaultdict(list)
    for e in n['edges']:A[e[1]].append(e);assert e[1]<e[2]
    cp=n['checkpoints'];L=collections.defaultdict(list)  # node->labels
    def add(v,st,lab):
        c,t,en,rk,key=lab;q=B[v][st]
        for d in q:
            if d[0]<=c and d[1]<=t and d[2]<=en and d[3]<=rk and (d[0]<c or d[4]<=key):return
        q[:]=[d for d in q if not(c<=d[0] and t<=d[1] and en<=d[2] and rk<=d[3] and (c<d[0] or key<=d[4]))];q.append(lab)
    B={v:collections.defaultdict(list) for v in N};B[N[0]][(-1,0,0,0)]=[(0,0,0,0,((N[0],),''))]
    for u in N[:-1]:
        for (col,m,k,v),q in B[u].items():
            for e in A[u]:
                i,_,w,toll,du,en,rk,cl,g=e;p,a,s=S[g]
                k2=k+(k<2 and w==cp[k]) if True else 0
                if k<2 and w in cp and w!=cp[k]:continue
                if k<2 and w>cp[k]:continue
                v2=1 if (v==0 and w in cp) else v
                fee=n['change_fee'] if col not in(-1,cl) else 0
                for c,t,E,R,(P,vv) in q:
                    E2,R2=E+en,R+rk
                    if E2>n['energy'] or R2>n['risk']:continue
                    while (t-a)%p>=s:t+=1
                    t2=t+du
                    if t2>n['deadline']:continue
                    add(w,(cl,m|1<<cl,k2,v2),(c+toll+fee,t2,E2,R2,(P+(w,),vv)))
                    if v==1 and cl==n['permit_color']:
                        add(w,(cl,m|1<<cl,k2,2),(c+max(0,toll-n['permit_discount'])+fee,t2,E2,R2,(P+(w,),i)))
    F=sorted((c,t,key) for (col,m,k,v),q in B[N[-1]].items() if m==15 and k==2 and v==2 for c,t,E,R,key in q);print(F[:3])
    c,t,(P,vv)=F[0]
    save('13.2',';'.join(f'{g}:{j(S[g])}' for g in sorted(S))+'|'+'>'.join(P)+f'|{vv}|{c}|{t}')

def stage14_1():
    """State Echo"""
    import zlib
    o=load('14/1/compound-traces.json');r=load('14/1/recording.json');Q=o['states'];I=o['input_symbols'];T=o['traces']
    O={}
    for t in T:assert O.setdefault((t['start'],t['inputs'][0]),t['outputs'][0])==t['outputs'][0]
    print(len(O),len(Q)*len(I),len(T))
    C=collections.Counter
    V={(s,a):C() for s in Q for a in I}
    for t in T:
        x=t['inputs'];s=t['start'];
        for n in Q:
            if O[n,x[1]]==t['outputs'][1]:V[s,x[0]][n]+=1
    D={k:v.most_common(1)[0][0] for k,v in V.items()}
    def score(D,rep=0):
        b=0;W={k:C() for k in D}
        for t in T:
            s=t['start'];tr=[]
            for a in t['inputs']:tr.append((s,a));s=D[s,a]
            if s!=t['end']:b+=1
            # suffix consistency: vote for transition i given correct prefix
            for i,k in enumerate(tr):
                for n in Q:
                    q=n;z=0
                    for a,y in list(zip(t['inputs'],t['outputs']))[i+1:]:z+=O[q,a]==y;q=D[q,a]
                    W[k][n]+=z+(q==t['end'])
        return b,W
    for _ in range(8):
        b,W=score(D);D2={k:v.most_common(1)[0][0] for k,v in W.items()};print(b,sum(D[k]!=D2[k] for k in D))
        if D2==D:break
        D=D2
    Y=0
    for t in T:
        s=t['start'];
        for i,(a,y) in enumerate(zip(t['inputs'],t['outputs'])):Y+=(O[s,a]!=y and i!=1);s=D[s,a]
    print('non-second mismatches',Y)
    s=r['initial'];m=''
    for y in r['encoded']:
        a=[a for a in I if O[s,a]==y];m+=a[0];s=D[s,a[0]]
    print(s==r['terminal'],zlib.crc32(m.encode())==r['crc32'])
    tb='\n'.join(f'{s},{a},{O[s,a]},{D[s,a]}' for s in Q for a in I)
    save('14.1',m+'|'+hashlib.sha256(tb.encode()).hexdigest())

def stage14_2():
    """Violet Transit: Curfew Network"""
    save('14.2',route(load('14/2/network.json')))

def stage15_1():
    """Interaction Ghost"""
    import numpy as np
    o=load('15/1/samples.json');R=o['rows'];n=len(R);F=np.array([r['features'] for r in R],float);y=np.array([r['output'] for r in R],float);rng=np.random.default_rng(1);best=(0,)
    for a,b in itertools.combinations(range(6),2):
        X=np.c_[np.ones(n),F,F[:,a]*F[:,b]]
        for _ in range(4):
            S=np.argsort(rng.random((2000,n)),axis=1)[:,:8];M=X[S];ok=abs(np.linalg.det(M))>1e-3
            k=np.rint(np.linalg.solve(M[ok],y[S[ok]][...,None])[...,0]);c=(abs(k@X.T-y)<.5).sum(1)
            i=c.argmax()
            if c[i]>best[0]:best=(c[i],a,b,k[i].astype(int).tolist(),[r['id'] for r,z in zip(R,abs(X@k[i]-y)>.5) if z])
    print(best[0],n);_,a,b,k,bad=best
    save('15.1',f'{a},{b}|{j(k)}|{j(sorted(bad))}')

def stage15_2():
    """Copper Ledger: Split Settlement"""
    C=collections.Counter
    b=load('15/2/balances.json');c=load('15/2/clearing.json');m=load('15/2/merchant.json')
    def dd(L):
        d={}
        for x in L:assert d.setdefault(x['id'],x)==x
        return list(d.values())
    cr=dd(c['credits']);pay=dd(m['events']);ref=dd(m['refunds'])
    syn=next(v for k,v in c.items() if isinstance(v,list) and k!='credits');W=c['rates'];off={}
    for t in {s['terminal'] for s in syn}:off[t]=C(s['raw']-s['trusted'] for s in syn if s['terminal']==t).most_common(1)[0][0]
    conv=lambda r,a:(2*W[r][0]*a+W[r][1])//(2*W[r][1])
    G=collections.defaultdict(lambda:([],[]))
    for p in pay:G[p['terminal'],p['auth'],p['rate'],conv(p['rate'],p['minor'])][0].append((p['time'],p['id'],p))
    for x in cr:G[x['terminal'],x['auth'],x['rate'],x['settled_minor']][1].append((x['raw_time']-off[x['terminal']],x['id'],x))
    bal=C(b['opening']);D={};bad=0;multi=0
    for k,(P,Q) in G.items():
        P.sort(key=lambda x:x[:2]);Q.sort(key=lambda x:x[:2]);multi+=len(P)>1
        if len(P)!=len(Q):bad+=1;continue
        for p,q in zip(P,Q):
            if q[0]-p[0] not in(0,1):bad+=1
            D[p[1]]=(p[2],q[2]['destination']);bal[p[2]['source']]-=p[2]['minor'];bal[q[2]['destination']]+=q[2]['settled_minor']
    for r in ref:
        p,d=D[r['payment']];bal[p['source']]+=r['minor'];bal[d]-=conv(p['rate'],r['minor'])
    rep=next(v for k,v in b.items() if k!='opening');X=[(a,rep[a]-bal[a]) for a in sorted(rep) if rep[a]!=bal[a]];print(len(pay),len(cr),len(ref),'bad',bad,'multi',multi,len(X))
    save('15.2',','.join(f'{a}:{v}' for a,v in X))

def stage16_1():
    """Masked Parity Volume"""
    o=load('16/1/observations.json');C=collections.Counter;pm=[]
    for i in range(7):
        pm.append(max((C(e[i]^r[q] for r,e in o['probes']).most_common(1)[0][::-1]+(q,) for q in range(7))))
    print(pm);r=b''
    for t in o['target']:
        R=[None]*7
        for i,(n,m,q) in enumerate(pm):
            if t[i] is not None:R[q]=t[i]^m
        x=0
        for v in R:x^=v or 0
        r+=bytes(x if v is None else v for v in R)[:6]
    save('16.1',r,o)

def stage16_2():
    """Black Pendulum: Phantom Clock"""
    import numpy as np
    o=load('16/2/sensor.json');I=o['impulses'];n=len(I);print(n)
    lo,hi=o['final_velocity_bounds'];d0,d1=o['divisors']
    V,D=[z.ravel() for z in np.meshgrid(np.arange(lo,hi+1),np.arange(d0,d1+1))];x=np.full(V.shape,o['final_position']);v=V.copy();P=[None]*n
    for t in range(n-1,-1,-1):
        P[t]=x;x=x-v;v=v-I[t]+x//D
        x=np.clip(x,-10**9,10**9);v=np.clip(v,-10**9,10**9)
    P=np.array(P);a,b=o['initial_x_bounds'];c,d=o['initial_v_bounds']
    ok=np.flatnonzero((x>=a)&(x<=b)&(v>=c)&(v<=d));print(len(ok));res=[]
    R=sorted((r['tick'],r['sensor']) for r in o['readings'])
    for i in ok:
        for k in range(o['clock_shifts'][0],o['clock_shifts'][1]+1):
            for g in o['gain_options']:
                e=[(t,s-g*int(P[t+k,i])) for t,s in R if 0<=t+k<n];(m,c)=collections.Counter(z for _,z in e).most_common(1)[0]
                res.append((c,int(x[i]),int(v[i]),int(D[i]),int(V[i]),k,g,m,[t for t,z in e if z!=m]))
    res.sort(reverse=True);print(res[:3],len(R))
    save('16.2',j(res[0][1:8])+'|'+j(res[0][8]))

def stage17_1():
    """Balanced Severance"""
    o=load('17/1/partition.json');n=22;E=o['edges'];W=[[0]*n for _ in range(n)]
    for a,b,w in E:W[a][b]+=w;W[b][a]+=w
    Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in o['quotas']];best=None
    for c in itertools.combinations(range(1,n),10):
        m=1
        for v in c:m|=1<<v
        if any((m&a).bit_count()!=k for a,k in Q):continue
        w=sum(z for a,b,z in E if (m>>a^m>>b)&1);k=(w,(0,)+c)
        if best is None or k<best:best=k
    save('17.1',f'{best[0]}|{j(best[1])}')

def stage17_2():
    """Redundant Delta Log"""
    import zlib
    o=load('17/2/observations.json');G=collections.defaultdict(list)
    for r in o['rows']:G[r[0]].append(r)
    out=b''
    for s in sorted(G):
        R=G[s];K,p,crc=R[0][1],R[0][2],R[0][4]
        c=[[v for v,_ in collections.Counter(r[3][i] for r in R).most_common()] for i in range(8)]
        for t in sorted(itertools.product(*c),key=lambda t:sum(c[i].index(v) for i,v in enumerate(t))):
            q=p;m=[]
            for v in t:q^=v^K;m.append(q)
            if zlib.crc32(bytes(m))==crc:out+=bytes(m);break
        else:print('fail',s)
    save('17.2',out,o)

def stage18_1():
    """Ghost Instrument: Coupled Sensors"""
    import numpy as np
    c=load('18/1/calibration.json');A=load('18/1/instrument-a.json');B=load('18/1/instrument-b.json');q=c['quantum'];C=collections.Counter
    f=c['feature_pairs'];perm=[max(range(8),key=lambda i:sum(p['canonical'][i]==p['sensor_b'][k] for p in f)) for k in range(8)]
    print(perm,sum(all(p['sensor_b'][k]==p['canonical'][perm[k]] for k in range(8)) for p in f))
    gb=[(sum((g*r['level']+b)//q*q==r['reading'] for r in c['gain_calibration']),g,b) for g in c['gain_options'] for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1)];m=max(gb)[0];gb=[x for x in gb if x[0]==m];print(gb,len(c['gain_calibration']))
    X=np.array([[1]+r['features'] for r in A['rows']],float);y=np.array([r['reading'] for r in A['rows']],float);n=len(y)
    XB=np.ones((len(B['rows']),9),int)
    for i,r in enumerate(B['rows']):
        for k in range(8):XB[i,1+perm[k]]=r['features'][k]
    yb=np.array([r['reading'] for r in B['rows']]);rng=np.random.default_rng(0);M={}
    for _ in range(40):
        S=np.argsort(rng.random((2000,n)),axis=1)[:,:9]
        try:k=np.rint(np.linalg.solve(X[S],y[S][...,None])[...,0])
        except np.linalg.LinAlgError:continue
        k=k[(abs(k)<=27).all(1)];s=(abs(k@X.T-y)<.5).sum(1)
        for a,z in zip(k[s>=14],s[s>=14]):M[tuple(int(v) for v in a)]=int(z)
    print(M);res=[]
    for k,z in M.items():
        lv=XB@np.array(k)
        for _,g,b in gb:res.append((int(((g*lv+b)//q*q==yb).sum()),z,g,b,k))
    res.sort(reverse=True);print(res[:5],n-A['bad_count'],len(yb)-B['bad_count'])
    res=[r for r in res if r[0]==len(yb)-B['bad_count'] and r[1]==n-A['bad_count']];print(len(res))
    _,_,g,b,k=res[0]
    bad=[r['id'] for r,v,w in zip(A['rows'],X@np.array(k),y) if v!=w]+[r['id'] for r,v,w in zip(B['rows'],(g*(XB@np.array(k))+b)//q*q,yb) if v!=w]
    save('18.1',f"{j(k)}|{j(perm)}|{g},{b}|{j(sorted(bad))}")

def stage18_2():
    """Drifted Public Clocks"""
    from fractions import Fraction as Fr
    import random
    o=load('18/2/observations.json');G=collections.defaultdict(list)
    for c,t,l in o['tie_points']:G[c].append((t,l))
    K={}
    for c,P in G.items():
        best=(0,)
        for (a,x),(b,y),(d,z) in itertools.combinations(P,3):
            if len({a,b,d})<3:continue
            u=Fr(y-x,b-a);A=(Fr(z-x,d-a)-u)/(d-b)
            if A.denominator!=1 or A<=0:continue
            B=u-A*(a+b);C=x-A*a*a-B*a
            if B.denominator!=1:continue
            s=sum(A*t*t+B*t+C==l for t,l in P)
            if s>best[0]:best=(s,int(A),int(B),int(C))
        print(c,len(P),best);K[c]=best[1:]
    r=[]
    for c,l in o['targets']:
        A,B,C=K[c];z=[t for t in range(100000) if A*t*t+B*t+C==l];assert len(z)==1,z;r+=z
    save('18.2',j(r),o)

def stage19_1():
    """Directory Rollback"""
    o=load('19/1/observations.json');F={k:bytearray.fromhex(v) for k,v in o['initial'].items()};S={};miss=0
    J=sorted(o['journal'],key=lambda x:x[0]);print(len(J),len({x[0] for x in J}))
    for q,op,*a in J:
        if op=='checkpoint':S[a[0]]={k:bytearray(v) for k,v in F.items()}
        elif op=='rollback':F={k:bytearray(v) for k,v in S[a[0]].items()}
        elif op=='rename':
            if a[0] in F:F[a[1]]=F.pop(a[0])
            else:miss+=1
        else:
            if a[0] not in F:miss+=1;continue
            for i,b in enumerate(bytes.fromhex(a[2])):F[a[0]][a[1]+i]^=b
    print('missing',miss);save('19.1',F[o['target']].hex(),o)

def stage19_2():
    """Polyform Foundry"""
    save('19.2',cover(load('19/2/foundry.json')))

def stage20_1():
    """Residue Chronicle"""
    from math import prod
    from sympy.ntheory.modular import crt
    c={x['channel']:x for x in load('20/1/channel-calibration.json')['channels']};o=load('20/1/captures.json');R=[]
    for r in o['records']:
        p=c[r['channel']]['modulus'];T=c[r['channel']]['test_vectors'];C=collections.Counter()
        for (x,a),(y,b) in itertools.combinations(T,2):
            if (x-y)%p:
                g=(a-b)*pow(x-y,-1,p)%p;C[g,(a-g*x)%p]+=1
        (g,b),n=C.most_common(1)[0];assert sum((g*x+b-y)%p==0 for x,y in T)==len(T)-2
        R.append((r['channel'],p,(r['captured']-b)*pow(g,-1,p)%p))
    M=prod(p for _,p,_ in R);B=2**o['bit_limit']
    import random;random.seed(1)
    while 1:
        S=random.sample(R,16);x=int(crt([p for _,p,_ in S],[v for *_,v in S])[0])
        if x<B and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==o['sha256']:break
    bad=sorted(i for i,p,v in R if x%p!=v);print(len(bad),hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==o['sha256'])
    save('20.1',f'{x}|{j(bad)}')

def stage20_2():
    """Composite Register"""
    import random
    random.seed(1);o=load('20/2/observations.json');p=o['p'];P=o['probes'];n=len(P[0][0]);A=[]
    for r in range(n):
        while 1:
            S=random.sample(P,n+1);k=solve([x+[1,y[r]] for x,y in S],n+1,p)
            if k and sum((sum(a*b for a,b in zip(k,x+[1]))-y[r])%p==0 for x,y in P)>=len(P)-5:break
        A.append(k)
    out=[]
    for t in o['target']:out+=solve([k[:n]+[y-k[n]] for k,y in zip(A,t)],n,p)
    while out[-1]==0:out.pop()
    save('20.2',bytes(out),o)

def stage21_1():
    """Binary Lattice"""
    import random
    random.seed(1);o=load('21/1/binary-calibration.json');w=20;T=[(x|1<<w,y) for x,y in o['traces']];print(len(T))
    def gsolve(E,n):  # E list of (mask,bit)
        pv={}
        for m,b in E:
            for c,(m2,b2) in pv.items():
                if m>>c&1:m^=m2;b^=b2
            if not m:
                if b:return None
                continue
            c=m.bit_length()-1
            for k,(m2,b2) in list(pv.items()):
                if m2>>c&1:pv[k]=(m2^m,b2^b)
            pv[c]=(m,b)
        return pv
    A=[]
    for r in range(w):
        while 1:
            pv=gsolve([(x,y>>r&1) for x,y in random.sample(T,24)],w+1)
            if pv is None or len(pv)<w+1:continue
            k=sum(b<<c for c,(m,b) in pv.items())
            e=sum(((x&k).bit_count()&1)!=(y>>r&1) for x,y in T)
            if e<=o['max_faults_per_output_bit']:break
        A.append(k);print(e,end=' ')
    out=[]
    for y in o['capture']:
        pv=gsolve([(k&(1<<w)-1,(y>>r^k>>w)&1) for r,k in enumerate(A)],w);assert len(pv)==w
        out.append('%05x'%sum(b<<c for c,(m,b) in pv.items()))
    save('21.1',','.join(out))

def stage21_2():
    """Mosaic of Salt: Damaged Tesserae"""
    import glob,os,sys,numpy as np
    c=load('21/2/mural-card.json');n=c['size'];T={}
    for f in glob.glob('st/21/2/*.ppm'):
        b=open(f,'rb').read();h=b.split(b'\n',3);w,ht=map(int,h[1].split());T[os.path.basename(f)[:-4]]=np.frombuffer(h[3],np.uint8).reshape(ht,w,3).astype(int)
    E={}
    for t,a in T.items():
        s=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]  # top,right,bottom,left clockwise
        for k in range(4):E[t,k]=[s[(i-k)%4] for i in range(4)]   # rotated clockwise k: new top = old left
    dark={(q,i):bool((E[q][i]<=6).all()) for q in E for i in range(4)}
    P=list(E);fit=lambda a,i,b,l:(not dark[a,i]) and (not dark[b,l]) and abs(E[a][i]-E[b][l][::-1]).sum()<=c['threshold']
    R={a:{b for b in P if b[0]!=a[0] and fit(a,1,b,3)} for a in P};D={a:{b for b in P if b[0]!=a[0] and fit(a,2,b,0)} for a in P}
    print(sum(map(len,R.values()))/len(P))
    def okd(q,r,cc):return dark[q,0]==(r==0) and dark[q,2]==(r==n-1) and dark[q,3]==(cc==0) and dark[q,1]==(cc==n-1)
    sol=[];sys.setrecursionlimit(5000);cnt=0
    def go(i,pl,us):
        nonlocal cnt;cnt+=1
        if i==n*n:sol.append(pl[:]);return
        r,cc=divmod(i,n)
        C=P if i==0 else (R[pl[-1]] if cc else D[pl[i-n]])
        for q in C:
            if q[0] in us or not okd(q,r,cc) or (i==0 and q[0]!=c['anchor']) or (cc and r and q not in D[pl[i-n]]):continue
            pl.append(q);us.add(q[0]);go(i+1,pl,us);pl.pop();us.discard(q[0])
            if len(sol)>1:return
    go(0,[],set());print(cnt,len(sol))
    save('21.2',','.join(f'{t}:{k}' for t,k in sol[0]))

def stage22_1():
    """Prism Matrix"""
    import random,zlib
    random.seed(1);o=load('22/1/calibration.json');c=load('22/1/capture.json');p=o['modulus'];L=o['channel_labels']
    pm=[max(range(6),key=lambda i:sum(l['canonical'][i]==l['exported'][k] for l in L)) for k in range(6)]
    print(pm,sum(all(l['exported'][k]==l['canonical'][pm[k]] for k in range(6)) for l in L))
    def un(e):
        r=[0]*6
        for k in range(6):r[pm[k]]=e[k]
        return r
    S=[(s['id'],s['stimulus'],un(s['exported'])) for s in o['samples']]
    while 1:
        q=random.sample(S,7);A=[solve([x+[1,y[r]] for _,x,y in q],7,p) for r in range(6)]
        if None in A:continue
        bad=[i for i,x,y in S if any((sum(a*b for a,b in zip(A[r],x+[1]))-y[r])%p for r in range(6))]
        if len(bad)<=9:break
    print(len(bad));f=c['initial_feedback'];m=''
    for b in c['blocks']:
        y=un(b);x=solve([A[r][:6]+[y[r]-A[r][6]] for r in range(6)],6,p);m+=''.join(c['alphabet'][(u-v)%p] for u,v in zip(x,f));f=y
    for l in range(len(m),len(m)-6,-1):
        if zlib.crc32(m[:l].encode())==c['crc32']:print('crc ok',l,len(m));m=m[:l];break
    save('22.1',m+'|'+j(sorted(bad)))

def stage22_2():
    """Quiet Carrier: Overlapping Frames"""
    import numpy as np,zlib
    c=load('22/2/receiver.json');x=np.fromfile('st/22/2/capture.i16','<i2').astype(float);pl=np.fromfile('st/22/2/pilot.i16','<i2')
    runs=[len(list(g)) for _,g in itertools.groupby(np.sign(pl))];b=collections.Counter(runs).most_common(1)[0][0];ex=[i+1 for i,r in enumerate(runs) if r==b+1];P=ex[0];print(b,ex,len(x))
    nb=len(c['sync'])+c['payload_bytes']*14;nc=nb*31;e=np.cumsum([0]+[b+((i+1)%P==0) for i in range(nc)]);print(nb,e[-1])
    cu=np.r_[0,np.cumsum(x)];sy=np.array([1 if s=='1' else -1 for s in c['sync']]);R=[]
    for s in range(c['start_interval'][0],c['start_interval'][1]+1):
        if s+e[-1]>len(x):break
        ch=np.diff(cu[s+e]).reshape(nb,31)
        for k,code in enumerate(c['chip_candidates']):
            d=ch@np.array(code);R.append((abs(d).sum(),s,k,d))
    R.sort(key=lambda r:-r[0]);print([(r[:3]) for r in R[:8]])
    for r in R[:40]:
        d=r[3];g=np.sign(d[:16]@sy);bits=(d*g>0).astype(int);h=(bits[:16]!=(sy>0)).sum();cw=bits[16:].reshape(7,-1).T;nib=[]
        for w in cw:
            w=list(w);z=0
            for i in range(7):
                if w[i]:z^=i+1
            if z:w[z-1]^=1
            nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
        B=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib),2));ok=zlib.crc32(B[:32])==int.from_bytes(B[32:],'big')
        if ok:print(r[:3],h);save('22.2',B[:32]);break
    else:print('none')

def stage23_1():
    """Circular Multiplication"""
    o=load('23/1/observations.json');p=o['p'];n=17;C=collections.Counter()
    for x,y in o['probes']:
        k=solve([[x[(i-t)%n] for t in range(n)]+[y[i]] for i in range(n)],n,p)
        if k:C[tuple(k)]+=1
    print(C.most_common(2)[0][1],len(o['probes']))
    k=C.most_common(1)[0][0]
    if C[k]==1:
        # sparse per-cell errors: robust fit on pooled equations
        import random;E=[[x[(i-t)%n] for t in range(n)]+[y[i]] for x,y in o['probes'] for i in range(n)]
        best=(0,)
        for q in range(3000):
            k=solve(random.sample(E,n),n,p)
            if k:
                s=sum(sum(a*b for a,b in zip(k,e))%p==e[n] for e in E);best=max(best,(s,k))
                if s>len(E)*.6:break
        print(best,len(E));k=best[1]
    m=[]
    for t in o['target']:m+=solve([[k[(i-q)%n] for q in range(n)]+[t[i]] for i in range(n)],n,p)
    save('23.1',bytes(m).rstrip(b'\0'),o)

def stage23_2():
    """Rotated Bit Bus"""
    o=load('23/2/observations.json');P=o['probes'];mp=[]
    for i in range(32):
        b=[]
        for q in range(32):
            s=sum((x>>q&1)^(y>>i&1) for x,y in P);b.append((min(s,len(P)-s),q,int(s>len(P)/2)))
        b.sort();mp.append(b[0])
    print(sorted(q for _,q,_ in mp)==list(range(32)),sum(e for e,*_ in mp))
    r=b''.join(sum(((t>>i&1)^m)<<q for i,(_,q,m) in enumerate(mp)).to_bytes(4,'little') for t in o['target'])
    save('23.2',r,o)

def stage24_1():
    """Sealed Cargo"""
    from functools import lru_cache
    o=load('24/1/cargo.json');w=o['weights'];n=len(w);C=o['capacity'];I={tuple(sorted(x)) for x in o['incompatibilities']}
    S=[[] for _ in range(n)]
    def gen(s,t,i):
        S[s[0]].append((list(s),sum(1<<v for v in s)))
        for k in range(i,n):
            if t+w[k]<=C and all((v,k) not in I for v in s):gen(s+[k],t+w[k],k+1)
    for a in range(n):gen([a],w[a],a+1)
    for s in S:s.sort()
    @lru_cache(None)
    def best(m,k):
        if not m:return ()
        if k==0 or sum(w[i] for i in range(n) if m>>i&1)>k*C:return None
        a=(m&-m).bit_length()-1
        for s,b in S[a]:
            if b&m==b:
                r=best(m^b,k-1)
                if r is not None:return (tuple(s),)+r
    for k in range(1,n+1):
        r=best((1<<n)-1,k)
        if r:break
    save('24.1',f"{len(r)}|"+';'.join(j(s) for s in r))

def stage24_2():
    """Twofold Inventory"""
    import numpy as np
    o=load('24/2/inventory.json');I=o['items'];n=len(I);h=n//2
    B=8
    def sums(L):
        a=np.zeros((1,3),np.int64)
        for i in L:a=np.concatenate([a,a+np.array([i['mass'],i['flux'],1<<(B*i['class'])],np.int64)])
        return a
    A=sums(I[:h]);D=sums(I[h:]);T=np.array([o['total_mass'],o['total_flux'],sum(c<<(B*k) for k,c in enumerate(o['class_counts']))],np.int64)
    R=T-A;s=np.argsort(D[:,0]);q=D[s,0];l=np.searchsorted(q,R[:,0]);H=[]
    for i in np.flatnonzero((l<len(q))&(q[np.minimum(l,len(q)-1)]==R[:,0])):
        k=l[i]
        while k<len(q) and q[k]==R[i,0]:
            if (D[s[k]]==R[i]).all():H.append((int(i),int(s[k])))
            k+=1
    print(H);a,b=H[0]
    save('24.2',j(sorted([I[i]['id'] for i in range(h) if a>>i&1]+[I[h+i]['id'] for i in range(n-h) if b>>i&1])))

def stage25_1():
    """Causal Order"""
    import zlib
    o=load('25/1/chronology.json');L=[]
    for b,g in enumerate(o['groups']):
        assert g['slot_sum']==16*b+6
        M=sorted(g['members']);z=[]
        for p in itertools.permutations(range(4*b,4*b+4)):
            P=dict(zip(M,p))
            if sum((i+1)*x for i,x in enumerate(p))==g['weighted'] and all(P[x]<P[y] for x,y in o['precedence'] if x in P and y in P):z.append(sorted(M,key=P.get))
        L.append(z)
    print([len(z) for z in L]);H=[]
    for c in itertools.product(*L):
        s=[x for g in c for x in g]
        if zlib.crc32(','.join(s).encode())==o['order_crc32']:
            P={x:i for i,x in enumerate(s)}
            if all(P[x]<P[y] for x,y in o['precedence']):H.append(s)
    print(len(H));save('25.1',','.join(H[0]))

def stage25_2():
    """Red Dispatch: Shared Rig"""
    o=load('25/2/schedule.json');J=o['jobs'];C=o['crews'];ks=[k for k in o if k not in('jobs','crews','travel_charge')];print(ks)
    F=o['fees'];n=14
    tr=next(o[k] for k in ks if 'travel' in k or 'initial' in k);tt=next(o[k] for k in ks if 'time' in k and o[k] is not tr);tf=next(o[k] for k in ks if o[k] is not F and o[k] is not tr and o[k] is not tt)
    print([[len(x),len(x[0]),max(v for r in x for v in r if v is not None)] for x in (F,tr,tt,tf)])
    O=[]
    for c in range(7):
        z=[]
        for a in range(n):
            if F[c][a] is None or tr[c][a] is None:continue
            s=max(J[a]['earliest'],C[c]['ready']+tr[c][a]);f=s+J[a]['duration']
            if f>J[a]['latest_finish']:continue
            for b in range(n):
                if a==b or F[c][b] is None or tt[a][b] is None or tf[a][b] is None:continue
                s2=max(J[b]['earliest'],f+tt[a][b]);f2=s2+J[b]['duration']
                if f2>J[b]['latest_finish']:continue
                r1=((1<<f)-(1<<s)) if J[a]['equipment'] else 0;r2=((1<<f2)-(1<<s2)) if J[b]['equipment'] else 0
                z.append((F[c][a]+F[c][b]+tf[a][b]+tr[c][a]*o['travel_charge'],(a,b),1<<a|1<<b,r1|r2))
        O.append(z)
    print([len(z) for z in O]);D={(0,0):(0,())}
    for z in O:
        E={}
        for (m,r),(c,v) in D.items():
            for w,p,jm,rm in z:
                if m&jm or r&rm:continue
                k=(m|jm,r|rm);x=(c+w,v+(p,))
                if k not in E or x<E[k]:E[k]=x
        D=E;print(len(D),end=' ')
    c,v=min(D.values())
    save('25.2','|'.join(f"C{i:02}:J{a:02}>J{b:02}" for i,(a,b) in enumerate(v))+f'|{c}')

def stage26_1():
    """Projection Calc"""
    from ortools.sat.python import cp_model
    o=load('26/1/projection.json');W,H=o['width'],o['height'];m=cp_model.CpModel();x=[m.NewIntVar(0,o['max_cell'],'') for _ in range(W*H)]
    for r in range(H):m.Add(sum(x[r*W:r*W+W])==o['row_totals'][r])
    for c in range(W):m.Add(sum(x[c::W])==o['column_totals'][c])
    B=[]
    for q in o['measurements']:
        b=m.NewBoolVar('');B.append(b);m.Add(sum(a*v for a,v in zip(q['mask'],x) if a)==q['reading']).OnlyEnforceIf(b.Not())
    m.Add(sum(B)<=o['faults']);s=cp_model.CpSolver();s.parameters.num_workers=8;s.parameters.max_time_in_seconds=100
    print(s.StatusName(s.Solve(m)),s.WallTime());v=[s.Value(a) for a in x]
    bad=[q['id'] for q in o['measurements'] if sum(a*b for a,b in zip(q['mask'],v))!=q['reading']]
    save('26.1',''.join(map(str,v))+'|'+j(bad))

def stage26_2():
    """The Twelve Notices"""
    o=load('26/2/observations.json');p=10007;K={};F=0;C=collections.Counter
    for c in sorted({x[0] for x in o['calibration']}):
        T=[(t,l) for d,t,l in o['calibration'] if d==c]
        n,a,b=max((C((l-a*t)%p for t,l in T).most_common(1)[0][1],a,C((l-a*t)%p for t,l in T).most_common(1)[0][0]) for a in range(2,8));F+=len(T)-n;K[c]=(a,b)
    print(K,F);E=collections.defaultdict(list)
    for c,e,l in o['logs']:
        a,b=K[c];E[e].append([t for t in range(1000,4001) if (a*t+b)%p==l])
    for e,v in E.items():print(e,v)
    R=[]
    for e,v in E.items():
        k=C(t for x in v for t in x).most_common(1)
        if k and k[0][1]>=2:R.append((k[0][0],e))
    R.sort();save('26.2',j(e for _,e in R),o)

def stage27_1():
    """Triangular Function"""
    o=load('27/1/observations.json');w=o['width'];P=o['probes'];N=len(P);one=(1<<N)-1;print(N)
    X=[sum((x>>i&1)<<k for k,(x,_) in enumerate(P)) for i in range(w)];Y=[sum((y>>i&1)<<k for k,(_,y) in enumerate(P)) for i in range(w)]
    F=[]
    for i in range(w):
        Bs={}  # pivot -> (vec, combo) ; combo bit w = const
        def red(v,c=0):
            for q,(b,d) in Bs.items():
                if v>>q&1:v^=b;c^=d
            return v,c
        for v,c in [(one,1<<w)]+[(X[t],1<<t) for t in range(i)]:
            v,c=red(v,c);q=v.bit_length()-1;assert v
            for k,(b,d) in list(Bs.items()):
                if b>>q&1:Bs[k]=(b^v,d^c)
            Bs[q]=(v,c)
        v,c=red(X[i]^Y[i]);h=[]
        if not v:h.append((c,None))
        for a,b in itertools.combinations(range(i),2):
            z,d=red(X[a]&X[b])
            if z==v and v:h.append((c^d,(a,b)))
        if len(h)!=1:print(i,h)
        F.append(h[0])
    out=b''
    for t in o['target']:
        x=0
        for i in range(w):
            c,q=F[i];b=(t>>i&1)^((c&((x)|1<<w)).bit_count()&1)
            if q:b^=(x>>q[0]&1)&(x>>q[1]&1)
            x|=b<<i
        out+=x.to_bytes(3,'little')
    save('27.1',out.rstrip(b'\0'),o)

def stage27_2():
    """Network Projection"""
    from ortools.sat.python import cp_model
    o=load('27/2/network.json');n=len(o['nodes']);print({k:len(v) if hasattr(v,'__len__') else v for k,v in o.items()})
    L=o['label_calibration'];pm=[max(range(n),key=lambda i:sum(l[0][i]==l[1][k] for l in L)) for k in range(n)];print(sorted(pm)==list(range(n)),sum(all(l[1][k]==l[0][pm[k]] for k in range(n)) for l in L),len(L))
    S=next(v for k,v in o.items() if isinstance(v,list) and isinstance(v[0],dict))
    m=cp_model.CpModel();A={(a,b):m.NewBoolVar('') for a in range(n) for b in range(a+1,n)};e=lambda a,b:A[min(a,b),max(a,b)]
    for k in range(n):
        v=pm[k];B=[]
        for s in S:
            b=m.NewBoolVar('');B.append(b)
            m.Add(sum(p*e(v,t) for t,p in enumerate(s['probe']) if t!=v and p)==s['measured'][k]).OnlyEnforceIf(b.Not())
        m.Add(sum(B)<=o['max_corrupt_per_channel'])
    s=cp_model.CpSolver();s.parameters.num_workers=8;s.parameters.max_time_in_seconds=100;print(s.StatusName(s.Solve(m)),s.WallTime())
    V=o['nodes'];save('27.2',','.join(f'{V[a]}>{V[b]}' for a,b in sorted(A) if s.Value(A[a,b]))+'|'+j(pm))

def stage28_1():
    """Anonymous Erasure Rows"""
    o=load('28/1/observations.json');p=o['p'];X=dict(o['lane_calibration']);G=collections.defaultdict(list)
    for s,l,v in o['packets']:G[s].append((X[l],v))
    r=[]
    for s in sorted(G):r+=solve([[pow(x,i,p) for i in range(6)]+[v] for x,v in G[s]],6,p)
    save('28.1',bytes(r).rstrip(b'\0'),o)

def stage28_2():
    """Weighted Syntax"""
    o=load('28/2/parse.json');T=o['terminals'];n=len(T);D={}
    for i,t in enumerate(T):D[i,i+1]={a:(o['leaf_costs'][a][t],f'{a}({t})') for a in o['symbols']}
    for L in range(2,n+1):
        for i in range(n-L+1):
            d={}
            for k in range(i+1,i+L):
                l,r=D[i,k],D[k,i+L]
                for a,b,c,w in o['rules']:
                    if b in l and c in r:
                        q=w+l[b][0]+r[c][0]
                        if a not in d or q<=d[a][0]:
                            z=(q,f'{a}({l[b][1]},{r[c][1]})')
                            if a not in d or z<d[a]:d[a]=z
            D[i,i+L]=d
    c,s=D[0,n][o['root']];save('28.2',f'{c}|{s}')

def stage29_1():
    """Hidden Dendrite"""
    o=load('29/1/echo-ranges.json');G=collections.defaultdict(list)
    for a,b,h in o['replicates']:G[min(a,b),max(a,b)].append(h)
    M={k:collections.Counter(v).most_common(1)[0] for k,v in G.items()};print(len(M),collections.Counter(c for _,c in M.values()))
    cl={l:frozenset([l]) for l in o['leaves']};R=[]
    for h in sorted({v for v,_ in M.values()}):
        E=[k for k,(v,_) in M.items() if v==h];s={cl[x] for e in E for x in e}
        if len(s)!=2:print('odd',h,len(s))
        u=frozenset().union(*s);a,b=list(s)[:2]
        if len(E)!=len(a)*len(b):print('bad',h)
        for x in u:cl[x]=u
        R.append((h,sorted(u)))
    print(len(R));save('29.1',';'.join(f'{h}:{j(u)}' for h,u in R))

def stage29_2():
    """Last Logbook: Anonymous Media"""
    save('29.2',logbook('29/2'))

def stage30_1():
    """Column Cipher"""
    o=load('30/1/observations.json');B=[(x[i:i+7],y[i:i+7]) for x,y in o['probes'] for i in range(0,len(x),7)];M=[]
    def ok(q,i):
        f={}
        return all(f.setdefault(a[q],b[i])==b[i] for a,b in B)
    pm=[[q for q in range(7) if ok(q,i)] for i in range(7)];print(pm)
    if not all(pm):
        pm=[[max(range(7),key=lambda q:len(B)-len({(a[q],b[i]) for a,b in B}))] for i in range(7)];print(pm)
    C=collections.defaultdict(collections.Counter)
    for a,b in B:
        for i in range(7):C[b[i]][a[pm[i][0]]]+=1
    S={k:v.most_common(1)[0][0] for k,v in C.items()};r=''
    for k in range(0,len(o['target']),7):
        t=[None]*7
        for i in range(7):t[pm[i][0]]=S[o['target'][k+i]]
        r+=''.join(t)
    save('30.1',r[:o['length']],o)

def stage30_2():
    """Anonymous Scans"""
    o=load('30/2/clouds.json');G=[tuple(g) for g in o['global']];S=set(G);R=[]
    for s in o['scans']:
        P=s['points'];best=[]
        for ax in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                c=collections.Counter()
                for p in P:
                    q=[sg[i]*p[ax[i]] for i in range(3)]
                    for g in G:c[g[0]-q[0],g[1]-q[1],g[2]-q[2]]+=1
                t,n=c.most_common(1)[0];best.append((n,ax,sg,t))
        best.sort(reverse=True);print(s['id'],[b[0] for b in best[:3]]);n,ax,sg,t=best[0];R.append((s['id'],j(ax+sg+t)))
    save('30.2',';'.join(f'{a}:{b}' for a,b in sorted(R)))

def stage31():
    """Serpentine Film / Latent Channel"""
    o=load('31/1/observations.json');I=[0]*(12*len(o['rows']))
    for y,p,m in o['rows']:
        q=[v^m^17 for v in p]
        if y&1:q.reverse()
        I[12*y:12*y+12]=q
    save('31.1',''.join(o['alphabet'][I[i]] for i in o['indices']),o)
    o=load('31/2/automaton.json');T,E,O=o['transition_cost'],o['emission_cost'],o['observations'];n=len(T);N=len(O)
    B=[[10**9]*n for _ in range(N)];B[N-1][o['terminal']]=E[o['terminal']][O[-1]]
    for t in range(N-2,-1,-1):
        for s in range(n):B[t][s]=E[s][O[t]]+min(T[s][k]+B[t+1][k] for k in range(n))
    s=o['start'];r='';tot=min(T[s][k]+B[0][k] for k in range(n))
    for t in range(N):s=min(range(n),key=lambda k:(T[s][k]+B[t][k],k));r+=o['states'][s]
    save('31.2',f'{tot}|{r}')

def stage32_1():
    """Numbered Shares"""
    o=load('32/1/observations.json');p=o['p'];R=[]
    for a,b,y in o['shares']:
        x=[x for x in range(1,101) if (x*x+17*x+9)%p==a and (x**3+3*x)%p==b];assert len(x)==1,(a,b,x);R.append((x[0],y))
    d,e=11,9
    s=solve([[pow(x,i,p) for i in range(d+e+1)]+[-y*pow(x,i,p) for i in range(e)]+[y*pow(x,e,p)] for x,y in R],d+2*e+1,p)
    E=s[d+e+1:]+[1];G=[r for r in R if ev(E,r[0],p)];print(len(R),len(G))
    save('32.1',j(solve([[pow(x,i,p) for i in range(d+1)]+[y] for x,y in G],d+1,p)),o)

def stage32_2():
    """Sable Grammar: Fractured Dialects"""
    o=load('32/2/parallel-corpus.json');C=collections.Counter
    print({k:len(v) for k,v in o.items()});Q=next(v for k,v in o.items() if k!='examples')
    V=collections.defaultdict(C);N=collections.defaultdict(C);T=collections.defaultdict(C);bad=C()
    def parse(u):
        s=ob=v=None
        for w in u.split():
            if w[:2] in('qu','za') and w[-2:] in('il','or'):
                k=(w[2:],)
                if w[:2]=='qu':s=w[2:]
                else:ob=w[2:]
            else:v=w
        return s,v,ob
    def num(b):return 'one' if b.endswith('il') else 'many'
    for e in o['examples']:
        s,v,b=parse(e['utterance']);g=e['gloss']
        if None in(s,v,b):bad['parse']+=1;continue
        for x,l,n in((s,g[0],g[1]),(b,g[3],g[4])):
            if l!='?':N[x][l]+=1
            if n!='?' and n!=num(x):bad['num']+=1
        if g[2]!='?':V[v[:-2]][g[2]]+=1
        T[v[-2:]][g[5]]+=1
    print(bad,dict(T));print({k:dict(v) for k,v in V.items()});print({k:dict(v) for k,v in N.items() if len(v)>1},len(N))
    print(sorted((v.most_common(1)[0][0],k) for k,v in N.items()))
    S={}
    for x,c in N.items():
        l=c.most_common(1)[0][0]
        for suf in('il','vor','or'):
            if x.endswith(suf):S.setdefault(x[:-len(suf)],l);break
    out=[]
    for u in Q:
        u=u if isinstance(u,str) else u['utterance'];s,v,b=parse(u);f=[]
        for x in(s,b):
            if x in N:l=N[x].most_common(1)[0][0]
            else:
                z=[S[x[:-len(t)]] for t in('il','vor','or') if x.endswith(t) and x[:-len(t)] in S];l=z[0] if z else '??'+x
            f.append((l,num(x)))
        out.append('-'.join([*f[0],V[v[:-2]].most_common(1)[0][0],*f[1],T[v[-2:]].most_common(1)[0][0]]))
    save('32.2','|'.join(out).lower());print([x for x in out if '?' in x])

def stage33():
    """Subset Transcript / Two Half-Rounds"""
    o=load('33/1/observations.json');w=o['weights'];n=len(w);h=n//2
    def S(R):
        a=[(0,0,0,0)]
        for i in R:a+=[(x+w[i],c+(i+1)**3,k+1,m|1<<i) for x,c,k,m in a]
        return a
    D=collections.defaultdict(list)
    for x,c,k,m in S(range(h)):D[x,c,k].append(m)
    H=[m|q for x,c,k,m in S(range(h,n)) for q in D.get((o['sum']-x,o['check']-c,15-k),())];print(len(H))
    save('33.1',j(i for i in range(n) if H[0]>>i&1),o)
    o=load('33/2/observations.json');F={};G={}
    for a,b in o['probes']:
        L,R,l,r=a>>4,a&15,b>>4,b&15
        assert F.setdefault(R,L^l)==L^l and G.setdefault(l,R^r)==R^r
    q=[]
    for t in o['target']:
        l,r=t>>4,t&15;R=r^G[l];q.append((l^F[R])<<4|R)
    save('33.2',bytes(q),o)

def stage34_1():
    """Textile Codec"""
    import glob,zlib,struct
    c=load('34/1/codec-calibration.json');A=load('34/1/archive-card.json');T=[0]*len(c['possible_characters'])
    for w in c['witnesses']:T[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
    print(sorted(T)==c['possible_characters']);B=collections.defaultdict(set);nf=0
    for f in glob.glob('st/34/1/*.dat'):
        b=open(f,'rb').read();cr,sz,tag=struct.unpack('>IHB',b[:7]);r=b[7:];m=T[:];o=bytearray();nf+=1
        if len(r)%2 or any(r[i]==0 or r[i+1]>=len(T) for i in range(0,len(r),2)):continue
        for i in range(0,len(r),2):
            for _ in range(r[i]):x=m.pop(r[i+1]);m.insert(0,x);o.append(x)
        if len(o)!=sz:continue
        n=sz;P=sorted(range(n),key=lambda i:o[i])
        for s in range(n):
            q=[];i=s
            for _ in range(n):i=P[i];q.append(o[i])
            q=bytes(q)
            if zlib.crc32(q)==cr:B[tag].add((cr,q));break
    print(nf,sum(map(len,B.values())));H=[]
    def go(i,tag,acc,last):
        if i==A['parts']:
            for full in (b''.join(acc),b''.join(x[3:] for x in acc)):
                if last==A['terminal_crc32'] and hashlib.sha256(full).hexdigest()==A['archive_sha256']:H.append(acc);print('sha ok');break
            return
        for cr,p in B[tag]:
            if p[:3]==b'%02d|'%i:go(i+1,cr&255,acc+[p],cr)
    go(0,0,[],0);print(len(H));save('34.1',b''.join(x[3:] for x in H[0]))

def stage34_2():
    """Perspective Survey"""
    from fractions import Fraction as Fr
    import random
    random.seed(1);o=load('34/2/observations.json');p=2**61-1;f=lambda s:(lambda q:q.numerator*pow(q.denominator,-1,p)%p)(Fr(s))
    R=[(x,y,f(u),f(v)) for x,y,u,v in o['control']]
    def rows(x,y,u,v):return [[x,y,1,0,0,0,-u*x,-u*y,101*u],[0,0,0,x,y,1,-v*x,-v*y,101*v]]
    def mp(k,x,y):
        w=pow((k[6]*x+k[7]*y+101)%p,-1,p);return (k[0]*x+k[1]*y+k[2])*w%p,(k[3]*x+k[4]*y+k[5])*w%p
    b=(0,)
    for _ in range(2000):
        S=random.sample(R,4);k=solve([r for s in S for r in rows(*s)],8,p)
        if not k:continue
        try:n=sum(mp(k,x,y)==(u,v) for x,y,u,v in R)
        except ValueError:continue
        b=max(b,(n,k))
        if n>=len(R)-5:break
    print(b[0],len(R),[x if x<p//2 else x-p for x in b[1]]);t=tuple(f(s) for s in o['photograph'])
    H=[(x,y) for x in range(1,12) for y in range(1,12) if (b[1][6]*x+b[1][7]*y+101)%p and mp(b[1],x,y)==t];print(H)
    save('34.2',j(H[0]),o)

def stage35_1():
    """Parity Cathedral: Twin Choirs"""
    o=load('35/1/paired-shares.json');f,b=twin([(r['x'],*r['unordered_pair']) for r in o['rows'] if r['unordered_pair']],7,o['bad_pairs'],o['modulus'])
    save('35.1',f'{j(f[0])}|{j(f[1])}|{j(b)}')

def stage35_2():
    """Interference Spectrum"""
    o=load('35/2/spectrum-graph.json');C=o['costs'];n=len(C);A=[[] for _ in range(n)]
    for a,b in o['edges']:A[max(a,b)].append(min(a,b))
    lb=[0]*(n+1)
    for i in range(n-1,-1,-1):lb[i]=lb[i+1]+min(C[i])
    best=[10**9,None];c=[0]*n
    def go(i,s):
        if s+lb[i]>=best[0]:return
        if i==n:best[:]=[s,c[:]];return
        F={c[a] for a in A[i]}
        for k in range(4):
            if k not in F:c[i]=k;go(i+1,s+C[i][k])
    go(0,0);save('35.2',f"{best[0]}|{''.join(map(str,best[1]))}")

def stage36_1():
    """Clockwork Oracle: Scrambled Register Bus"""
    o=load('36/1/calibration.json');P=load('36/1/program.json');h=bytes.fromhex
    TT=[(h(t['before']),t['instructions'],h(t['exported_after'])) for t in o['compound_traces']];ops=sorted({i[0] for i in P['instructions']}|{i[0] for t in TT for i in t[1]});print(ops)
    mp,pm=infer(TT,ops,o['registers']);r=back(P['instructions'],h(P['exported_terminal']),pm,mp)
    save('36.1',f"{r.hex()}|{j(pm)}|{','.join(f'{k}:{nm[mp[k]]}' for k in sorted(mp))}")

def stage36_2():
    """Trellis Echo"""
    import zlib
    k=load('36/2/known-experiments.json');c=load('36/2/capture.json');n=3;S=[]
    for t in k['training']:
        h=0
        for i,b in enumerate(t['input']):x=h<<1|int(b);h=x&15;S.append((x,t['output'][n*i:n*i+n]))
    M=[]
    for ch in range(n):
        e=sorted((sum(((x&m).bit_count()&1)^p!=int(y[ch]) for x,y in S),m,p) for m in range(1,32) for p in(0,1));print(e[:2],len(S));M.append(e[0][1:])
    E=c['encoded'];N=len(E)//n;out=[[((x&m).bit_count()&1)^p for m,p in M] for x in range(32)]
    D=[0]+[10**9]*15;T=[]
    for i in range(N):
        y=[int(z) for z in E[n*i:n*i+n]];d=[(10**9,0)]*16
        for s in range(16):
            for b in(0,1):
                x=s<<1|b;d[x&15]=min(d[x&15],(D[s]+sum(u!=v for u,v in zip(out[x],y)),s))
        D=[a for a,_ in d];T.append([s for _,s in d])
    s=0;bits=[]
    for i in range(N-1,-1,-1):bits.append(s&1);s=T[i][s]
    bits=bits[::-1][:N-4];b=''.join(map(str,bits));B=bytes(int(b[i:i+8],2) for i in range(0,len(b),8));print(D[0],len(B),B,zlib.crc32(B[:-4])==int.from_bytes(B[-4:],'big'))
    save('36.2',B[:-4]+f"|{j(m for m,_ in M)}|{''.join(str(p) for _,p in M)}".encode())

def stage37_1():
    """Congruence Matrix"""
    from sympy.ntheory.modular import crt
    import random
    random.seed(1);o=load('37/1/observations.json');S=[]
    for t in o['tables']:
        p=t['p']
        while 1:
            s=solve(random.sample(t['rows'],5),5,p)
            if s and sum(sum(a*b for a,b in zip(r,s))%p==r[5] for r in t['rows'])==len(t['rows'])-3:break
        S.append(s)
    save('37.1',j(int(crt([t['p'] for t in o['tables']],[s[i] for s in S])[0]) for i in range(5)),o)

def stage37_2():
    """Circular Bloom: Repeated Islands"""
    import sys
    o=load('37/2/short-reads.json');B=load('37/2/paired-reads.json')['bridges'];k,N=o['k'],o['length'];rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
    C=collections.Counter(min(r,rc(r)) for r in o['reads']);M={s:int(c/o['nominal_depth']+.5) for s,c in C.items()};M={s:m for s,m in M.items() if m}
    print(len(M),sum(M.values()),N,collections.Counter(M.values()),collections.Counter(C.values()))
    R=dict(M);a=o['anchor'];sys.setrecursionlimit(10000);sol=[];steps=0
    P=[(b['left'],b['right'],b['start_distance']) for b in B];PP=P+[(rc(r),rc(l),d) for l,r,d in P]
    def okpairs(s):
        c=s+s[:200];
        return all(any(c.startswith(r,i+d) for l,r,d in((l,r,d),(rc(r),rc(l),d)) for i in range(N) if c.startswith(l,i)) for l,r,d in P)
    # iterative DFS
    st=[(a,0)];seq=list(a);cn=lambda s:min(s,rc(s));R[cn(a)]-=1;used=[cn(a)];stack=[iter('ACGT')]
    uniq={l for l,r,d in PP if M.get(cn(l))==1}
    def bad(seq):
        n=len(seq);w=''.join(seq[-k:])
        for l,r,d in PP:
            if l in uniq and n-k-d>=0 and ''.join(seq[n-k-d:n-d])==l and w!=r:return True
            if M.get(cn(r))==1 and w==r and n-k-d>=0 and ''.join(seq[n-k-d:n-d])!=l:return True
        return False
    while stack and steps<3*10**7:
        steps+=1
        try:c=next(stack[-1])
        except StopIteration:
            stack.pop();R[used.pop()]+=1;seq.pop();continue
        w=''.join(seq[-(k-1):])+c;q=cn(w)
        if len(seq)<N+k-1 and R.get(q,0)>0:
            seq.append(c)
            if len(used)+1<=N and not bad(seq):
                R[q]-=1;used.append(q);stack.append(iter('ACGT'))
                if len(used)==N:
                    s=''.join(seq)
                    if s[N:]==s[:k-1]:
                        z=s[:N]
                        if okpairs(z):sol.append(z);print('sol',len(sol))
                        if len(sol)>3:break
            else:seq.pop()
    print(steps,len(sol));save('37.2',sol[0])

def stage38():
    """Mixed Radix / Carved Record Trail"""
    import base64,zlib,struct
    o=load('38/1/observations.json');b=o['bases'];n=len(b)
    def dg(x):
        r=[]
        for q in b:r.append(x%q);x//=q
        return r
    P=[(dg(x),y) for x,y in o['probes']];pm=[[i for i in range(n) if all(d[i]==y[k] for d,y in P)] for k in range(n)];print(pm)
    d=[0]*n
    for k in range(n):d[pm[k][0]]=o['target'][k]
    x=0
    for q,v in zip(b[::-1],d[::-1]):x=x*q+v
    save('38.1',str(x),o)
    o=load('38/2/observations.json');I=base64.b64decode(o['image']);V=collections.defaultdict(list);i=-1
    while (i:=I.find(b'\x9d\x53\x52',i+1))>=0:
        r=I[i+3:]
        if len(r)<23:continue
        L=r[22];q=r[:23+L+20]
        if len(q)<43+L:continue
        ok=hashlib.sha256(q[:23+L]).digest()[:16]==q[23+L:39+L];cr=zlib.crc32(q[:39+L])==int.from_bytes(q[39+L:],'big')
        if ok and cr:V[q[23+L:39+L]].append((int.from_bytes(q[:2],'big'),q[6:22],q[23:23+L]))
    print(len(V));c=bytes.fromhex(o['terminal']);out=[]
    while c!=bytes(16):s,p,m=V[c][0];out.append((s,m));c=p
    out.reverse();print([s for s,_ in out]);save('38.2',b''.join(m for _,m in out),o)

def stage39():
    """Fragment Pool / Unwritten Parities"""
    import zlib
    o=load('39/1/observations.json');G=collections.defaultdict(lambda:collections.defaultdict(set));tot=0
    for h in o['pages']:
        b=bytes.fromhex(h)
        if zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'little'):G[b[:4],b[5]][b[4]].add(b[6:-4]);tot+=1
    print(tot,len(o['pages']));V=collections.defaultdict(list)
    for (f,n),P in G.items():
        if len(P)<n:print('incomplete');continue
        for c in itertools.product(*[P[i] for i in range(n)]):
            b=b''.join(c);
            if len(b)==38 and zlib.crc32(b[:34])==int.from_bytes(b[34:],'little') and hashlib.blake2s(b[:22],digest_size=12).digest()==b[22:34]:V[b[22:34]].append((int.from_bytes(b[:2],'little'),b[2:14],b[14:22]))
    c=bytes.fromhex(o['terminal']);r=[]
    while c!=bytes(12):s,p,m=V[c][0];r.append((s,m));c=p
    r.reverse();print([s for s,_ in r]);save('39.1',b''.join(m for _,m in r),o)
    o=load('39/2/parity-card.json');n=169;K={int(k):v for k,v in o['known'].items()};U=[i for i in range(n) if i not in K]
    M=[[int(u in set(q['cells'])) for u in U]+[(q['parity']+sum(K.get(c,0) for c in q['cells']))%2] for q in o['parities']]
    R,pv=rref(M,len(U),2);print(len(U),len(pv))
    free=[i for i in range(len(U)) if i not in pv]
    for t in itertools.product((0,1),repeat=len(free)):
        s=[0]*len(U)
        for i,v in zip(free,t):s[i]=v
        for r,c in zip(R,pv):s[c]=(r[len(U)]+sum(r[i]*s[i] for i in free))%2
        A=dict(K);A.update(zip(U,s));z=''.join(str(A[i]) for i in range(n))
        if zlib.crc32(z.encode())==o['checksum']:save('39.2',z);break
    else:print('no crc')

def stage40_1():
    """Sheared Codebook"""
    import zlib
    k=load('40/1/codebook-calibration.json');c=load('40/1/capture.json')
    def cw(n):
        d=[n>>3&1,n>>2&1,n>>1&1,n&1];w=[0]*8;w[3],w[5],w[6],w[7]=d
        w[1]=w[3]^w[5]^w[7];w[2]=w[3]^w[6]^w[7];w[4]=w[5]^w[6]^w[7];return w[1:]
    T=[(cw(n),e) for n,e in k['training']];pm=[];pl=[]
    for i in range(7):
        z=sorted((sum(w[q]^p!=e[i] for w,e in T),q,p) for q in range(7) for p in(0,1));print(z[:2]);pm.append(z[0][1]);pl.append(z[0][2])
    n=c['word_count'];A={t['tag']:t['actual_plane'] for t in k['plane_tags']};B={}
    for i,t in enumerate(c['planes']):B[A[t]]=c['bits'][i*n:i*n+n]
    nb=[]
    for i in range(n):
        w=[0]*7
        for e in range(7):w[pm[e]]=int(B[e][i])^pl[e]
        s=0
        for q in range(7):
            if w[q]:s^=q+1
        if s:w[s-1]^=1
        nb.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    m=bytes(nb[i]*16+nb[i+1] for i in range(0,n,2));print(m,zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big'))
    save('40.1',m[:-4]+f"|{j(pm)}|{''.join(map(str,pl))}".encode())

def stage40_2():
    """Broken Telegraph: Lost Codebook"""
    import zlib
    o=load('40/2/telegraph.json');P=o['partial_lengths'];mis=sorted(k for k in P if P[k] is None);b=o['transmitted_bits'];n=len(b);L=o['lanes'];pos=[i for l in range(L) for i in range(l,n,L)]
    def var(w):
        return [(s,q) for q in o['burst_lengths'] for s in range(w[0],w[1]-q+1)]
    S=[];X=list(b)
    for a in var(o['burst_windows'][0]):
        for d in var(o['burst_windows'][1]):
            t=X[:]
            for s,q in(a,d):
                for i in range(s,s+q):t[i]='1' if t[i]=='0' else '0'
            r=['']*n
            for i,v in zip(pos,t):r[i]=v
            S.append((a,d,''.join(r)))
    print(len(S),n);H=[]
    for pr in set(itertools.permutations(o['erased_length_multiset'])):
        ln={**P,**dict(zip(mis,pr))};c=0;last=None;D={}
        for l,ch in sorted((l,ch) for ch,l in ln.items()):
            if last is not None:c=(c+1)<<(l-last)
            last=l;D[format(c,f'0{l}b')]=ch
        if any(len(x)>8 for x in D):continue
        for a,d,r in S:
            out=[];w=''
            for v in r:
                w+=v
                if w in D:out.append(D[w]);w=''
                elif len(w)>8:break
            if not w and len(out)==o['plaintext_length'] and zlib.crc32(''.join(out).encode())==o['crc32']:H.append(f"{''.join(out)}|{a[0]}:{a[1]},{d[0]}:{d[1]}|{','.join(f'{k}:{v}' for k,v in zip(mis,pr))}")
    print(len(H));save('40.2',H[0])

def stage41():
    """Exponent Ledger / Nonlinear Parity"""
    import random,zlib
    o=load('41/1/observations.json');p=65537;E=[]
    for b,y in o['calibration']:
        x=1;e=0
        while x!=y:x=x*b%p;e+=1
        E.append(e)
    print(E);save('41.1',bytes(pow(c,pow(E[i%8],-1,65536),p)&255 for i,c in enumerate(o['target'])),o)
    random.seed(1);o=load('41/2/logic-samples.json');mon=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
    f=lambda x:[int(all(x>>i&1 for i in m)) for m in mon];S=[(f(x),y) for x,y in o['examples']];G=[f(x) for x in range(256)];P=[0]*256
    for b in range(8):
        best=(-1,)
        for _ in range(150):
            k=solve([r+[y>>b&1] for r,y in random.sample(S,42)],37,2)
            if k is None:continue
            s=sum(sum(a&c for a,c in zip(k,r))%2==(y>>b&1) for r,y in S)
            if s>best[0]:best=(s,k)
        print(best[0],end=' ')
        for x in range(256):P[x]|=(sum(a&c for a,c in zip(best[1],G[x]))%2)<<b
    print(len(S),len(set(P)));I={y:x for x,y in enumerate(P)};m=bytes(I[c] for c in o['ciphertext']);print(m,zlib.crc32(m)==o['crc32'])
    save('41.2',m+b'|'+bytes(P).hex().encode())

def stage42():
    """Single-Pass Itinerary / Signed Road Register"""
    import random
    o=load('42/1/itinerary.json');C=o['costs'];n=15;pre=[0]*n
    for a,b in o['precedence']:pre[b]|=1<<a
    from functools import lru_cache
    import sys;sys.setrecursionlimit(10**5)
    F=(1<<n)-1;INF=10**9
    @lru_cache(None)
    def f(u,m):
        if m==F:return (0,()) if u==14 else (INF,())
        b=(INF,())
        for v in range(n):
            if m>>v&1 or C[u][v] is None or pre[v]&~m or (v==14 and m|1<<14!=F):continue
            c,p=f(v,m|1<<v)
            if c<INF:b=min(b,(c+C[u][v],(v,)+p))
        return b
    c,p=f(0,1);save('42.1',f'{c}|{j((0,)+p)}')
    o=load('42/2/observations.json');E=o['constraints'];V={x for a,b,_ in E for x in(a,b)};random.seed(1);best=(999,)
    for _ in range(3000):
        S=E[:];random.shuffle(S);P={v:(v,0) for v in V}
        def fd(v):
            d=0
            while P[v][0]!=v:d+=P[v][1];v=P[v][0]
            return v,d
        for a,b,w in S:
            (x,s),(y,t)=fd(a),fd(b)   # pos[a]=s+pos[x]; pos[b]-pos[a]=w
            if x!=y:P[y]=(x,s+w-t)
        X={v:fd(v)[1] for v in V};b=sum(X[b]-X[a]!=w for a,b,w in E)
        if b<best[0]:best=(b,X)
    print(best[0],len(E),len(V));X=best[1];save('42.2',','.join(sorted(V,key=X.get)),o)

def stage43():
    """Matching Vault / Alias Notebooks"""
    L=load('43/1/left-register.json')['records'];r=load('43/1/right-register.json');K=r['calibration'];T=[]
    for k in range(5):
        z=[]
        for q in range(5):
            for s in(1,-1):
                t,n=collections.Counter(b[k]-s*a[q] for a,b in K).most_common(1)[0];z.append((n,q,s,t))
        z.sort(reverse=True);print(z[:2]);T.append(z[0][1:])
    R={}
    for x in L:
        v=[s*x['signature'][q]+t for q,s,t in T];h=[(sum(a==b for a,b in zip(v,y['signature'])),y['id']) for y in r['records']];h.sort(reverse=True);R[x['id']]=h[0][1];assert h[0][0]>=4>h[1][0],h[:2]
    print(len(set(R.values())));save('43.1',','.join(f'{k}:{R[k]}' for k in sorted(R)))
    o=load('43/2/observations.json');B=o['locations'];A=next(v for k,v in o.items() if k not in('locations','answer_sha256'));print(len(B),len(A))
    C={a:[b for b,s in B if sum(x!=y for x,y in zip(s,t))==11] for a,t in A};print([len(c) for c in C.values()])
    sol=[]
    def go(D,used):
        if len(sol)>1:return
        if len(D)==len(A):sol.append(dict(D));return
        a=min((a for a in C if a not in D),key=lambda a:sum(b not in used for b in C[a]))
        for b in C[a]:
            if b not in used:D[a]=b;go(D,used|{b});del D[a]
    go({},frozenset());print(len(sol))
    for s in sol:save('43.2',','.join(s[a] for a,_ in A),o)

def stage44_1():
    """Factory Interlock"""
    from functools import lru_cache
    J=load('44/1/job-shop.json')['jobs'];n=len(J);cnt=0
    @lru_cache(None)
    def f(k,jr,mr):
        b=None
        for i in range(n):
            if k[i]<3:
                m,d=J[i][k[i]];t=max(jr[i],mr[m])+d
                v,s=f(k[:i]+(k[i]+1,)+k[i+1:],jr[:i]+(t,)+jr[i+1:],mr[:m]+(t,)+mr[m+1:]);c=(v,(i,)+s)
                if b is None or c<b:b=c
        return b if b else (max(jr),())
    v,s=f((0,)*n,(0,)*n,(0,)*3);print(f.cache_info().currsize);save('44.1',f'{v}|{j(s)}')

def stage44_2():
    """Ivory Mosaic: Missing Runs"""
    save('44.2',nono(load('44/2/damaged-clues.json')))

def stage45_1():
    """Drift Register"""
    o=load('45/1/clock-register.json');G=collections.defaultdict(list)
    for c in o['calibration']:G[c['device']].append((c['reference'],c['raw']))
    K={}
    for d,P in sorted(G.items()):
        z=[]
        for g in o['gain_options']:
            for p in range(o['step_period_bounds'][0],o['step_period_bounds'][1]+1):
                b,n=collections.Counter(r-g*t-t//p for t,r in P).most_common(1)[0];z.append((n,g,b,p))
        z.sort(reverse=True);print(d,len(P),z[:2]);K[d]=z[0][1:]
    E=next(v for k,v in o.items() if isinstance(v,list) and v and isinstance(v[0],dict) and 'id' in v[0]);R=[]
    for e in E:
        g,b,p=K[e['device']];lo,hi=0,10**7
        while lo<hi:
            m=(lo+hi)//2
            if g*m+b+m//p<e['raw']:lo=m+1
            else:hi=m
        assert g*lo+b+lo//p==e['raw'];R.append((lo,e['id']))
    R.sort();print(len(R),len({t for t,_ in R}));save('45.1',j(i for _,i in R)+'|'+';'.join(f'{d}:{j(K[d])}' for d in sorted(K)))

def stage45_2():
    """Relative Datum"""
    import random
    from fractions import Fraction as Fr
    c=load('45/2/relative-control.json');o=load('45/2/beacon-ranges.json');T={'F0':((1,0,0),(1,1,0),(1,2,0))}  # per axis (signed scale, src axis, off)
    ap=lambda t,l:tuple(s*l[a]+b for s,a,b in t);C=collections.Counter
    def fit(P):
        r=[]
        for i in range(3):
            z=[]
            for s in c['scales']:
                for sg in(1,-1):
                    for a in range(3):
                        b,n=C(g[i]-sg*s*l[a] for g,l in P).most_common(1)[0];z.append((n,sg*s,a,b))
            r.append(max(z))
        return min(x[0] for x in r),tuple(x[1:] for x in r)
    while len(T)<5:
        for t in c['ties']:
            for k,u in(('a','b'),('b','a')):
                if t[k] in T and t[u] not in T:
                    P=[(ap(T[t[k]],q[k+'_local']),q[u+'_local']) for q in c['ties'] if (q['a'],q['b'])==(t['a'],t['b'])]
                    n,f=fit(P);print(t[k],t[u],n,f)
                    if n>=10:T[t[u]]=f
    bad=sorted(t['id'] for t in c['ties'] if ap(T[t['a']],t['a_local'])!=ap(T[t['b']],t['b_local']));print(len(bad),len(c['ties']))
    S=[(s['id'],ap(T[s['frame']],s['local']),s['squared_range']) for s in o['stations']];random.seed(1);seen=C();p=2**61-1
    for _ in range(20000):
        q=random.sample(S,4);(_,a,r)=q[0]
        s=solve([[2*(b[i]-a[i]) for i in range(3)]+[r-w+sum(x*x for x in b)-sum(x*x for x in a)] for _,b,w in q[1:]],3,p)
        if not s:continue
        x=tuple(v if v<p//2 else v-p for v in s)
        if max(map(abs,x))<=o['bounds'][1] and x not in seen:seen[x]=sum(sum((u-v)**2 for u,v in zip(x,b))==w for _,b,w in S)
    print(seen.most_common(3),len(S));x=seen.most_common(1)[0][0]
    br=sorted(i for i,b,w in S if sum((u-v)**2 for u,v in zip(x,b))!=w);save('45.2',f'{j(x)}|{j(bad)}|{j(br)}')

def stage46_1():
    """Unglossed Register"""
    import zlib,sys
    o=load('46/1/compound-lexicon.json');L=load('46/1/long-inscription.json');ex=[(e['gloss'],e['encoded']) for e in o['examples']]
    lo,hi=o['minimum_lexeme_length'],o['maximum_lexeme_length'];syms=o['symbols']
    def splits(e):
        n=len(e)
        for a in range(lo,hi+1):
            for b in range(lo,hi+1):
                if lo<=n-a-b<=hi: yield e[:a],e[a:a+b],e[a+b:]
    def prop(D):
        ch=True
        while ch:
            ch=False
            for g,e in ex:
                ok=[t for t in splits(e) if all(D[s] is None or w in D[s] for s,w in zip(g,t)) and all((g[i]==g[k])==(t[i]==t[k]) for i in range(3) for k in range(i))]
                for i,s in enumerate(g):
                    n={t[i] for t in ok}
                    if D[s] is None or n&D[s]!=D[s]: D[s]=n if D[s] is None else n&D[s];ch=True
                    if not D[s]:return None
            for s in syms:
                if D[s] and len(D[s])==1:
                    w=next(iter(D[s]))
                    for t in syms:
                        if t!=s and D[t]:
                            n={x for x in D[t] if not(x.startswith(w) or w.startswith(x))}
                            if n!=D[t]:D[t]=n;ch=True
                            if not n:return None
        return D
    S=[]
    def go(D):
        D=prop(D)
        if D is None or len(S)>20:return
        u=[s for s in syms if D[s] is None or len(D[s])>1]
        if not u:S.append({s:next(iter(D[s])) for s in syms});return
        s=min((s for s in u if D[s]),key=lambda s:len(D[s]))
        for w in sorted(D[s]):go({**D,s:{w}})
    go({s:None for s in syms});print('solutions',len(S))
    for d in S:
        inv={v:k for k,v in d.items()};t=L['encoded'];m='';i=0
        while i<len(t):
            for l in range(lo,hi+1):
                if t[i:i+l] in inv:m+=inv[t[i:i+l]];i+=l;break
            else:break
        ok=len(m)==L['symbol_count'] and zlib.crc32(m.encode())==L['crc32'];print(len(m),ok)
        if ok:save('46.1',m+'|'+j(d[s] for s in syms))

def stage46_2():
    """Trajectory Forge"""
    o=load('46/2/tracks.json');x0,y0=o['anchored_position'];F=[(f['tick'],{tuple(p) for p in f['points']}) for f in o['frames']]
    v,a=o['velocity_bounds'],o['acceleration_bounds'];R=[]
    pos=lambda s,v,a,t:s+v*t+a*t*(t-1)//2
    for vx in range(v[0],v[1]+1):
      for ax in range(a[0],a[1]+1):
        for vy in range(v[0],v[1]+1):
          for ay in range(a[0],a[1]+1):
            n=sum((pos(x0,vx,ax,t),pos(y0,vy,ay,t)) in S for t,S in F)
            if n>3:R.append((n,vx,vy,ax,ay))
    R.sort(reverse=True);print(len(F),R[:4]);n,vx,vy,ax,ay=R[0]
    save('46.2',j([x0,y0,vx,vy,ax,ay])+'|'+';'.join(f'{pos(x0,vx,ax,t)},{pos(y0,vy,ay,t)}' for t,_ in F))

def stage47_1():
    """Glass Orchard: False Plates"""
    import zlib
    c=load('47/1/plate-card.json');rd=lambda f:open('st/47/1/'+f,'rb').read()
    def img(f):
        b=rd(f);w=int.from_bytes(b[18:22],'little',signed=True);h=int.from_bytes(b[22:26],'little',signed=True);off=int.from_bytes(b[10:14],'little');st=(w*3+3)//4*4
        H=abs(h);return [[tuple(b[off+(y if h<0 else H-1-y)*st+3*x:][:3]) for x in range(w)] for y in range(H)]
    fr=[]
    for p in range(4):
        A=img(f'plate-{p}-exposed.bmp');B=img(f'plate-{p}-reference.bmp');H,W=len(B),len(B[0]);fs=[tuple(v) for v in c['fiducial_bgr']]
        P=[[(x,y) for y in range(H) for x in range(W) if B[y][x]==f] for f in fs];k=0
        for o in P[0]:
            for a in P[1]:
                u=(a[0]-o[0],a[1]-o[1])
                if (u[0]!=0)==(u[1]!=0):continue
                for b in P[2]:
                    v=(b[0]-o[0],b[1]-o[1])
                    if u[0]*v[0]+u[1]*v[1] or abs(u[0]+u[1])!=abs(v[0]+v[1]) or (v[0]!=0)==(v[1]!=0):continue
                    k+=1
                    g=[(x,y,o[0]+x*u[0]+y*v[0],o[1]+x*u[1]+y*v[1]) for y in range(1,16) for x in range(1,16)]
                    if not all(0<=X<W and 0<=Y<H for _,_,X,Y in g):continue
                    for q in range(3):
                        s=''.join(str((A[Y][X][(x+2*y+q)%3]^B[Y][X][(x+2*y+q)%3])&1) for x,y,X,Y in g)
                        d=int(s[:208],2).to_bytes(26,'big')
                        if zlib.crc32(d[:22])==int.from_bytes(d[22:],'big'):fr.append((d[0],d[1],d[2:22]));print(p,q,u,v,d)
        print(p,[len(z) for z in P],k)
    for t in itertools.product(*[[f[2] for f in fr if f[0]==i] for i in range(3)]):
        m=b''.join(t)
        if zlib.crc32(m)==c['combined_crc32']:save('47.1',m)

def stage47_2():
    """Projective Alphabet"""
    import random
    o=load('47/2/observations.json');p=257;Q=o['probes'];random.seed(1);best=(0,)
    def f(M,x):
        a,b,c,d=M
        if x==p:return p if c==0 else a*pow(c,-1,p)%p
        n,m=(a*x+b)%p,(c*x+d)%p
        return p if m==0 else n*pow(m,-1,p)%p
    def null(R):
        M=[r[:] for r in R];piv=[];r=0
        for c in range(4):
            q=next((i for i in range(r,len(M)) if M[i][c]%p),None)
            if q is None:continue
            M[r],M[q]=M[q],M[r];i=pow(M[r][c],-1,p);M[r]=[v*i%p for v in M[r]]
            for k in range(len(M)):
                if k!=r:M[k]=[(x-M[k][c]*y)%p for x,y in zip(M[k],M[r])]
            piv.append(c);r+=1
            if r==len(M):break
        fr=[c for c in range(4) if c not in piv]
        if len(fr)!=1:return
        v=[0]*4;v[fr[0]]=1
        for i,c in enumerate(piv):v[c]=-M[i][fr[0]]%p
        return v
    def row(x,y):
        if x==p and y==p:return [0,0,1,0]
        if x==p:return [1,0,-y,0]
        if y==p:return [0,0,x,1]
        return [x,1,-x*y,-y]
    for _ in range(5000):
        M=null([row(*q) for q in random.sample(Q,3)])
        if M and (M[0]*M[3]-M[1]*M[2])%p:
            n=sum(f(M,x)==y for x,y in Q)
            if n>best[0]:best=(n,M)
    print(best,len(Q));a,b,c,d=best[1]
    for M in ((d,-b,-c,a),(a,b,c,d)):
        m=[f(M,t) for t in o['target']]
        if max(m)<128:
            m=bytes(m);print(m,hashlib.sha256(m).hexdigest()==o['answer_sha256'])
            if hashlib.sha256(m).hexdigest()==o['answer_sha256']:save('47.2',m,o)

def stage48_1():
    """Mutual Preference"""
    o=load('48/1/preferences.json');L=[{v:i for i,v in enumerate(r)} for r in o['left_preferences']];R=[{v:i for i,v in enumerate(r)} for r in o['right_preferences']]
    b=[]
    for p in itertools.permutations(range(9)):
        q=[0]*9
        for i,x in enumerate(p):q[x]=i
        if all(R[w][q[w]]<R[w][i] for i in range(9) for w in o['left_preferences'][i][:L[i][p[i]]]):b.append((sum(o['costs'][i][p[i]] for i in range(9)),p))
    b.sort();print(len(b),b[:2]);save('48.1',f'{b[0][0]}|{j(b[0][1])}')

def stage48_2():
    """Violet Transit: Curfew Network"""
    save('48.2',route(load('48/2/network.json')))

def stage49_1():
    """Redundant Delta Log"""
    import zlib
    o=load('49/1/observations.json');out=b''
    for s in sorted({r[0] for r in o['rows']}):
        R=[r for r in o['rows'] if r[0]==s];_,k,pv,_,crc=R[0];f=set()
        for c in itertools.product(*[[v for v,_ in collections.Counter(z).most_common()] for z in zip(*[r[3] for r in R])]):
            if min(1,1) and any(sum(a!=b for a,b in zip(c,r[3]))>2 for r in R):continue
            p=pv;m=[]
            for b in c:p=b^p^k;m.append(p)
            if zlib.crc32(bytes(m))==crc:f.add(bytes(m))
        print(s,f);out+=f.pop()
    save('49.1',out,o)

def stage49_2():
    """Mosaic of Salt: Damaged Tesserae"""
    import glob,os,sys,numpy as np
    c=load('49/2/mural-card.json');n=c['size'];T={}
    for f in glob.glob('st/49/2/*.ppm'):
        b=open(f,'rb').read();h=b.split(b'\n',3);w,ht=map(int,h[1].split());T[os.path.basename(f)[:-4]]=np.frombuffer(h[3],np.uint8).reshape(ht,w,3).astype(int)
    E={}
    for t,a in T.items():
        s=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]  # top,right,bottom,left clockwise
        for k in range(4):E[t,k]=[s[(i-k)%4] for i in range(4)]   # rotated clockwise k: new top = old left
    dark={(q,i):bool((E[q][i]<=6).all()) for q in E for i in range(4)}
    P=list(E);fit=lambda a,i,b,l:(not dark[a,i]) and (not dark[b,l]) and abs(E[a][i]-E[b][l][::-1]).sum()<=c['threshold']
    R={a:{b for b in P if b[0]!=a[0] and fit(a,1,b,3)} for a in P};D={a:{b for b in P if b[0]!=a[0] and fit(a,2,b,0)} for a in P}
    print(sum(map(len,R.values()))/len(P))
    def okd(q,r,cc):return dark[q,0]==(r==0) and dark[q,2]==(r==n-1) and dark[q,3]==(cc==0) and dark[q,1]==(cc==n-1)
    sol=[];sys.setrecursionlimit(5000);cnt=0
    def go(i,pl,us):
        nonlocal cnt;cnt+=1
        if i==n*n:sol.append(pl[:]);return
        r,cc=divmod(i,n)
        C=P if i==0 else (R[pl[-1]] if cc else D[pl[i-n]])
        for q in C:
            if q[0] in us or not okd(q,r,cc) or (i==0 and q[0]!=c['anchor']) or (cc and r and q not in D[pl[i-n]]):continue
            pl.append(q);us.add(q[0]);go(i+1,pl,us);pl.pop();us.discard(q[0])
            if len(sol)>1:return
    go(0,[],set());print(cnt,len(sol))
    save('49.2',','.join(f'{t}:{k}' for t,k in sol[0]))

def stage50_1():
    """Quiet Carrier: Overlapping Frames"""
    import numpy as np,zlib
    c=load('50/1/receiver.json');x=np.fromfile('st/50/1/capture.i16','<i2').astype(float);pl=np.fromfile('st/50/1/pilot.i16','<i2')
    runs=[len(list(g)) for _,g in itertools.groupby(np.sign(pl))];b=collections.Counter(runs).most_common(1)[0][0];ex=[i+1 for i,r in enumerate(runs) if r==b+1];P=ex[0];print(b,ex,len(x))
    nb=len(c['sync'])+c['payload_bytes']*14;nc=nb*31;e=np.cumsum([0]+[b+((i+1)%P==0) for i in range(nc)]);print(nb,e[-1])
    cu=np.r_[0,np.cumsum(x)];sy=np.array([1 if s=='1' else -1 for s in c['sync']]);R=[]
    for s in range(c['start_interval'][0],c['start_interval'][1]+1):
        if s+e[-1]>len(x):break
        ch=np.diff(cu[s+e]).reshape(nb,31)
        for k,code in enumerate(c['chip_candidates']):
            d=ch@np.array(code);R.append((abs(d).sum(),s,k,d))
    R.sort(key=lambda r:-r[0]);print([(r[:3]) for r in R[:8]])
    for r in R[:40]:
        d=r[3];g=np.sign(d[:16]@sy);bits=(d*g>0).astype(int);h=(bits[:16]!=(sy>0)).sum();cw=bits[16:].reshape(7,-1).T;nib=[]
        for w in cw:
            w=list(w);z=0
            for i in range(7):
                if w[i]:z^=i+1
            if z:w[z-1]^=1
            nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
        B=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib),2));ok=zlib.crc32(B[:32])==int.from_bytes(B[32:],'big')
        if ok:print(r[:3],h);save('50.1',B[:32]);break
    else:print('none')

def stage50_2():
    """Exponent Ledger"""
    o=load('50/2/observations.json');p=o['p'];K=[]
    for b,v in o['calibration']:
        x=1
        for e in range(p-1):
            if x==v:break
            x=x*b%p
        K.append(e)
    print(K);save('50.2',bytes(pow(c,pow(K[i%8],-1,p-1),p)%256 for i,c in enumerate(o['target'])),o)

def stage51_1():
    """Textile Codec"""
    import glob,zlib,struct
    c=load('51/1/codec-calibration.json');A=load('51/1/archive-card.json');T=[0]*len(c['possible_characters'])
    for w in c['witnesses']:T[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
    print(sorted(T)==c['possible_characters']);B=collections.defaultdict(set);nf=0
    for f in glob.glob('st/51/1/*.dat'):
        b=open(f,'rb').read();cr,sz,tag=struct.unpack('>IHB',b[:7]);r=b[7:];m=T[:];o=bytearray();nf+=1
        if len(r)%2 or any(r[i]==0 or r[i+1]>=len(T) for i in range(0,len(r),2)):continue
        for i in range(0,len(r),2):
            for _ in range(r[i]):x=m.pop(r[i+1]);m.insert(0,x);o.append(x)
        if len(o)!=sz:continue
        n=sz;P=sorted(range(n),key=lambda i:o[i])
        for s in range(n):
            q=[];i=s
            for _ in range(n):i=P[i];q.append(o[i])
            q=bytes(q)
            if zlib.crc32(q)==cr:B[tag].add((cr,q));break
    print(nf,sum(map(len,B.values())));H=[]
    def go(i,tag,acc,last):
        if i==A['parts']:
            for full in (b''.join(acc),b''.join(x[3:] for x in acc)):
                if last==A['terminal_crc32'] and hashlib.sha256(full).hexdigest()==A['archive_sha256']:H.append(acc);print('sha ok');break
            return
        for cr,p in B[tag]:
            if p[:3]==b'%02d|'%i:go(i+1,cr&255,acc+[p],cr)
    go(0,0,[],0);print(len(H));save('51.1',b''.join(x[3:] for x in H[0]))

def stage51_2():
    """Carved Record Trail"""
    import base64,zlib
    o=load('51/2/observations.json');b=base64.b64decode(o['image']);R={};i=-1
    while (i:=b.find(bytes.fromhex('9d5352'),i+1))>=0:
        h=b[i+3:];L=h[22] if len(h)>22 else 999
        r=h[:23+L];d=h[23+L:39+L];c=h[39+L:43+L]
        if len(c)==4 and hashlib.sha256(r).digest()[:16]==d and zlib.crc32(h[:39+L])==int.from_bytes(c,'big'):R[d.hex()]=(int.from_bytes(r[:2],'big'),r[6:22].hex(),r[23:])
    print(len(R));t=o['terminal'];O=[]
    while t!='0'*32:
        s,t,p=R[t];O.append((s,p))
    O.reverse();print(O);save('51.2',b''.join(p for _,p in O),o)

def stage52_1():
    """Directory Rollback"""
    o=load('52/1/observations.json');D={k:bytes.fromhex(v) for k,v in o['initial'].items()};C={}
    print(collections.Counter(t[1] for t in o['journal']),[t for t in o['journal'] if len(t)!=5 or t[1]!='xor'][:50])
    for t in sorted(o['journal']):
        k=t[1]
        if k=='checkpoint':C[t[2]]=dict(D)
        elif k=='rollback':D=dict(C[t[2]])
        elif k=='rename':D[t[3]]=D.pop(t[2])
        elif k=='xor':
            b=bytearray(D[t[2]])
            for i,x in enumerate(bytes.fromhex(t[4])):b[t[3]+i]^=x
            D[t[2]]=bytes(b)
        else:print('?',t)
    print(sorted(D));save('52.1',D[o['target']].hex(),o)

def stage52_2():
    """Anonymous Scans"""
    o=load('52/2/clouds.json');G=[tuple(p) for p in o['global']];GS=set(G);out=[]
    for s in sorted(o['scans'],key=lambda s:s['id']):
        H=[]
        for ax in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                Q=[tuple(sg[i]*p[ax[i]] for i in range(3)) for p in s['points']]
                t,n=collections.Counter((g[0]-q[0],g[1]-q[1],g[2]-q[2]) for g in G for q in Q).most_common(1)[0];H.append((n,ax+sg+t))
        H.sort(reverse=True);print(s['id'],H[0],H[1][0]);out.append(s['id']+':'+j(H[0][1]))
    save('52.2',';'.join(out))

def stage53_1():
    """Archive of Echoes: Broken Directory"""
    import glob,zlib,struct
    A=load('53/1/directory-card.json');n=A['blocks'];B=set();N=0
    for f in glob.glob('st/53/1/*.bin'):
        b=open(f,'rb').read();N+=1
        for rev in 'AB':
            if rev=='A':t,o,l,c=struct.unpack('<BBHI',b[:8])
            else:c,o,t,l=struct.unpack('>IBBH',b[:8])
            if l!=len(b)-8 or l%2:continue
            r=bytes(x^((t^(o*29))&255) for x in b[8:]);out=bytearray();ok=True;p=0
            for i in range(0,l,2):
                k,v=(r[i],r[i+1]) if rev=='A' else (r[i+1],r[i])
                if not k:ok=False;break
                for _ in range(k):p^=v;out.append(p)
            if ok and zlib.crc32(out)==c:B.add((o,t,c,bytes(out)))
    print(N,len(B));lay=[None]*n;alive={A['terminal_crc32']}
    for i in range(n-1,-1,-1):
        lay[i]=[b for b in B if b[0]==i%8 and ((b[2]==A['terminal_crc32']) if i==n-1 else (b[2]&255 in tags))]
        tags={b[1] for b in lay[i]}
    print([len(l) for l in lay]);cnt=0;H=[]
    def go(i,tag,h,acc):
        nonlocal cnt
        if i==n:
            cnt+=1
            if h.hexdigest()==A['archive_sha256']:H.append(acc)
            return
        for b in lay[i]:
            if b[1]==tag:g=h.copy();g.update(b[3]);go(i+1,b[2]&255,g,acc+b[3])
            if H:return
    go(0,0,hashlib.sha256(),b'');print(cnt,len(H));save('53.1',H[0])

def stage53_2():
    """Residue Mirror"""
    o=load('53/2/observations.json');S=[(0)];M=1;C=[]
    for p,s,q,a,b,t2,t3 in o['rows']:
        C.append((p,[v for v in range(p) if (v*v-s*v+q)%p==0 and (a*v*v+b*v)%p==t2 and (v**3+3*v+5)%p==t3]))
    print([len(c) for _,c in C])
    for p,c in C:
        i=pow(M,-1,p);S=[x+M*((v-x)*i%p) for x in S for v in c];M*=p
    S=[x for x in S if x<2**105];print(len(S));save('53.2',str(S[0]),o)

def stage54_1():
    """Projection Calc"""
    from ortools.sat.python import cp_model
    o=load('54/1/projection.json');w,h=o['width'],o['height'];M=o['measurements'];prev=[]
    for run in range(2):
        m=cp_model.CpModel();x=[m.NewIntVar(0,o['max_cell'],f'x{i}') for i in range(w*h)];b=[m.NewBoolVar(f'b{i}') for i in range(len(M))]
        for r in range(h):m.Add(sum(x[r*w:r*w+w])==o['row_totals'][r])
        for c in range(w):m.Add(sum(x[c::w])==o['column_totals'][c])
        for q,k in zip(M,b):m.Add(sum(a*v for a,v in zip(q['mask'],x) if a)==q['reading']).OnlyEnforceIf(k.Not())
        m.Add(sum(b)<=o['faults'])
        if prev:
            d=[]
            for v,p in zip(x,prev):
                t=m.NewBoolVar('');m.Add(v!=p).OnlyEnforceIf(t);d.append(t)
            m.AddBoolOr(d)
        s=cp_model.CpSolver();s.parameters.max_time_in_seconds=50;s.parameters.num_workers=6;st=s.Solve(m);print(run,s.StatusName(st))
        if st not in(2,4):break
        prev=[s.Value(v) for v in x];bad=sorted(q['id'] for q in M if sum(a*v for a,v in zip(q['mask'],prev))!=q['reading']);print(prev,bad)
        if run==0:save('54.1',''.join(map(str,prev))+'|'+j(bad))

def stage54_2():
    """Blackout Timetable"""
    o=load('54/2/gate-experiments.json');S={}
    for g in o['gates']:
        z=sorted((sum((((t-a)%p)<s)!=bool(v) for t,v in g['observations']),p,a,s) for p in range(o['period_range'][0],o['period_range'][1]+1) for a in range(p) for s in range(1,p))
        print(g['gate'],z[:2]);S[g['gate']]=z[0][1:]
    save('54.2',';'.join(f'{k}:{j(S[k])}' for k in sorted(S))+'|'+route(load('54/2/network.json'),S))
