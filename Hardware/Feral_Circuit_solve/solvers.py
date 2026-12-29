import subprocess,random,itertools,hashlib,zlib
from lib import H
SOLVERS={}
def solver(name):
    def f(g): SOLVERS[name]=g;return g
    return f
def run(exe,text):
    return subprocess.run([H+'/'+exe],input=text,capture_output=True,text=True,check=True).stdout.strip()

@solver('Coupled Placement')
def placement(d):
    x=d['placement.json'];n=len(x['distance'])
    m=lambda M:' '.join(str(-1 if v is None else v) for r in M for v in r)
    ans,cnt=run('qap.exe',f"{n} {m(x['distance'])} {m(x['placement'])} {m(x['interaction'])}").split()
    assert cnt=='1',cnt
    return ans

def gauss(A,b,p):
    n=len(A[0]);M=[r+[v] for r,v in zip(A,b)];row=0
    for c in range(n):
        piv=next((r for r in range(row,len(M)) if M[r][c]%p),None)
        if piv is None:return None
        M[row],M[piv]=M[piv],M[row];inv=pow(M[row][c],-1,p);M[row]=[v*inv%p for v in M[row]]
        for r in range(len(M)):
            if r!=row and M[r][c]:
                f=M[r][c];M[r]=[(u-f*v)%p for u,v in zip(M[r],M[row])]
        row+=1
    return [M[i][n] for i in range(n)]

@solver('Frozen Recurrence')
def recurrence(d):
    x=d['recurrence.json'];p=x['modulus'];k=x['order'];T=x['traces']
    def ext(seed,c,m):
        s=list(seed)
        for _ in range(m): s.append(sum(a*b for a,b in zip(c,s[::-1][:k]))%p)
        return s
    eq=[(t[:k][::-1],t[k]) for t in T]
    rng=random.Random(1)
    for it in range(20000):
        S=rng.sample(eq,k)
        c=gauss([list(a) for a,b in S],[b for a,b in S],p)
        if c is None:continue
        if sum(sum(u*v for u,v in zip(c,a))%p==b for a,b in eq)<len(eq)*0.6:continue
        if all(sum(u!=v for u,v in zip(ext(t[:k],c,len(t)-k),t))==1 for t in T):
            fc=ext(x['terminal_seed'],c,x['forecast_count'])[k:]
            return ','.join(map(str,c))+'|'+','.join(map(str,fc))
    raise ValueError('no recurrence')

import base64,collections
@solver('Packed Oracle')
def packed(d):
    fx=d['assembler-fixtures.json']['fixtures']
    order=[];masks=[]
    for i in range(3):
        cnt=collections.Counter()
        for f in fx:
            for j in range(3): cnt[(j,int(f['packed'][2*i:2*i+2],16)^f['logical'][j])]+=1
        (j,m),c=cnt.most_common(1)[0];assert c>=len(fx)-4,c
        order.append(j);masks.append(m)
    assert sorted(order)==[0,1,2]
    def unpack(b):
        out=[]
        for k in range(0,len(b),3):
            l=[0]*3
            for i in range(3): l[order[i]]=b[k+i]^masks[i]
            out.append(tuple(l))
        return out
    T=d['compound-traces.json'];n=T['registers']
    tr=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in T['traces']]
    prog=unpack(base64.b64decode(d['program.bin']['base64']))
    ops=sorted({o for _,c,_ in tr for o,a,b in c}|{o for o,a,b in prog}|{f['logical'][0] for f in fx})
    assert len(ops)==7,ops
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def step(r,nm,a,b):
        if nm=='XOR': r[a]^=b
        elif nm=='ADD': r[a]=(r[a]+b)&255
        elif nm=='ROL': s=b%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif nm=='SWAP': r[a],r[b%n]=r[b%n],r[a]
        elif nm=='MIX': r[a]=(r[a]+r[b%n])&255
        elif nm=='MUL': r[a]=(r[a]*(b|1))&255
        else: r[a]^=r[b%n]
    sols=[]
    for perm in itertools.permutations(names):
        m=dict(zip(ops,perm))
        cand=[set(range(n)) for _ in range(n)]
        for bef,code,exp in tr:
            r=list(bef)
            for o,a,b in code: step(r,m[o],a%n,b)
            for i in range(n):
                cand[i]={j for j in cand[i] if r[j]==exp[i]}
            if not all(cand):break
        else:
            res=[]
            def bt(i,used):
                if len(res)>1:return
                if i==n:res.append(list(used));return
                for j in cand[i]:
                    if j not in used: bt(i+1,used+[j])
            bt(0,[])
            for e in res:sols.append((m,e))
    assert len(sols)==1,len(sols)
    m,exp=sols[0]
    out=bytes.fromhex(d['terminal.json']['exported']);r=[0]*n
    for i,j in enumerate(exp): r[j]=out[i]
    for o,a,b in prog[::-1]:
        nm=m[o];a%=n
        if nm=='ADD': r[a]=(r[a]-b)&255
        elif nm=='ROL': step(r,'ROL',a,(8-b%8)%8)
        elif nm=='MIX': assert a!=b%n; r[a]=(r[a]-r[b%n])&255
        elif nm=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
        else:
            if nm=='XORMIX': assert a!=b%n
            step(r,nm,a,b)
    c=lambda v:','.join(map(str,v))
    return '|'.join([bytes(r).hex(),c(order),c(masks),c(exp),','.join(f'{o}:{m[o]}' for o in ops)])

@solver('Halfword Machine')
def halfword(d):
    x=d['observations.json'];prog=x['program']
    ops=sorted({c[0] for _,code,_ in x['probes'] for c in code}|{c[0] for c in prog});assert len(ops)==7,ops
    M=65535
    def step(r,nm,a,b):
        n=len(r)
        if nm=='XOR': r[a]^=b&M
        elif nm=='ADD': r[a]=(r[a]+b)&M
        elif nm=='ROT': s=b%16;r[a]=((r[a]<<s)|(r[a]>>(16-s)))&M
        elif nm=='SWAP': r[a],r[b%n]=r[b%n],r[a]
        elif nm=='MIX': r[a]=(r[a]+r[b%n])&M
        elif nm=='MUL': r[a]=(r[a]*(2*b+1))&M
        else: r[a]^=r[b%n]&0xfff0
    sols=[]
    for perm in itertools.permutations(['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']):
        m=dict(zip(ops,perm))
        for bef,code,aft in x['probes']:
            r=list(bef)
            for o,a,b in code: step(r,m[o],a%len(r),b)
            if r!=aft:break
        else: sols.append(m)
    assert sols,'none'
    res=set()
    for m in sols:
        r=list(x['terminal']);n=len(r)
        for o,a,b in prog[::-1]:
            nm=m[o];a%=n
            if nm=='ADD': r[a]=(r[a]-b)&M
            elif nm=='ROT': step(r,nm,a,(16-b%16)%16)
            elif nm=='MIX': assert a!=b%n; r[a]=(r[a]-r[b%n])&M
            elif nm=='MUL': r[a]=(r[a]*pow(2*b+1,-1,65536))&M
            else:
                if nm=='ANDXOR': assert a!=b%n
                step(r,nm,a,b)
        res.add(','.join(map(str,r)))
    good=[s for s in res if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']]
    assert len(good)==1,(len(sols),res)
    return good[0]

@solver('Predicate Machine')
def predicate(d):
    x=d['observations.json'];prog=x['program']
    ops=sorted({c[0] for _,code,_ in x['probes'] for c in code}|{c[0] for c in prog});assert len(ops)==4,ops
    def run_(r,m,code,inv=False):
        for o,a,b,c in (code[::-1] if inv else code):
            if r[b]%m[o]<r[c]%m[o]: r[a]=(r[a]-r[b] if inv else r[a]+r[b])&255
            else: r[a]^=r[c]
        return r
    res=set()
    for p in itertools.permutations([3,5,7,11]):
        m=dict(zip(ops,p))
        if all(run_(list(b),m,c)==a for b,c,a in x['probes']):
            res.add(bytes(run_(list(x['terminal']),m,prog,True)).hex())
    good=[s for s in res if 'answer_sha256' not in x or hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']]
    assert len(good)==1,res
    return good[0]

import numpy as np
@solver('Quadrature Watermark')
def quad(d):
    x=d['observations.json'];N=x['block_samples'];bins=x['bins'];al=x['alphabet']
    E=np.exp(-2j*np.pi*np.outer(bins,np.arange(N))/N)
    sets=[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
    def blocks(s):
        out=[]
        for k in range(0,len(s),N):
            v=np.abs(E@np.array(s[k:k+N],float));o=np.argsort(v)[::-1]
            out.append((tuple(sorted(o[:2].tolist())) if v[o[1]]>0.45*v[o[0]] else (int(o[0]),), v[o]/v[o[0]]))
        return out
    pil=[a for a,_ in blocks(x['pilot'])];assert len(set(pil))==32,len(set(pil))
    m=dict(zip(pil,al))
    s=''.join(m[a] for a,_ in blocks(x['target']))
    h=hashlib.sha256(s.encode()).hexdigest();assert h==x['answer_sha256'],s
    return s

@solver('Interference Spectrum')
def spectrum(d):
    x=d['spectrum-graph.json'];C=x['costs'];n=len(C);k=len(C[0])
    adj=[set() for _ in range(n)]
    for u,v in x['edges']:adj[u].add(v);adj[v].add(u)
    rest=[0]*(n+1)
    for i in range(n-1,-1,-1):rest[i]=rest[i+1]+min(C[i])
    best=[10**9,None];col=[None]*n
    def go(i,c,dom):
        if i==n:
            if c<best[0]:best[0]=c;best[1]=col[:]
            return
        lb=c
        for j in range(i,n):
            if not dom[j]:return
            lb+=min(C[j][q] for q in dom[j])
        if lb>=best[0]:return
        for q in sorted(dom[i]):
            col[i]=q
            nd=dom[:]
            for j in adj[i]:
                if j>i:nd[j]=nd[j]-{q}
            go(i+1,c+C[i][q],nd)
    go(0,0,[set(range(k)) for _ in range(n)])
    return f"{best[0]}|{''.join(map(str,best[1]))}"

@solver('Factory Interlock')
def jobshop(d):
    x=d['job-shop.json'];J=x['jobs'];n=len(J);M=x['machines']
    total=sum(map(len,J));best=[10**9,None];seen={}
    def go(idx,jr,mr,seq,mk):
        lb=mk
        for j in range(n):lb=max(lb,jr[j]+sum(t for m,t in J[j][idx[j]:]))
        load=list(mr)
        for j in range(n):
            for m,t in J[j][idx[j]:]:load[m]+=t
        lb=max(lb,*load)
        if lb>=best[0]:return
        if len(seq)==total:best[0]=mk;best[1]=seq[:];return
        key=(tuple(idx),tuple(jr),tuple(mr),mk)
        if key in seen and seen[key]<=best[0]:return
        seen[key]=best[0]
        for j in range(n):
            if idx[j]<len(J[j]):
                m,t=J[j][idx[j]];e=max(jr[j],mr[m])+t
                a,b,c=idx[:],jr[:],mr[:];a[j]+=1;b[j]=e;c[m]=e
                seq.append(j);go(a,b,c,seq,max(mk,e));seq.pop()
    go([0]*n,[0]*n,[0]*M,[],0)
    return f"{best[0]}|{','.join(map(str,best[1]))}"

@solver('Fragmented Seating')
def seating(d):
    x=d['seating.json'];names=x['names'];n=len(names)
    by={m:[] for m in names}
    for c in x['constraints']:by[c['a']].append(c);by[c['b']].append(c)
    order=sorted(names,key=lambda m:-len(by[m]));pos={};sols=[]
    def ok(c):
        if c['a'] not in pos or c['b'] not in pos:return True
        a,b,v=pos[c['a']],pos[c['b']],c['value'];k=c['kind']
        if k=='distance':return abs(a-b)==v
        if k=='before':return a<b
        if k=='parity':return abs(a-b)%2==v
        if k=='gap':return abs(a-b)>=v
        raise ValueError(k)
    def go(i):
        if len(sols)>1:return
        if i==n:sols.append(','.join(sorted(pos,key=pos.get)));return
        m=order[i]
        for p in range(n):
            if p in pos.values():continue
            pos[m]=p
            if all(map(ok,by[m])):go(i+1)
            del pos[m]
    go(0);assert len(sols)==1,sols
    return sols[0]

@solver('Eight-Lane Stegogram')
def stego(d):
    x=d['observations.json'];P=x['probes'];N=len(P);mp=[]
    for lb in range(8):
        sc=[]
        for pb in range(8):
            diff=sum(((l>>lb)^(p>>pb))&1 for l,p in P);sc.append((min(diff,N-diff),pb,int(diff>N/2)))
        mp.append(min(sc)[1:])
    nib=[]
    for c in x['channel']:
        v=sum((((c>>pb)&1)^inv)<<lb for lb,(pb,inv) in enumerate(mp))&127
        bits=[(v>>i)&1 for i in range(7)];s=0
        for i in range(7):
            if bits[i]:s^=i+1
        if s:bits[s-1]^=1
        nib.append(bits[2]<<3|bits[4]<<2|bits[5]<<1|bits[6])
    out=bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib),2)).decode()
    assert hashlib.sha256(out.encode()).hexdigest()==x['answer_sha256'],out
    return out

def postfix_eval(e,m):
    st=[]
    for t in e:
        if isinstance(t,str):
            b=st.pop();a=st.pop();n=m[t]
            if n=='ADD':v=a+b
            elif n=='SUB':v=a-b
            elif n=='MUL':v=a*b
            elif n=='XOR':v=a^b
            elif n=='ROL':s=b%8;v=(a<<s)|(a>>(8-s))
            else:v=3*a+5*b
            st.append(v&255)
        else:st.append(t)
    assert len(st)==1
    return st[0]

@solver('Postfix Scriptorium')
def postfix(d):
    x=d['experiments.json'];ops=x['operators']
    main=next(v for k,v in x.items() if k not in('operators','faults','calibration','answer_sha256'))
    res={}
    for p in itertools.permutations(['ADD','SUB','MUL','XOR','ROL','MIX']):
        m=dict(zip(ops,p))
        if sum(postfix_eval(c['expression'],m)!=c['result'] for c in x['calibration'])==x['faults']:
            msg=bytes(postfix_eval(e['expression'] if isinstance(e,dict) else e,m) for e in main)
            if all(32<=c<127 for c in msg):
                s=msg.decode()+'|'+','.join(f'{o}:{m[o]}' for o in sorted(ops));res[s]=1
    res=list(res)
    if 'answer_sha256' in x:res=[s for s in res if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']]
    assert len(res)==1,res
    return res[0]

@solver('Rational Refraction')
def rational(d):
    x=d['fractional.json'];p=x['prime'];dn=x['numerator_degree'];dd=x['denominator_degree'];R=x['rows'];f=x['faults']
    ev=lambda c,v:sum(a*pow(v,i,p) for i,a in enumerate(c))%p
    eq=[([pow(v,i,p) for i in range(dn+1)]+[(-y*pow(v,i,p))%p for i in range(dd)],y*pow(v,dd,p)%p) for v,y in R]
    rng=random.Random(2)
    for it in range(20000):
        S=rng.sample(eq,dn+dd+1)
        c=gauss([list(a) for a,b in S],[b for a,b in S],p)
        if c is None:continue
        N=c[:dn+1];D=c[dn+1:]+[1]
        bad=[v for v,y in R if ev(D,v)==0 or ev(N,v)!=y*ev(D,v)%p]
        if len(bad)==f:
            j=lambda a:','.join(map(str,a))
            return '|'.join([j(N),j(D),j(sorted(bad))])
    raise ValueError('none')

@solver('Split Codeword')
def split(d):
    x=d['observations.json'];p=x['p'];R=x['observations'];deg=9
    eq=[([pow(v,i,p) for i in range(deg)],(y-pow(v,deg,p))%p) for v,y in R]
    rng=random.Random(3)
    for it in range(20000):
        S=rng.sample(eq,deg)
        c=gauss([list(a) for a,b in S],[b for a,b in S],p)
        if c is None:continue
        if sum(sum(u*w for u,w in zip(c,a))%p==b for a,b in eq)!=len(R)-5:continue
        roots=[v for v in range(p) if (sum(u*pow(v,i,p) for i,u in enumerate(c))+pow(v,deg,p))%p==0]
        s=','.join(map(str,roots))
        if len(roots)==deg and hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
    raise ValueError('none')

def det3(M,p):
    a,b,c=M
    return (a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0]))%p

@solver('Projective Alphabet')
def projective(d):
    x=d['observations.json'];p=x['p'];P=x['probes']
    h=lambda v:(1,0) if v==p else (v,1)
    def f(c,v):
        X,Z=h(v);a,b,cc,dd=c;n=(a*X+b*Z)%p;m=(cc*X+dd*Z)%p
        return n*pow(m,-1,p)%p if m else p
    rows=[]
    for u,v in P:
        X,Z=h(u);Y,W=h(v);rows.append([X*W%p,Z*W%p,-X*Y%p,-Z*Y%p])
    rng=random.Random(4)
    for it in range(20000):
        S=rng.sample(rows,3)
        c=[(-1)**k*det3([r[:k]+r[k+1:] for r in S],p)%p for k in range(4)]
        if (c[0]*c[3]-c[1]*c[2])%p==0:continue
        if sum(f(c,u)==v for u,v in P)!=len(P)-9:continue
        t=[f((c[3],-c[1]%p,-c[2]%p,c[0]),v) for v in x['target']]
        for tt in [t]:
            if all(v<256 for v in tt):
                s=bytes(tt).decode('latin1')
                if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
        raise ValueError(t)
    raise ValueError('none')

from fractions import Fraction
@solver('Fractional Press')
def press(d):
    x=d['press.json'];al=x['alphabet'];w=x['weights'];W=sum(w)
    v=Fraction(int(x['tag_hex'],16),1<<x['denominator_power']);out=''
    for _ in range(x['length']):
        t=v*W;c=0
        for ch,wi in zip(al,w):
            if t<c+wi:break
            c+=wi
        out+=ch;v=(t-c)/wi
    assert zlib.crc32(out.encode())==x['crc32'],out
    return out

@solver('Threefold Budget')
def budget(d):
    x=d['budgets.json'];it=sorted(x['items'],key=lambda i:i['id']);B=x['budgets'];n=len(it)
    suf=[0]*(n+1)
    for i in range(n-1,-1,-1):suf[i]=suf[i+1]+it[i]['value']
    k=len(B)
    # fractional bound per single dimension
    order=[sorted(range(n),key=lambda j:-it[j]['value']/(it[j]['costs'][q]+1e-9)) for q in range(k)]
    best=[-1,None];sel=[]
    def bound(i,rem):
        b=suf[i]
        for q in range(k):
            r=rem[q];t=0
            for j in order[q]:
                if j<i:continue
                c=it[j]['costs'][q]
                if c<=r:r-=c;t+=it[j]['value']
                else:t+=it[j]['value']*r/c;break
            b=min(b,t)
        return b
    def go(i,v,rem):
        if i==n:
            if v>best[0]:best[0]=v;best[1]=sel[:]
            return
        if v+bound(i,rem)<=best[0]:return
        nr=[r-c for r,c in zip(rem,it[i]['costs'])]
        if min(nr)>=0:
            sel.append(it[i]['id']);go(i+1,v+it[i]['value'],nr);sel.pop()
        go(i+1,v,rem)
    go(0,0,B)
    return f"{best[0]}|{','.join(best[1])}"

def ppm(b):
    d=base64.b64decode(b);parts=d.split(b'\n',3);assert parts[0]==b'P6'
    w,h=map(int,parts[1].split())
    return np.frombuffer(parts[3],np.uint8).reshape(h,w,3).astype(int)

@solver('Mosaic of Salt: Damaged Tesserae')
def mosaic(d):
    card=d['mural-card.json'];n=card['size'];th=card['threshold']
    T={k.split('/')[1][:-4]:ppm(v['base64']) for k,v in d.items() if k.endswith('.ppm')}
    ids=sorted(T);N=len(ids);assert N==n*n
    E=np.zeros((N,4,22,3),int)
    for i,k in enumerate(ids):
        a=T[k]
        E[i]=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
    dark=E.reshape(N,4,-1).max(2)<=6
    flat=E.reshape(N*4,22,3)
    ok=np.stack([np.abs(e[None]-flat[:,::-1]).sum((1,2))<=th for e in flat])
    edge=lambda t,k,s:t*4+(s-k)%4
    cells=[(r,c) for r in range(n) for c in range(n)]
    fit={}
    for r,c in cells:
        need=[r==0,c==n-1,r==n-1,c==0]
        fit[r,c]={(t,k) for t in range(N) for k in range(4) if all(bool(dark[t][(s-k)%4])==need[s] for s in range(4))}
    a=ids.index(card['anchor'])
    fit[0,0]={x for x in fit[0,0] if x[0]==a}
    for p in cells[1:]:fit[p]={x for x in fit[p] if x[0]!=a}
    nb=[(-1,0),(0,1),(1,0),(0,-1)]
    sols=[];place={}
    compat={}
    def comp(t,k,s):
        key=(t,k,s)
        if key not in compat:
            e=edge(t,k,s);o=(s+2)%4
            compat[key]={(u,q) for u in range(N) for q in range(4) if ok[e,edge(u,q,o)]}
        return compat[key]
    def go(dom):
        if len(sols)>1:return
        if len(place)==N:sols.append(dict(place));return
        p=min((c for c in cells if c not in place),key=lambda c:len(dom[c]))
        for t,k in sorted(dom[p]):
            place[p]=(t,k);nd={};good=True
            for c in cells:
                if c in place:continue
                s={x for x in dom[c] if x[0]!=t}
                for side,(dr,dc) in enumerate(nb):
                    if (p[0]+dr,p[1]+dc)==c:s&=comp(t,k,side)
                if not s:good=False;break
                nd[c]=s
            if good:go({**dom,**nd})
            del place[p]
    go(fit)
    assert len(sols)==1,len(sols)
    return ','.join(f'{ids[sols[0][c][0]]}:{sols[0][c][1]}' for c in cells)

@solver('Last Logbook: Anonymous Media')
def logbook(d):
    h=d['headers.json'];F={}
    for m in ('amber','obsidian'):
        off=collections.Counter(c['trusted']-c['raw'] for c in h['clock_calibration'] if c['medium']==m).most_common(1)[0][0]
        F[m]=[(f['raw_time']+off,f['fragment']) for f in d[m+'.json']['fragments']]
    valid=collections.defaultdict(list)
    for x in h['headers']:
        A=[p for t,p in F['amber'] if abs(t-x['time'])<=2];B=[p for t,p in F['obsidian'] if abs(t-x['time'])<=2]
        for a in A:
            for b in B:
                if hashlib.sha256(f"{x['id']}|{x['sequence']}|{x['time']}|{a+b}|{x['parent']}".encode()).hexdigest()==x['digest']:
                    valid[x['digest']].append((x,a+b))
    chains=[]
    def go(dg,seq,acc):
        if seq<0:
            if dg==h['genesis']:chains.append(acc[::-1])
            return
        for x,p in {(v[0]['id'],v[1]):v for v in valid.get(dg,[])}.values():
            if x['sequence']==seq:go(x['parent'],seq-1,acc+[(x['id'],p)])
    go(h['terminal'],h['records']-1,[])
    assert len(chains)==1,len(chains)
    c=chains[0]
    return ','.join(i for i,p in c)+'|'+hashlib.sha256(''.join(p for i,p in c).encode()).hexdigest()

@solver('Textile Codec')
def textile(d):
    card=d['archive-card.json'];cal=d['codec-calibration.json']
    init={w['index']:collections.Counter(w['observations']).most_common(1)[0][0] for w in cal['witnesses']}
    tab0=[init[i] for i in range(len(init))];assert len(set(tab0))==len(tab0)
    G=collections.defaultdict(list)
    for k,v in d.items():
        if not k.startswith('weaves/'):continue
        b=base64.b64decode(v['base64']);crc=int.from_bytes(b[:4],'big');size=int.from_bytes(b[4:6],'big');par=b[6];s=b[7:]
        if len(s)%2 or size>2000:continue
        tab=tab0[:];L=[];bad=False
        for c,i in zip(s[::2],s[1::2]):
            if c==0 or i>=len(tab):bad=True;break
            for _ in range(c):
                ch=tab.pop(i);tab.insert(0,ch);L.append(ch)
        if bad or len(L)!=size:continue
        order=sorted(range(size),key=lambda j:L[j])  # LF mapping
        for row in range(size):
            out=[];j=order[row]
            for _ in range(size):out.append(L[j]);j=order[j]
            out=bytes(out)
            if zlib.crc32(out)==crc and len(out)==69 and out[:2].isdigit() and out[2:3]==b'|':
                G[int(out[:2])].append((crc,par,out[3:].decode()));break
    n=card['parts'];res=set()
    def go(i,nextblk,acc):
        if i<0:
            s=''.join(acc)
            if hashlib.sha256(s.encode()).hexdigest()==card['archive_sha256']:res.add(s)
            return
        for crc,par,msg in set(G[i]):
            if (crc==card['terminal_crc32']) if nextblk is None else (crc&255)==nextblk:
                go(i-1,par,[msg]+acc)
    go(n-1,None,[])
    assert len(res)==1,({k:len(v) for k,v in G.items()},len(res))
    return res.pop()

@solver('Physical Instruction Bus')
def bus(d):
    x=d['observations.json'];A=x['assembly'];order=[];masks=[]
    for i in range(4):
        cnt=collections.Counter((j,p[i]^l[j]) for l,p in A for j in range(4))
        (j,m),c=cnt.most_common(1)[0];assert c>=len(A)-7,c
        order.append(j);masks.append(m)
    assert sorted(order)==[0,1,2,3]
    def un(w):
        l=[0]*4
        for i in range(4):l[order[i]]=w[i]^masks[i]
        return l
    tr=[(b,[un(w) for w in c],a) for b,c,a in x['traces']];prog=[un(w) for w in x['program']]
    ops=sorted({l[0] for l,p in A});assert len(ops)==4
    def run_(r,m,code,inv=False):
        n=len(r)
        for o,a,b,c in (code[::-1] if inv else code):
            nm=m[o];a%=n;b%=n;c%=n
            if nm=='X':
                assert not inv or a not in(b,c) ;r[a]^=r[b]^r[c]
            elif nm=='A':
                assert not inv or a not in(b,c)
                r[a]=(r[a]+(-1 if inv else 1)*(r[b]-r[c]))&255
            elif nm=='R':
                assert not inv or a!=b
                s=r[b]&7
                if inv:s=(8-s)%8
                r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
            else:r[a],r[b]=r[b],r[a]
        return r
    res=set();n_ok=0
    for p in itertools.permutations('XARS'):
        m=dict(zip(ops,p))
        if all(run_(list(b),m,c)==a for b,c,a in tr):
            res.add(bytes(run_(list(x['terminal']),m,prog,True)).hex())
    res=[s for s in res if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']]
    assert len(res)==1,res
    return res[0]

@solver('State Echo')
def echo(d):
    x=d['compound-traces.json'];r=d['recording.json'];Q=x['states'];I=x['input_symbols']
    out={};second=collections.defaultdict(collections.Counter)
    for t in x['traces']:
        s,i=t['start'],t['inputs'][0]
        assert out.setdefault((s,i),t['outputs'][0])==t['outputs'][0]
        second[s,i,t['inputs'][1]][t['outputs'][1]]+=1
    sig={tuple(out[q,i] for i in I):q for q in Q};assert len(sig)==len(Q)
    nxt={(s,i):sig[tuple(second[s,i,j].most_common(1)[0][0] for j in I)] for s in Q for i in I}
    s=r['initial'];msg=''
    for o in r['encoded']:
        i,=[i for i in I if out[s,i]==o];msg+=i;s=nxt[s,i]
    assert s==r['terminal'] and zlib.crc32(msg.encode())==r['crc32']
    tbl='\n'.join(f'{q},{i},{out[q,i]},{nxt[q,i]}' for q in sorted(Q) for i in I)
    return msg+'|'+hashlib.sha256(tbl.encode()).hexdigest()

@solver('Masked Parity Volume')
def parity(d):
    x=d['observations.json'];P=x['probes']
    key=next(k for k in x if k not in('probes','answer_sha256','crc32'));rows=x[key]
    perm=[];mask=[]
    for i in range(7):
        cnt=collections.Counter((j,e[i]^o[j]) for o,e in P for j in range(7))
        (j,m),c=cnt.most_common(1)[0];assert c>=len(P)-5;perm.append(j);mask.append(m)
    assert sorted(perm)==list(range(7))
    out=bytearray()
    for r in rows:
        o=[None]*7;acc=0
        for i,v in enumerate(r):
            if v is None or v<0:continue
            o[perm[i]]=v^mask[i];acc^=v^mask[i]
        assert o.count(None)==1
        o[o.index(None)]=acc;out+=bytes(o[:6])
    s=out.decode()
    if 'answer_sha256' in x:assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256'],s
    return s

def ham_enc(n):
    b=[0]*7
    b[2],b[4],b[5],b[6]=(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1
    b[0]=b[2]^b[4]^b[6];b[1]=b[2]^b[5]^b[6];b[3]=b[4]^b[5]^b[6]
    return b

@solver('Sheared Codebook')
def sheared(d):
    cap=d['capture.json'];tr=d['codebook-calibration.json']['training'];N=len(tr)
    perm=[];pol=[]
    for k in range(7):
        sc=[]
        for j in range(7):
            diff=sum(ham_enc(n)[j]^o[k] for n,o in tr);sc.append((min(diff,N-diff),j,int(diff>N/2)))
        sc.sort();assert sc[0][0]<sc[1][0];perm.append(sc[0][1]);pol.append(sc[0][2])
    assert sorted(perm)==list(range(7))
    bits=cap['bits'];W=len(bits)//7;nib=[]
    tags={t['tag']:t['actual_plane'] for t in d['codebook-calibration.json']['plane_tags']}
    seg={tags[t]:i for i,t in enumerate(cap['planes'])}
    for w in range(W):
        c=[0]*7
        for p in range(7):c[perm[p]]=int(bits[seg[p]*W+w])^pol[p]
        s=0
        for i in range(7):
            if c[i]:s^=i+1
        if s:c[s-1]^=1
        nib.append(c[2]<<3|c[4]<<2|c[5]<<1|c[6])
    out=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2))
    assert zlib.crc32(out[:-4])==int.from_bytes(out[-4:],'big'),out
    return out[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))

@solver('Serial Operators')
def serial(d):
    x=d['observations.json'];p=x['p'];m={}
    for L in {l for l,a,b in x['probes']}|set(x['program']):
        P=[(a,b) for l,a,b in x['probes'] if l==L];cnt=collections.Counter()
        for (a,b),(c,e) in itertools.combinations(P,2):
            if a!=c:
                k=(b-e)*pow(a-c,-1,p)%p;cnt[k,(b-k*a)%p]+=1
        m[L]=cnt.most_common(1)[0][0]
    v=x['terminal']
    for L in x['program'][::-1]:
        k,c=m[L];v=(v-c)*pow(k,-1,p)%p
    assert hashlib.sha256(str(v).encode()).hexdigest()==x['answer_sha256']
    return str(v)

@solver('State Bus')
def statebus(d):
    x=d['observations.json'];T={(s,o):(i,n) for s,i,o,n in x['probes']};s=0;r=''
    for o in x['target']:
        i,s=T[s,o];r+=str(i)
    assert hashlib.sha256(r.encode()).hexdigest()==x['answer_sha256']
    return r

@solver('Reversible Loom')
def loom(d):
    x=d['loom.json'];w=x['width'];M=(1<<w)-1
    rl=lambda v,k:((v<<k)|(v>>(w-k)))&M
    def F(v,rule):
        L=rl(v,1);R=rl(v,w-1);out=0
        for i in range(8):
            if rule>>i&1:
                out|=(L if i&4 else ~L)&(v if i&2 else ~v)&(R if i&1 else ~R)
        return out&M
    sols=[]
    for rule in range(256):
        for k in range(w):
            for c in x['calibration']:
                a,b=c['initial']
                for _ in range(c['steps']):a,b=b,a^F(b,rule)
                if [rl(a,k),rl(b,k)]!=c['exported']:break
            else:sols.append((rule,k))
    assert len(sols)==1,sols
    rule,k=sols[0]
    a,b=[rl(v,(w-k)%w) for v in x['exported_terminal']]
    for _ in range(x['main_steps']):a,b=b^F(a,rule),a
    return f'{rule},{k},{a},{b}'

@solver('Noncommuting Operations')
def noncommuting(d):
    x=d['observations.json'];p=x['p'];m={}
    for L in set(x['program'])|{q[0] for q in x['probes']}:
        P=[(a,b) for l,a,b in x['probes'] if l==L];n=len(P[0][0]);cnt=collections.Counter()
        for (u,v),(s,t) in itertools.combinations(P,2):
            for i in range(n):
                for j in range(n):
                    if i==j or u[j]==s[j]:continue
                    a=((v[i]-u[i])-(t[i]-s[i]))*pow(u[j]-s[j],-1,p)%p
                    if a:cnt[i,j,a,(v[i]-u[i]-a*u[j])%p]+=1
        m[L]=cnt.most_common(1)[0][0]
    bad=0
    for l,u,v in x['probes']:
        i,j,a,b=m[l];w=list(u);w[i]=(w[i]+a*w[j]+b)%p;bad+=w!=v
    assert bad==10,bad
    r=list(x['terminal'])
    for L in x['program'][::-1]:
        i,j,a,b=m[L];r[i]=(r[i]-a*r[j]-b)%p
    s=','.join(map(str,r));assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']
    return s

import io,wave
def wav(v):
    w=wave.open(io.BytesIO(base64.b64decode(v['base64'])));assert w.getsampwidth()==2 and w.getnchannels()==1
    return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()

@solver('Spectrum Card')
def spectrumcard(d):
    c=d['terminal-card.json'];tr,sr=wav(d['training.wav']);main,_=wav(d['recording.wav'])
    ts=c['training_symbols'];D=len(tr)/len(ts);scale=D/c['nominal_training_samples']
    F=c['nominal_frequency_candidates']
    def powers(seg):
        t=np.arange(len(seg))/sr
        return np.abs(np.exp(-2j*np.pi*np.outer(np.array(F)/scale,t))@seg)/len(seg)
    def pair(seg):
        v=powers(seg);o=np.argsort(v)[::-1]
        return tuple(sorted((F[o[0]],F[o[1]]))),(v[o[0]]**2+v[o[1]]**2)/max(np.mean(seg**2),1e-9)
    book={}
    for i,s in enumerate(ts):
        a,b=int(round(i*D)),int(round((i+1)*D));book[pair(tr[a:b])[0]]=s
    assert len(book)==32,len(book)
    print('  samples',len(tr),D,len(main))
    al=c['alphabet'];sync=c['sync'];n=len(sync)+c['payload_symbols']+7
    D=int(round(D))
    cands=[]
    for delta in c['actual_duration_delta_candidates']:
        for short,lng in ((D,D+delta),(D-delta,D),(D-delta//2,D+delta-delta//2)):
            for first in (0,1):
                durs=[(short,lng)[(i+first)%2] for i in range(n)]
                off=np.cumsum([0]+durs)
                for start in range(c['start_interval'][0],c['start_interval'][1]+1,4):
                    if start+off[-1]>len(main):break
                    ok=''
                    for i in range(len(sync)):
                        k=pair(main[start+off[i]:start+off[i+1]])[0]
                        if book.get(k)!=sync[i]:break
                        ok+=sync[i]
                    if ok!=sync:continue
                    res=[pair(main[start+off[i]:start+off[i+1]]) for i in range(n)]
                    s=''.join(book.get(k,'?') for k,_ in res)
                    if '?' in s:continue
                    msg=s[len(sync):-7];crc=0
                    for ch in s[-7:]:crc=crc*32+al.index(ch)
                    if crc==zlib.crc32(msg.encode()):cands.append(msg)
    assert len(set(cands))==1,set(cands)
    inv={s:k for k,s in book.items()}
    return cands[0]+'|'+','.join(f'{inv[s][0]}/{inv[s][1]}' for s in al)

@solver('Column Cipher')
def column(d):
    x=d['observations.json'];P=x['probes'];sols=[]
    n=7
    for i in range(n):
        for j in range(n):
            m={};rv={};ok=True
            for a,b in P:
                for k in range(0,len(a),n):
                    u,v=a[k+j],b[k+i]
                    if m.setdefault(u,v)!=v or rv.setdefault(v,u)!=u:ok=False;break
                if not ok:break
            if ok:sols.append((i,j,rv))
    assert len(sols)==7 and len({s[0] for s in sols})==7 and len({s[1] for s in sols})==7,[(s[0],s[1]) for s in sols]
    rv={}
    for _,_,r in sols:rv.update(r)
    t=x['target'];out=['?']*len(t)
    for i,j,_ in sols:
        for k in range(0,len(t),n):out[k+j]=rv[t[k+i]]
    s=''.join(out)[:x['length']]
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256'],s
    return s

@solver('Balanced Severance')
def severance(d):
    x=d['partition.json'];n=x['vertices'];k=x['left_size']
    C=np.array([(0,)+c for c in itertools.combinations(range(1,n),k-1)],np.int8)
    S=np.zeros((len(C),n),bool);S[np.arange(len(C))[:,None],C]=True
    ok=np.ones(len(C),bool)
    for q in x['quotas']:ok&=S[:,q['vertices']].sum(1)==q['left_count']
    S=S[ok];C=C[ok];cost=np.zeros(len(C),int)
    for u,v,w in x['edges']:cost+=w*(S[:,u]^S[:,v])
    i=int(np.argmin(cost))  # combinations are lexicographic
    return f"{cost[i]}|{','.join(map(str,C[i]))}"

@solver('Interaction Ghost')
def ghost(d):
    x=d['samples.json'];p=1000003;rows=x['rows'];B=x['bound'];rng=random.Random(5)
    res={}
    for i,j in itertools.combinations(range(x['features']),2):
        eq=[([1]+r['features']+[r['features'][i]*r['features'][j]],r['output'],r['id']) for r in rows]
        for it in range(600):
            S=rng.sample(eq,8)
            c=gauss([[v%p for v in a] for a,b,_ in S],[b%p for a,b,_ in S],p)
            if c is None:continue
            c=[v if v<p//2 else v-p for v in c]
            if max(map(abs,c))>B or c[-1]==0:continue
            bad=[rid for a,b,rid in eq if sum(u*v for u,v in zip(c,a))!=b]
            if len(bad)==x['corrupt_rows']:
                res[f"{i},{j}|{','.join(map(str,c))}|{','.join(sorted(bad))}"]=1;break
    assert len(res)==1,list(res)
    return list(res)[0]

@solver('Unwritten Parities')
def parities(d):
    x=d['parity-card.json'];n=x['width']**2;known={int(k):v for k,v in x['known'].items()}
    piv={}
    eqs=[(sum(1<<c for c in q['cells']),q['parity']) for q in x['parities']]+[(1<<k,v) for k,v in known.items()]
    for m,b in eqs:
        for c,(pm,pb) in piv.items():
            if m>>c&1:m^=pm;b^=pb
        if not m:assert b==0;continue
        c=m.bit_length()-1
        for k,(pm,pb) in list(piv.items()):
            if pm>>c&1:piv[k]=(pm^m,pb^b)
        piv[c]=(m,b)
    assert len(piv)==n,len(piv)
    s=''.join(str(piv[i][1]) for i in range(n))
    assert zlib.crc32(s.encode())==x['checksum']
    return s

@solver('Network Projection')
def network(d):
    x=d['network.json'];names=x['nodes'];n=len(names);cal=x['label_calibration']
    order=[]
    for s in range(n):
        cnt=[sum(e[s]==c[j] for c,e in cal) for j in range(n)]
        j=int(np.argmax(cnt));assert cnt[j]>=len(cal)-2;order.append(j)
    assert sorted(order)==list(range(n))
    X=np.array([t['probe'] for t in x['probe_tests']],float);Y=np.array([t['measured'] for t in x['probe_tests']],float)
    A=np.zeros((n,n),int);rng=np.random.default_rng(1);mc=x['max_corrupt_per_channel']
    for s in range(n):
        v=order[s];free=[j for j in range(n) if j!=v]
        for it in range(20000):
            S=rng.choice(len(X),n-1,replace=False)
            try:a=np.linalg.solve(X[S][:,free],Y[S,s])
            except np.linalg.LinAlgError:continue
            r=np.round(a)
            if np.abs(a-r).max()>1e-6 or not set(r.tolist())<={0.0,1.0}:continue
            if (np.abs(X[:,free]@r-Y[:,s])>0.5).sum()<=mc:A[v,free]=r;break
        else:raise ValueError('row')
    assert (A==A.T).all()
    edges=sorted(f'{min(names[i],names[j])}>{max(names[i],names[j])}' for i in range(n) for j in range(i+1,n) if A[i,j])
    return ','.join(edges)+'|'+','.join(map(str,order))

@solver('Matching Vault')
def vault(d):
    L=d['left-register.json']['records'];R=d['right-register.json'];cal=R['calibration'];n=5
    tf=[]
    for i in range(n):
        best=max((collections.Counter(r[i]-s*l[j] for l,r in cal).most_common(1)[0][::-1],j,s) for j in range(n) for s in (1,-1))
        (c,off),j,s=best;assert c>=len(cal)-2;tf.append((j,s,off))
    assert sorted(t[0] for t in tf)==list(range(n))
    out=[];used=set()
    for l in sorted(L,key=lambda r:r['id']):
        t=[s*l['signature'][j]+o for j,s,o in tf]
        m=[r['id'] for r in R['records'] if sum(a==b for a,b in zip(t,r['signature']))>=4]
        assert len(m)==1,m;used.add(m[0]);out.append(f"{l['id']}:{m[0]}")
    assert len(used)==len(L)
    return ','.join(out)

@solver('Unglossed Register')
def register(d):
    x=d['compound-lexicon.json'];li=d['long-inscription.json'];syms=x['symbols'];lo,hi=x['minimum_lexeme_length'],x['maximum_lexeme_length']
    lens=range(lo,hi+1)
    ex=[]
    for e in x['examples']:
        w=e['encoded']
        sp=[(w[:a],w[a:a+b],w[a+b:]) for a in lens for b in lens if lo<=len(w)-a-b<=hi]
        ex.append((e['gloss'],sp))
    sols=[]
    def compatible(a,b):return not(a.startswith(b) or b.startswith(a))
    def propagate(dom,live):
        changed=True
        while changed:
            changed=False
            for k,(g,_) in enumerate(ex):
                keep=[]
                for t in live[k]:
                    if all(t[i] in dom[g[i]] for i in range(3)) and all((g[i]==g[j] and t[i]==t[j]) or (g[i]!=g[j] and compatible(t[i],t[j])) for i,j in ((0,1),(0,2),(1,2))):keep.append(t)
                if not keep:return False
                if len(keep)!=len(live[k]):live[k]=keep
                for i,s in enumerate(g):
                    nd=dom[s]&{t[i] for t in keep}
                    if not nd:return False
                    if len(nd)!=len(dom[s]):dom[s]=nd;changed=True
            for s in syms:
                if len(dom[s])==1:
                    w=next(iter(dom[s]))
                    for u in syms:
                        if u!=s:
                            nd={v for v in dom[u] if compatible(v,w)}
                            if not nd:return False
                            if len(nd)!=len(dom[u]):dom[u]=nd;changed=True
        return True
    def search(dom,live):
        if len(sols)>1 or not propagate(dom,live):return
        open_=[s for s in syms if len(dom[s])>1]
        if not open_:sols.append({s:next(iter(dom[s])) for s in syms});return
        s=min(open_,key=lambda s:len(dom[s]))
        for w in sorted(dom[s]):
            nd=dict(dom);nd[s]={w};search(nd,list(live))
    allsub=lambda g:set()
    dom={}
    for g,sp in ex:
        for i,s in enumerate(g):
            c={t[i] for t in sp};dom[s]=dom[s]&c if s in dom else c
    assert set(dom)==set(syms)
    search(dom,[sp for g,sp in ex])
    assert len(sols)==1,len(sols)
    inv={v:k for k,v in sols[0].items()};w=li['encoded'];out='';i=0
    while i<len(w):
        L,=[L for L in lens if i+L<=len(w) and w[i:i+L] in inv];out+=inv[w[i:i+L]];i+=L
    assert len(out)==li['symbol_count'] and zlib.crc32(out.encode())==li['crc32']
    return out+'|'+','.join(sols[0][s] for s in syms)

@solver('Prism Matrix')
def prism(d):
    x=d['calibration.json'];cap=d['capture.json'];p=x['modulus'];n=6
    order=[]
    for s in range(n):
        cnt=[sum(e['exported'][s]==e['canonical'][j] for e in x['channel_labels']) for j in range(n)]
        j=int(np.argmax(cnt));assert cnt[j]>=len(x['channel_labels'])-3;order.append(j)
    assert sorted(order)==list(range(n))
    def canon(e):
        o=[0]*n
        for s,j in enumerate(order):o[j]=e[s]
        return o
    S=[(q['id'],q['stimulus']+[1],canon(q['exported'])) for q in x['samples']]
    rng=random.Random(6);M=[];bad=set()
    for r in range(n):
        for it in range(20000):
            T=rng.sample(S,n+1)
            c=gauss([list(a) for _,a,_ in T],[y[r] for _,_,y in T],p)
            if c is None:continue
            b=[i for i,a,y in S if sum(u*v for u,v in zip(c,a))%p!=y[r]]
            if len(b)<=x['sample_faults']:M.append(c);bad|=set(b);break
        else:raise ValueError('row')
    assert len(bad)==x['sample_faults'],bad
    prev=cap['initial_feedback'];msg=''
    for blk in cap['blocks']:
        y=canon(blk)
        s=gauss([r[:n] for r in M],[(y[i]-M[i][n])%p for i in range(n)],p)
        msg+=''.join(cap['alphabet'][(a-b)%p] for a,b in zip(s,prev));prev=y
    if zlib.crc32(msg.encode())!=cap['crc32']:
        msg=next(msg[:L] for L in range(len(msg),0,-1) if zlib.crc32(msg[:L].encode())==cap['crc32'])
    return msg+'|'+','.join(sorted(bad))

@solver('Feedback Alphabet')
def feedback(d):
    x=d['observations.json'];p=251;P=x['probes'];res=set()
    for a in range(p):
        for per in range(5,11):
            cnt=[collections.Counter() for _ in range(per)]
            for m,c in P:
                for i in range(1,len(m)):cnt[i%per][(c[i]-m[i]-a*c[i-1])%p]+=1
            K=[c.most_common(1)[0] for c in cnt]
            tot=sum(sum(c.values()) for c in cnt)
            if tot-sum(n for _,n in K)>2:continue
            K=[k for k,_ in K]
            if not a:continue
            iv=collections.Counter((c[0]-m[0]-K[0])*pow(a,-1,p)%p for m,c in P).most_common(1)[0][0]
            t=x['target'];prev=iv;out=[]
            for i,c in enumerate(t):out.append((c-K[i%per]-a*prev)%p);prev=c
            s=bytes(out).decode('latin1')
            if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:res.add(s)
    assert len(res)==1
    return res.pop()

@solver('Sable Grammar: Fractured Dialects')
def sable(d):
    x=d['parallel-corpus.json']
    def parse_(u):
        w=u.split();v=[t for t in w if t[:2] not in('qu','za') or t[-2:] in('um','ak','es')]
        assert len(v)==1,u
        v=v[0];out={'T':{'um':'present','ak':'past','es':'future'}[v[-2:]],'V':v[:-2]}
        for t in w:
            if t==v:continue
            r={'qu':'S','za':'O'}[t[:2]];b=t[2:]
            if b.endswith('il'):out[r]=('R',b[:-2]);out[r+'n']='one'
            elif b.endswith('vor'):out[r]=('R',b[:-3]);out[r+'n']='many'
            else:out[r]=('I',b);out[r+'n']='many'
        assert 'S' in out and 'O' in out,u
        return out
    N=collections.defaultdict(collections.Counter);V=collections.defaultdict(collections.Counter)
    for e in x['examples']:
        q=parse_(e['utterance']);s,sn,v,o,on,t=e['gloss']
        assert (q['Sn'],q['On'],q['T'])==(sn,on,t),(e,q)
        if s!='?':N[q['S']][s]+=1
        if o!='?':N[q['O']][o]+=1
        if v!='?':V[q['V']][v]+=1
    for D in (N,V):
        for k,c in D.items():assert len(c)==1,(k,c)
    top=lambda c:c.most_common(1)[0][0]
    out=[]
    for u in x['queries']:
        q=parse_(u)
        assert q['S'] in N and q['O'] in N and q['V'] in V,(u,q)
        out.append('-'.join([top(N[q['S']]),q['Sn'],top(V[q['V']]),top(N[q['O']]),q['On'],q['T']]).lower())
    return '|'.join(out)

@solver('Causal Order')
def causal(d):
    x=d['chronology.json'];before=collections.defaultdict(set);G=x['groups'];n=len(x['events'])
    for a,b in x['precedence']:before[a].add(b)
    # transitive closure
    changed=True
    while changed:
        changed=False
        for a in list(before):
            for b in list(before[a]):
                new=before.get(b,set())-before[a]
                if new:before[a]|=new;changed=True
    nb={e:sum(e in before.get(a,()) for a in x['events']) for e in x['events']};na={e:len(before.get(e,())) for e in x['events']}
    cand=[]
    for g in G:
        ms=sorted(g['members']);L=[]
        for p in itertools.permutations(range(n),3):
            r=g['slot_sum']-sum(p)
            if not 0<=r<n or r in p:continue
            q=p+(r,)
            if sum((i+1)*v for i,v in enumerate(q))!=g['weighted']:continue
            pos=dict(zip(ms,q))
            if all(nb[m]<=pos[m]<=n-1-na[m] for m in ms) and all(not(b in before.get(a,()) and pos[a]>pos[b]) for a in ms for b in ms):L.append(pos)
        cand.append(L)
    sols=set()
    def go(left,pos,used):
        if len(sols)>1:return
        if not left:
            s=','.join(sorted(pos,key=pos.get))
            if zlib.crc32(s.encode())==x['order_crc32']:sols.add(s)
            return
        best=None
        for i in left:
            L=[c for c in cand[i] if used.isdisjoint(c.values()) and all(not((b in before.get(a,()) and p>pos[b]) or (a in before.get(b,()) and pos[b]>p)) for a,p in c.items() for b in pos)]
            if best is None or len(L)<len(best[1]):best=(i,L)
            if not L:break
        i,L=best
        for c in L:go(left-{i},{**pos,**c},used|set(c.values()))
    go(set(range(len(G))),{},set())
    assert len(sols)==1,len(sols)
    return sols.pop()

@solver('Phase Mesh')
def mesh(d):
    x=d['phase-mesh.json'];p=x['modulus'];nodes=x['nodes'];a0,v0=x['anchor']
    adj=collections.defaultdict(list)
    for r in x['readings']:
        adj[r['b']].append((r['a'],r['delta']));adj[r['a']].append((r['b'],-r['delta']%p))
    rng=random.Random(7)
    for trial in range(200):
        ref=a0 if trial==0 else rng.choice(nodes)
        ph={ref:0}
        for o,dl in adj[ref]:ph[o]=(-dl)%p
        for it in range(30):
            for m in nodes:
                if m!=ref:
                    ph[m]=collections.Counter((ph[o]+dl)%p for o,dl in adj[m]).most_common(1)[0][0]
        sh=(v0-ph[a0])%p;q={m:(ph[m]+sh)%p for m in nodes}
        bad=sorted(r['id'] for r in x['readings'] if (q[r['b']]-q[r['a']])%p!=r['delta'])
        if len(bad)==x['faults']:return ','.join(str(q[m]) for m in nodes)+'|'+','.join(bad)
    raise ValueError(len(bad))

from functools import lru_cache
@solver('Red Dispatch: Shared Rig')
def dispatch(d):
    x=d['schedule.json'];J=sorted(x['jobs'],key=lambda j:j['id']);C=x['crews'];n=len(J);nc=len(C)
    ci=sorted(range(nc),key=lambda i:C[i]['id']);ji={j['id']:k for k,j in enumerate(x['jobs'])}
    opts=[]
    for c in ci:
        L=[]
        for a,b in itertools.permutations(range(n),2):
            A,B=J[a],J[b];ia,ib=ji[A['id']],ji[B['id']]
            fa,fb=x['fees'][c][ia],x['fees'][c][ib]
            if fa is None or fb is None:continue
            tv=x['initial_travel'][c][ia];s=max(A['earliest'],C[c]['ready']+tv);e=s+A['duration']
            tt=x['transfer_time'][ia][ib];s2=max(B['earliest'],e+tt);e2=s2+B['duration']
            if tt is None or e>A['latest_finish'] or e2>B['latest_finish']:continue
            rig=0;ok=True
            for J_,st,en in ((A,s,e),(B,s2,e2)):
                if J_['equipment']:
                    m=((1<<en)-1)^((1<<st)-1)
                    if rig&m:ok=False
                    rig|=m
            if not ok:continue
            L.append((fa+fb+x['transfer_fee'][ia][ib]+tv*x['travel_charge'],(1<<a)|(1<<b),rig,a,b))
        opts.append(L)
    @lru_cache(None)
    def lb(k,used):
        if k==nc:return 0
        return min((c+lb(k+1,used|m) for c,m,_,_,_ in opts[k] if not used&m),default=10**9)
    best=[10**9,None]
    def go(k,used,rig,cost,sel):
        if cost+lb(k,used)>=best[0]:return
        if k==nc:best[0]=cost;best[1]=sel;return
        for c,m,r,a,b in opts[k]:
            if not used&m and not rig&r:go(k+1,used|m,rig|r,cost+c,sel+[(a,b)])
    go(0,0,0,0,[])
    return '|'.join(f"{C[c]['id']}:{J[a]['id']}>{J[b]['id']}" for c,(a,b) in zip(ci,best[1]))+f'|{best[0]}'

@solver('Parity-Coupled Permutation')
def pcp(d):
    x=d['observations.json'];P=x['probes'];N=len(P)
    X=np.array([[(a>>i)&1 for i in range(32)] for a,b in P]);Y=np.array([[(b>>i)&1 for i in range(32)] for a,b in P])
    found={}
    for k in range(1,32):
        t=Y[:,0]^Y[:,k]
        best=[]
        for a,b in itertools.combinations(range(32),2):
            s=int((X[:,a]^X[:,b]^t).sum());best.append((min(s,N-s),a,b,int(s>N/2)))
        best.sort();assert best[0][0]<=20<best[1][0];found[k]=best[0]
    p0=set.intersection(*[{v[1],v[2]} for v in found.values()]);assert len(p0)==1;p0=p0.pop()
    perm=[p0]+[found[k][1]+found[k][2]-p0 for k in range(1,32)];rel=[0]+[found[k][3] for k in range(1,32)]
    assert len(set(perm))==32
    piv={}
    for i,(a,b) in enumerate(P):
        v=sum(Y[i,k]^X[i,perm[k]]^rel[k] for k in range(32));assert v<=2 or v>=30,v
        m=a|(1<<32);r=int(v>16)
        for c,(pm,pb) in piv.items():
            if m>>c&1:m^=pm;r^=pb
        if not m:assert not r;continue
        c=m.bit_length()-1
        for k,(pm,pb) in list(piv.items()):
            if pm>>c&1:piv[k]=(pm^m,pb^r)
        piv[c]=(m,r)
    assert len(piv)==33
    mask=sum(piv[i][1]<<i for i in range(32));c0=piv[32][1]
    out=b''
    for y in x['target']:
        sols=[]
        for par in (0,1):
            w=0
            for k in range(32):w|=(((y>>k)&1)^par^rel[k]^c0)<<perm[k]
            if bin(w&mask).count('1')&1==par:sols.append(w)
        cands=[s.to_bytes(4,'little') for s in sols]
        cands=[s for s in cands if all(32<=ch<127 or ch==0 for ch in s)] if len(cands)>1 else cands
        assert len(cands)==1,sols
        out+=cands[0]
    for s in (out,out.rstrip(b'\0')):
        if hashlib.sha256(s).hexdigest()==x['answer_sha256']:return s.decode()
    raise ValueError(out)

@solver('Clockwork Oracle: Scrambled Register Bus')
def clockwork(d):
    T=d['calibration.json'];n=T['registers'];P=d['program.json']
    tr=[(bytes.fromhex(t['before']),t['instructions'],bytes.fromhex(t['exported_after'])) for t in T['compound_traces']]
    ops=sorted({c[0] for _,code,_ in tr for c in code}|{c[0] for c in P['instructions']});assert len(ops)==7,ops
    def step(r,nm,a,b):
        if nm=='XOR': r[a]^=b
        elif nm=='ADD': r[a]=(r[a]+b)&255
        elif nm=='ROL': s=b%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif nm=='SWAP': r[a],r[b]=r[b],r[a]
        elif nm=='MIX': r[a]=(r[a]+r[b])&255
        elif nm=='MUL': r[a]=(r[a]*(b|1))&255
        else: r[a]^=r[b]
    sols=[]
    for p in itertools.permutations(['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']):
        m=dict(zip(ops,p));cand=[set(range(n)) for _ in range(n)]
        for bef,code,exp in tr:
            r=list(bef);ok=True
            for o,a,b in code:
                nm=m[o]
                if nm in('SWAP','MIX','XORMIX') and (b>=n or a==b):ok=False;break
                step(r,nm,a,b)
            if not ok:break
            for i in range(n):cand[i]={j for j in cand[i] if r[j]==exp[i]}
            if not all(cand):break
        else:
            assert all(len(c)==1 for c in cand),cand
            sols.append((m,[min(c) for c in cand]))
    assert len(sols)==1,len(sols)
    m,exp=sols[0];out=bytes.fromhex(P['exported_terminal']);r=[0]*n
    for i,j in enumerate(exp):r[j]=out[i]
    for o,a,b in P['instructions'][::-1]:
        nm=m[o]
        if nm=='ADD':r[a]=(r[a]-b)&255
        elif nm=='ROL':step(r,'ROL',a,(8-b%8)%8)
        elif nm=='MIX':r[a]=(r[a]-r[b])&255
        elif nm=='MUL':r[a]=(r[a]*pow(b|1,-1,256))&255
        else:step(r,nm,a,b)
    c=lambda v:','.join(map(str,v))
    return '|'.join([bytes(r).hex(),c(exp),c(f'{o}:{m[o]}' for o in ops)])

def pev(c,v,p):
    r=0
    for a in c[::-1]:r=(r*v+a)%p
    return r

@solver('Field of Mirrors')
def mirrors(d):
    b=d['bench.json'];M=d['mirrors.json'];lo,hi=b['prime_interval'];deg=M['degree']
    ps=[p for p in range(lo,hi+1) if all(p%q for q in range(2,int(p**.5)+1)) and sum((a*bb+c)%p!=r for a,bb,c,r in b['register_tests'])==b['register_faults']]
    assert len(ps)==1,ps
    p=ps[0];cal=b['tag_calibration'];cnt=collections.Counter()
    for (x1,t1),(x2,t2) in itertools.combinations(cal,2):
        if (x1-x2)%p:
            g=(t1-t2)*pow(x1-x2,-1,p)%p;cnt[g,(t1-g*x1)%p]+=1
    gain,bias=cnt.most_common(1)[0][0]
    assert sum((gain*x+bias)%p!=t%p for x,t in cal)==b['tag_faults']
    R=[((r['tag']-bias)*pow(gain,-1,p)%p,sum(r['pair'])%p,r['pair'][0]*r['pair'][1]%p) for r in M['rows']]
    rng=random.Random(8);bad=M['corrupted_pairs']
    for it in range(50000):
        S=rng.sample(R,deg+1)
        s=gauss([[pow(x,i,p) for i in range(deg+1)] for x,_,_ in S],[v for _,v,_ in S],p)
        if s is None:continue
        good=[r for r in R if pev(s,r[0],p)==r[1]]
        if len(good)==len(R)-bad:break
    q=gauss([[pow(x,i,p) for i in range(2*deg+1)] for x,_,_ in good[:2*deg+1]],[v for _,_,v in good[:2*deg+1]],p)
    assert all(pev(q,x,p)==v for x,_,v in good)
    q=q+[0]*(2*deg+1-len(q))
    D=[0]*(2*deg+1)
    for i in range(deg+1):
        for j in range(deg+1):D[i+j]=(D[i+j]+s[i]*s[j])%p
    D=[(a-4*c)%p for a,c in zip(D,q)]
    lead=next(v for v in range(p) if v*v%p==D[2*deg]);assert lead
    h=[0]*(deg+1);h[deg]=lead;inv=pow(2*lead,-1,p)
    for k in range(1,deg+1):
        t=sum(h[i]*h[2*deg-k-i] for i in range(deg-k+1,deg) if 0<=2*deg-k-i<=deg and 2*deg-k-i>deg-k)
        h[deg-k]=(D[2*deg-k]-t)*inv%p
    for x,_,_ in good: assert pow(pev(h,x,p),2,p)==pev(D,x,p)
    half=pow(2,-1,p)
    f=[(a+c)*half%p for a,c in zip(s,h)];g=[(a-c)*half%p for a,c in zip(s,h)]
    f,g=sorted([f,g])
    xs=sorted(x for x,v,w in R if pev(s,x,p)!=v)
    c=lambda v:','.join(map(str,v))
    return f'{p},{gain},{bias}|{c(f)}|{c(g)}|{c(xs)}'

@solver('Sequence Alignment')
def align(d):
    x=d['alignment.json'];a,b=x['first'],x['second'];S,D,I=x['substitution'],x['deletion'],x['insertion'];n,m=len(a),len(b)
    C=[[0]*(m+1) for _ in range(n+1)];O=[['']*(m+1) for _ in range(n+1)]
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m:continue
            L=[]
            if i<n:L.append((D[a[i]]+C[i+1][j],'D',i+1,j))
            if j<m:L.append((I[b[j]]+C[i][j+1],'I',i,j+1))
            if i<n and j<m:L.append((S[a[i]][b[j]]+C[i+1][j+1],'M',i+1,j+1))
            c,o,u,v=min(L);C[i][j]=c;O[i][j]=o
    i=j=0;r=''
    while (i,j)!=(n,m):
        o=O[i][j];r+=o;i+=o!='I';j+=o!='D'
    return f'{C[0][0]}|{r}'

@solver('Quiet Carrier: Overlapping Frames')
def carrier(d):
    x=d['receiver.json']
    sig=np.frombuffer(base64.b64decode(d['capture.i16']['base64']),'<i2').astype(float)
    pilot=np.frombuffer(base64.b64decode(d['pilot.i16']['base64']),'<i2').astype(float)
    def lengths(B,p,n):return np.array([B+(1 if (i+1)%p==0 else 0) for i in range(n)])
    tim=[]
    for B in x['base_candidates']:
        for p in x['extra_period_candidates']:
            L=lengths(B,p,len(pilot));w=np.repeat([(-1)**i for i in range(len(L))],L)[:len(pilot)]
            if np.array_equal(np.sign(pilot),w):tim.append((B,p))
    assert len(tim)==1,tim
    B,p=tim[0]
    sync=np.array([1 if c=='1' else -1 for c in x['sync']]);ns=len(sync);nbits=ns+x['payload_bytes']*14
    L=lengths(B,p,31*nbits);ends=np.concatenate([[0],np.cumsum(L)])
    codes=[np.array(c) for c in x['chip_candidates']]
    found=[]
    lo,hi=x['start_interval']
    for ci,c in enumerate(codes):
        tmpl=np.repeat(np.concatenate([s*c for s in sync]),L[:31*ns])
        for st in range(lo,hi+1):
            seg=sig[st:st+len(tmpl)]
            if len(seg)==len(tmpl):found.append((abs(seg@tmpl)/len(tmpl),ci,st,int(np.sign(seg@tmpl))))
    found.sort(reverse=True)
    res=set()
    for score,ci,st,pol in found[:12]:
        w=np.repeat(np.concatenate([codes[ci]]*nbits),L)
        seg=sig[st:st+len(w)]
        if len(seg)<len(w):continue
        prod=seg*w[:len(seg)]
        bits=[int(prod[ends[31*k]:ends[31*(k+1)]].sum()*pol>0) for k in range(nbits)]
        pay=bits[ns:];W=len(pay)//7;nib=[]
        for q in range(W):
            v=[pay[k*W+q] for k in range(7)];s=0
            for i in range(7):
                if v[i]:s^=i+1
            if s:v[s-1]^=1
            nib.append(v[2]<<3|v[4]<<2|v[5]<<1|v[6])
        out=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2))
        if zlib.crc32(out[:32])==int.from_bytes(out[32:36],'big'):res.add(out[:32].decode())
    assert len(res)==1,(res,found[:6])
    return res.pop()

@solver('Mixed Radix')
def radix(d):
    x=d['observations.json'];B=x['bases'];P=x['probes'];n=len(B)
    def dig(v):
        r=[]
        for b in B:r.append(v%b);v//=b
        return r
    D=[dig(v) for v,_ in P];perm=[]
    for j in range(n):
        sc=sorted(((sum(D[k][i]==P[k][1][j] for k in range(len(P))),i) for i in range(n)),reverse=True);perm.append(sc[0][1])
    assert sorted(perm)==list(range(n)),perm
    o=[0]*n
    for j,i in enumerate(perm):o[i]=x['target'][j]
    v=0;m=1
    for c,b in zip(o,B):v+=c*m;m*=b
    assert hashlib.sha256(str(v).encode()).hexdigest()==x['answer_sha256']
    return str(v)

@solver('Feedback Cell')
def cell(d):
    x=d['observations.json'];p=x['p'];P=x['probes'];cnt=collections.Counter()
    for (s,u,n),(t,v,m) in itertools.combinations(P,2):
        det=(s*v-t*u)%p
        if det:
            i=pow(det,-1,p);cnt[(n*v-m*u)*i%p,(s*m-t*n)*i%p]+=1
    a,b=cnt.most_common(1)[0][0];s=x['terminal']
    for u in x['inputs'][::-1]:s=(s-b*u)*pow(a,-1,p)%p
    assert hashlib.sha256(str(s).encode()).hexdigest()==x['answer_sha256']
    return str(s)

@solver('Composite Register')
def composite(d):
    x=d['observations.json'];p=x['p'];P=x['probes'];n=len(P[0][0]);rng=random.Random(9);M=[]
    for r in range(n):
        for it in range(20000):
            T=rng.sample(P,n+1)
            c=gauss([a+[1] for a,b in T],[b[r] for a,b in T],p)
            if c is None:continue
            if sum((sum(u*v for u,v in zip(c,a+[1])))%p!=b[r] for a,b in P)<=5:M.append(c);break
        else:raise ValueError('row')
    out=[]
    for y in x['target']:
        out+=gauss([r[:n] for r in M],[(y[i]-M[i][n])%p for i in range(n)],p)
    s=bytes(out).rstrip(b'\0').decode()
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256'],s
    return s

@solver('Congruence Matrix')
def congruence(d):
    x=d['observations.json'];rng=random.Random(10);vals=[0]*5;M=1
    for t in x['tables']:
        p=t['p'];R=t['rows'];found=set()
        for it in range(4000):
            T=rng.sample(R,5)
            c=gauss([r[:5] for r in T],[r[5] for r in T],p)
            if c is None:continue
            if sum(sum(u*v for u,v in zip(c,r[:5]))%p!=r[5]%p for r in R)==3:found.add(tuple(c))
        assert len(found)==1,found
        c=found.pop();inv=pow(M,-1,p)
        vals=[v+M*((ci-v)*inv%p) for v,ci in zip(vals,c)];M*=p
    s=','.join(map(str,vals))
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']
    return s

@solver('Drift Register')
def drift(d):
    x=d['clock-register.json'];lo,hi=x['bias_bounds'];pl,ph=x['step_period_bounds'];par={}
    for dev in sorted({c['device'] for c in x['calibration']}):
        C=[c for c in x['calibration'] if c['device']==dev];sols=[]
        for g in x['gain_options']:
            for p in range(pl,ph+1):
                b,k=collections.Counter(c['raw']-g*c['reference']-c['reference']//p for c in C).most_common(1)[0]
                if k==len(C)-x['bad_per_device'] and lo<=b<=hi:sols.append((g,b,p))
        assert len(sols)==1,sols;par[dev]=sols[0]
    ev=[]
    for e in x['events']:
        g,b,p=par[e['device']];f=lambda t:g*t+b+t//p
        l,h=-10**9,10**9
        while l<h:
            m=(l+h)//2
            if f(m)<e['raw']:l=m+1
            else:h=m
        assert f(l)==e['raw'];ev.append((l,e['id']))
    ev.sort()
    return ','.join(i for t,i in ev)+'|'+';'.join(f"{k}:{g},{b},{p}" for k,(g,b,p) in sorted(par.items()))

@solver('Weighted Syntax')
def syntax(d):
    x=d['parse.json'];T=x['terminals'];n=len(T);best={}
    for i,t in enumerate(T):
        best[i,i+1]={A:(c[t],f'{A}({t})') for A,c in x['leaf_costs'].items()}
    for l in range(2,n+1):
        for i in range(n-l+1):
            j=i+l;D={}
            for k in range(i+1,j):
                for A,B,C,c in x['rules']:
                    if B in best[i,k] and C in best[k,j]:
                        u,v=best[i,k][B],best[k,j][C];cand=(c+u[0]+v[0],f'{A}({u[1]},{v[1]})')
                        if A not in D or cand<D[A]:D[A]=cand
            best[i,j]=D
    c,s=best[0,n][x['root']]
    return f'{c}|{s}'

@solver('Carry Cipher')
def carry(d):
    x=d['observations.json'];p=x['p'];res=set()
    def dec(y,a,b,S):
        out=[];ia=pow(a,-1,p)
        for v in y:
            u=(v-b-S)*ia%p;out.append(u);S=(3*S+5*u+v)%p
        return out
    X,Y=x['probes'][0]
    for a in range(1,p):
        c=(Y[0]-a*X[0])%p
        for S in range(p):
            b=(c-S)%p
            if dec(Y,a,b,S)==X and all(dec(v,a,b,S)==u for u,v in x['probes']):res.add((a,b,S))
    out={bytes(dec(x['target'],*r)).decode('latin1') for r in res}
    out=[s for s in out if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']]
    assert len(out)==1
    return out[0]

def stereo(v):
    w=wave.open(io.BytesIO(base64.b64decode(v['base64'])));assert w.getsampwidth()==2 and w.getnchannels()==2
    a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2)
    return (a[:,0]-a[:,1])/2,w.getframerate()

@solver('Phantom Choir: Detuned Pilot')
def choir(d):
    c=d['receiver-card.json'];pil,sr=stereo(d['pilot.wav']);main,_=stereo(d['receiver.wav'])
    nz=np.flatnonzero(np.abs(pil)>0);cuts=np.flatnonzero(np.diff(nz)>30)
    st=[nz[0]]+[nz[i+1] for i in cuts];en=[nz[i] for i in cuts]+[nz[-1]]
    lens=[b-a+1 for a,b in zip(st,en)];assert len(lens)==2,lens
    nom=c['nominal_pilot_samples'];r=[l/n for l,n in zip(lens,nom)]
    scale=sum(lens)/sum(nom);durs=[n*scale for n in nom]
    print('  pilot',lens,r,scale,len(main))
    al=c['alphabet'];sync=c['sync'];n=len(sync)+c['payload_symbols']+7
    lo,hi=c['low_nominal_hz'],c['high_nominal_hz']
    F=np.array(lo+hi)/scale
    def sym(a,b):
        seg=main[a:b];t=np.arange(len(seg))/sr
        v=np.abs(np.exp(-2j*np.pi*np.outer(F,t))@seg)
        i=int(np.argmax(v[:4]));j=int(np.argmax(v[4:]))
        return al[i*8+j]
    res=set()
    for first in (0,1):
        off=np.rint(np.cumsum([0]+[durs[(i+first)%2] for i in range(n)])).astype(int)
        for s0 in range(c['start_interval'][0],c['start_interval'][1]+1,8):
            if s0+off[-1]>len(main)+8:break
            if any(sym(s0+off[i],s0+off[i+1])!=sync[i] for i in range(len(sync))):continue
            s=''.join(sym(s0+off[i],s0+off[i+1]) for i in range(n))
            msg=s[len(sync):-7];crc=0
            for ch in s[-7:]:crc=crc*32+al.index(ch)
            if crc==zlib.crc32(msg.encode()):res.add(msg)
    assert len(res)==1,res
    return res.pop()

def gfm(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1
        if a&256:a^=0x11b
        b>>=1
    return r
GFT=[[gfm(a,b) for b in range(256)] for a in range(256)]
GFI=[0]+[GFT[a].index(1) for a in range(1,256)]
def gfgauss(A,b):
    n=len(A[0]);M=[r+[v] for r,v in zip(A,b)]
    for c in range(n):
        piv=next((r for r in range(c,len(M)) if M[r][c]),None)
        if piv is None:return None
        M[c],M[piv]=M[piv],M[c];i=GFI[M[c][c]];M[c]=[GFT[i][v] for v in M[c]]
        for r in range(len(M)):
            if r!=c and M[r][c]:
                f=M[r][c];M[r]=[u^GFT[f][v] for u,v in zip(M[r],M[c])]
    return [M[i][n] for i in range(n)]
def gfdot(c,a):
    r=0
    for u,v in zip(c,a):r^=GFT[u][v]
    return r

@solver('Extension Field Bus')
def extbus(d):
    x=d['observations.json'];P=x['probes'];n=len(P[0][0]);rng=random.Random(11);M=[]
    for r in range(n):
        for it in range(20000):
            T=rng.sample(P,n+1)
            c=gfgauss([a+[1] for a,b in T],[b[r] for a,b in T])
            if c is None:continue
            if sum(gfdot(c,a+[1])!=b[r] for a,b in P)<=11:M.append(c);break
        else:raise ValueError('row')
    out=[]
    for y in x['target']:
        out+=gfgauss([r[:n] for r in M],[y[i]^M[i][n] for i in range(n)])
    s=bytes(out).rstrip(b'\0').decode()
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256'],s
    return s

@solver('Numbered Shares')
def shares(d):
    x=d['observations.json'];p=x['p']
    pos={((v*v+17*v+9)%p,(v**3+3*v)%p):v for v in range(1,101)}
    R=[(pos[a,b],y) for a,b,y in x['shares']];rng=random.Random(12)
    for it in range(20000):
        T=rng.sample(R,12)
        c=gauss([[pow(v,i,p) for i in range(12)] for v,_ in T],[y for _,y in T],p)
        if c is None:continue
        s=','.join(map(str,c))
        if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
        if sum(pev(c,v,p)==y for v,y in R)>=len(R)-9:raise ValueError(s)
    raise ValueError('none')

@solver('Overlapping Export')
def overlap(d):
    x=d['observations.json'];src={}
    for start,rot,cells in x['records']:
        for j in range(16):
            v=cells[(j-rot)%16];k=(start+j)%101
            assert src.setdefault(k,v)==v
    s=','.join(str(src[i%101]) for i in x['indices'])
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']
    return s

import heapq
@solver('Locked Circuit: Clockwork Labyrinth')
def maze(d):
    x=d['labyrinth.json'];G=x['rows'];lim=x['time_limit']
    start,=[(r,c) for r,l in enumerate(G) for c,ch in enumerate(l) if ch=='S']
    Q=[(0,'',start[0],start[1],0,0,0)];seen=set()
    while Q:
        t,s,r,c,k,o,b=heapq.heappop(Q)
        key=(r,c,k,o,b,t%5)
        if key in seen:continue
        seen.add(key)
        if G[r][c]=='X':return f'{t}|{s}'
        for mv,dr,dc in (('D',1,0),('L',0,-1),('R',0,1),('U',-1,0),('W',0,0)):
            nr,nc=r+dr,c+dc;nk,no,nb=k,o,b
            if mv=='W':nt=t+1
            else:
                if not(0<=nr<len(G) and 0<=nc<len(G[nr])):continue
                ch=G[nr][nc]
                if ch=='#':continue
                nt=t+(3 if ch=='~' else 1)
                if ch in 'abc':nk|=1<<'abc'.index(ch)
                elif ch in 'ABC':
                    i='ABC'.index(ch)
                    if not o>>i&1:
                        if not k>>i&1:continue
                        no|=1<<i
                elif ch in '1234':nb^=1<<(int(ch)-1)
                elif ch=='!' and b!=15:continue
                elif ch=='%' and b&5!=5:continue
                elif ch=='?' and nt%5 not in(0,1):continue
                elif ch=='X' and not(k==7 and o==7 and b==15):continue
            if nt<=lim:heapq.heappush(Q,(nt,s+mv,nr,nc,nk,no,nb))
    raise ValueError('nopath')

@solver('Trajectory Forge')
def forge(d):
    x=d['tracks.json'];x0,y0=x['anchored_position'];vl,vh=x['velocity_bounds'];al,ah=x['acceleration_bounds']
    F=[(f['tick'],{tuple(p) for p in f['points']}) for f in x['frames']]
    sols=[]
    for vx in range(vl,vh+1):
     for vy in range(vl,vh+1):
      for ax in range(al,ah+1):
       for ay in range(al,ah+1):
        pts=[]
        for t,S in F:
            q=(x0+vx*t+ax*t*(t-1)//2,y0+vy*t+ay*t*(t-1)//2)
            if q not in S:break
            pts.append((t,q))
        else:sols.append(((x0,y0,vx,vy,ax,ay),sorted(pts)))
    assert len(sols)==1,len(sols)
    p,pts=sols[0]
    return ','.join(map(str,p))+'|'+';'.join(f'{a},{b}' for t,(a,b) in pts)

@solver('Two Half-Rounds')
def half(d):
    x=d['observations.json'];P=x['probes']
    for sh in (4,0):
        sp=lambda v:((v>>sh)&15,(v>>(4-sh))&15)
        F=[collections.Counter() for _ in range(16)];G=[collections.Counter() for _ in range(16)]
        for a,b in P:
            L,R=sp(a);L2,R2=sp(b);F[R][L^L2]+=1;G[L2][R^R2]+=1
        if not all(F) or not all(G):continue
        f=[c.most_common(1)[0][0] for c in F];g=[c.most_common(1)[0][0] for c in G]
        out=[]
        for v in x['target']:
            L2,R2=sp(v);R=R2^g[L2];L=L2^f[R];out.append((L<<sh)|(R<<(4-sh)))
        s=bytes(out).decode('latin1')
        if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
    raise ValueError('none')

@solver('Stripe Morgue')
def stripe(d):
    c=d['rack-card.json'];p=c['field'];k=c['degree']+1;t=c['classification_tag_bytes'];cols=c['value_columns']
    G=collections.defaultdict(list)
    for name,v in d.items():
        if not name.startswith('shards/'):continue
        b=base64.b64decode(v['base64']);sid=name.split('/')[1].rsplit('.',1)[0]
        G[b[:t]].append((sid,b[t],[int.from_bytes(b[t+1+2*i:t+3+2*i],'big') for i in range(cols)]))
    rng=random.Random(13);chunks={};bad=[]
    for tag,S in G.items():
        for it in range(20000):
            T=rng.sample(S,k);A=[[pow(x,i,p) for i in range(k)] for _,x,_ in T]
            c0=gauss(A,[v[0] for _,_,v in T],p)
            if c0 is None:continue
            good=[s for s in S if pev(c0,s[1],p)==s[2][0]]
            if len(good)!=len(S)-c['corrupt_per_group']:continue
            coef=[gauss(A,[v[j] for _,_,v in T],p) for j in range(cols)]
            if all(pev(coef[j],x,p)==v[j] for _,x,v in good for j in range(cols)):break
        else:raise ValueError(('group',len(S)))
        bad+=[s[0] for s in S if s not in good]
        fr=bytes(coef[j][i] for i in range(k) for j in range(cols))
        idx,L=fr[0],fr[1];assert zlib.crc32(fr[:2+L])==int.from_bytes(fr[2+L:6+L],'big')
        chunks[idx]=fr[2:2+L].decode()
    assert sorted(chunks)==list(range(len(chunks)))
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))

@solver('Subset Transcript')
def subset(d):
    x=d['observations.json'];W=x['weights'];n=len(W);h=n//2
    def half(lo,hi):
        L=[(0,0,())]
        for i in range(lo,hi):L+=[(s+W[i],c+1,I+(i,)) for s,c,I in L]
        return L
    R=collections.defaultdict(list)
    for s,c,I in half(h,n):R[s,c].append(I)
    res=set()
    for s,c,I in half(0,h):
        for J in R.get((x['sum']-s,15-c),()):
            K=I+J
            if sum((i+1)**3 for i in K)==x['check']:res.add(','.join(map(str,K)))
    res=[r for r in res if hashlib.sha256(r.encode()).hexdigest()==x['answer_sha256']]
    assert len(res)==1
    return res[0]

@solver('Glass Orchard: False Plates')
def orchard(d):
    card=next(v for k,v in d.items() if k.endswith('.json'))
    def bmp(v):
        b=base64.b64decode(v['base64']);w=int.from_bytes(b[18:22],'little');h=int.from_bytes(b[22:26],'little',signed=True)
        assert b[28]==24
        a=np.frombuffer(b,np.uint8,offset=int.from_bytes(b[10:14],'little')).reshape(abs(h),(w*3+3)//4*4)[:,:w*3].reshape(abs(h),w,3)
        return a[::-1] if h>0 else a
    frames=set()
    for n in range(4):
        e=bmp(d[f'plate-{n}-exposed.bmp']);r=bmp(d[f'plate-{n}-reference.bmp'])
        P=[[(int(a),int(b)) for b,a in zip(*np.where((r==np.array(c)).all(2)))] for c in card['fiducial_bgr']]
        for o,p,q in itertools.product(*P):
            u=(p[0]-o[0],p[1]-o[1]);v=(q[0]-o[0],q[1]-o[1])
            if 0 not in u or 0 not in v or u[0]*v[0]+u[1]*v[1] or abs(sum(u))!=abs(sum(v)) or not sum(u):continue
            pts=[(o[0]+x*u[0]+y*v[0],o[1]+x*u[1]+y*v[1],x,y) for y in range(1,16) for x in range(1,16)]
            if not all(0<=a<r.shape[1] and 0<=b<r.shape[0] for a,b,_,_ in pts):continue
            for c in range(3):
                bits=[int(e[b,a,(x+2*y+c)%3]^r[b,a,(x+2*y+c)%3])&1 for a,b,x,y in pts]
                f=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                if f[1]==20 and f[0]<3 and zlib.crc32(f[:22])==int.from_bytes(f[22:],'big'):frames.add(f[:22])
    res=set()
    for t in itertools.product(*[[f[2:] for f in frames if f[0]==i] for i in range(3)]):
        s=b''.join(t)
        if zlib.crc32(s)==card['combined_crc32']:res.add(s.decode())
    assert len(res)==1,(len(frames),res)
    return res.pop()

@solver('Residue Chronicle')
def residue(d):
    cap={r['channel']:r['captured'] for r in d['captures.json']['records']};x=d['captures.json'];R=[]
    for ch in d['channel-calibration.json']['channels']:
        p=ch['modulus'];cnt=collections.Counter()
        for (a,b),(c,e) in itertools.combinations(ch['test_vectors'],2):
            if (a-c)%p:
                g=(b-e)*pow(a-c,-1,p)%p;cnt[g,(b-g*a)%p]+=1
        g,b=cnt.most_common(1)[0][0]
        R.append((ch['channel'],p,(cap[ch['channel']]-b)*pow(g,-1,p)%p))
    for bad in itertools.combinations(range(len(R)),x['faults']):
        v,M=0,1
        for i,(_,p,r) in enumerate(R):
            if i in bad:continue
            v+=M*((r-v)*pow(M,-1,p)%p);M*=p
        if v<(1<<x['bit_limit']) and hashlib.sha256(v.to_bytes(19,'big')).hexdigest()==x['sha256']:
            return f"{v}|{','.join(sorted(R[i][0] for i in bad))}"
    raise ValueError('none')

@solver('Reservoir Relay')
def reservoir(d):
    x=d['reservoir.json'];n=x['nodes'];need=x['demand'];G=[[] for _ in range(n)];E=[]
    for i,u,v,c,w in x['edges']:
        e=[v,c,w,None];r=[u,0,-w,e];e[3]=r;G[u].append(e);G[v].append(r);E.append((i,e,c))
    total=0
    while need:
        dist=[10**18]*n;dist[0]=0;par=[None]*n
        for _ in range(n):
            for u in range(n):
                for e in G[u]:
                    if e[1] and dist[u]+e[2]<dist[e[0]]:dist[e[0]]=dist[u]+e[2];par[e[0]]=e
        f=need;v=n-1
        while v:f=min(f,par[v][1]);v=par[v][3][0]
        v=n-1
        while v:par[v][1]-=f;par[v][3][1]+=f;v=par[v][3][0]
        need-=f;total+=f*dist[n-1]
    return f"{total}|"+','.join(f'{i}:{c-e[1]}' for i,e,c in sorted(E,key=lambda t:t[0]) if c-e[1])

@solver('Relative Datum')
def datum(d):
    C=d['relative-control.json'];B=d['beacon-ranges.json'];frames=C['frames']
    Ms=[]
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1,-1),repeat=3):
            for s in C['scales']:Ms.append((perm,sg,s))
    app=lambda T,l:tuple(T[0][2]*T[0][1][i]*l[T[0][0][i]]+T[1][i] for i in range(3))
    known={C['global_frame']:(((0,1,2),(1,1,1),1),(0,0,0))}
    while len(known)<len(frames):
        best=None
        for f in frames:
            if f in known:continue
            pts=[]
            for t in C['ties']:
                if t['a']==f and t['b'] in known:pts.append((t['a_local'],app(known[t['b']],t['b_local'])))
                if t['b']==f and t['a'] in known:pts.append((t['b_local'],app(known[t['a']],t['a_local'])))
            if not pts:continue
            for M in Ms:
                cnt=collections.Counter()
                for l,g in pts:
                    q=app((M,(0,0,0)),l);cnt[tuple(a-b for a,b in zip(g,q))]+=1
                t,c=cnt.most_common(1)[0]
                if best is None or c>best[0]:best=(c,f,(M,t))
        assert best[0]>=8,best
        known[best[1]]=best[2]
    badt=sorted(t['id'] for t in C['ties'] if app(known[t['a']],t['a_local'])!=app(known[t['b']],t['b_local']))
    pairs={(t['a'],t['b']) for t in C['ties']};assert len(badt)==len(C['ties'])-len(pairs)*C['genuine_per_pair'],len(badt)
    S=[(s['id'],app(known[s['frame']],s['local']),s['squared_range']) for s in B['stations']]
    lo,hi=B['bounds'];rng=random.Random(14);P=2147483647
    dist=lambda g,b:sum((a-c)**2 for a,c in zip(g,b))
    found={}
    for it in range(20000):
        T=rng.sample(S,4);g0,r0=T[0][1],T[0][2];A=[];v=[]
        for _,g,r in T[1:]:
            A.append([2*(g[i]-g0[i])%P for i in range(3)]);v.append((sum(a*a for a in g)-sum(a*a for a in g0)-r+r0)%P)
        c=gauss(A,v,P)
        if c is None:continue
        c=tuple(u if u<P//2 else u-P for u in c)
        if not all(lo<=u<=hi for u in c):continue
        n=sum(dist(g,c)==r for _,g,r in S)
        if n>=10:found[c]=n
    good=[c for c,n in found.items() if n==B['genuine_ranges']];assert len(good)==1,found
    b=good[0]
    badr=sorted(i for i,g,r in S if dist(g,b)!=r)
    assert len(badr)==len(S)-B["genuine_ranges"]
    return f"{b[0]},{b[1]},{b[2]}|{','.join(badt)}|{','.join(badr)}"

@solver('Polyform Foundry')
def foundry(d):
    x=d['foundry.json'];W,H_=x['width'],x['height'];holes={tuple(h) for h in x['holes']}
    cells={(a,b) for a in range(W) for b in range(H_)}-holes
    anchors={k:tuple(v) for k,v in x['anchors'].items()}
    place=collections.defaultdict(list)
    for pid,sh in x['pieces'].items():
        orients=set()
        for swap in (0,1):
            for sx in (1,-1):
                for sy in (1,-1):
                    t=[((b if swap else a)*sx,(a if swap else b)*sy) for a,b in sh]
                    mx=min(a for a,b in t);my=min(b for a,b in t)
                    orients.add(frozenset((a-mx,b-my) for a,b in t))
        for o in orients:
            for dx in range(W):
                for dy in range(H_):
                    s=frozenset((a+dx,b+dy) for a,b in o)
                    if s<=cells and anchors[pid] in s and not any(anchors[q] in s for q in anchors if q!=pid):
                        place[pid].append(s)
    assert sum(len(s) for s in x['pieces'].values())==len(cells)
    bycell=collections.defaultdict(list)
    for pid,L in place.items():
        for s in L:
            for c in s:bycell[c].append((pid,s))
    sols=[]
    def go(free,used,sel):
        if len(sols)>1:return
        if not free:sols.append(dict(sel));return
        best=None
        for c in free:
            L=[(p,s) for p,s in bycell[c] if p not in used and s<=free]
            if best is None or len(L)<len(best):best=L
            if len(L)<=1:break
        for p,s in best:
            sel[p]=s;go(free-s,used|{p},sel);del sel[p]
    go(frozenset(cells),frozenset(),{})
    assert len(sols)==1,len(sols)
    return '|'.join(f"{p}:"+','.join(f'{a}.{b}' for a,b in sorted(s,key=lambda c:(c[1],c[0]))) for p,s in sorted(sols[0].items()))

@solver('Copper Ledger: Split Settlement')
def ledger(d):
    b=d['balances.json'];c=d['clearing.json'];m=d['merchant.json'];rates=c['rates']
    def dedupe(L):
        r={}
        for e in L:
            assert r.setdefault(e['id'],e)==e
        return list(r.values())
    off={}
    for t in {q['terminal'] for q in c['clock_calibration']}:
        off[t]=collections.Counter(q['raw']-q['trusted'] for q in c['clock_calibration'] if q['terminal']==t).most_common(1)[0][0]
    conv=lambda a,r:(2*rates[r][0]*a+rates[r][1])//(2*rates[r][1])
    pays=dedupe(m['events']);cr=dedupe(c['credits']);ref=dedupe(m['refunds'])
    G=collections.defaultdict(lambda:([],[]))
    for p in pays:G[p['terminal'],p['auth'],p['rate'],conv(p['minor'],p['rate'])][0].append(p)
    for q in cr:G[q['terminal'],q['auth'],q['rate'],q['settled_minor']][1].append(q)
    match={};bal=dict(b['opening'])
    for k,(P,Q) in G.items():
        P.sort(key=lambda p:p['time']);Q.sort(key=lambda q:q['raw_time'])
        assert len(P)==len(Q),(k,P,Q)
        for p,q in zip(P,Q):
            assert q['raw_time']-off[q['terminal']]-p['time'] in (0,1),(p,q)
            match[p['id']]=(p,q);bal[p['source']]-=p['minor'];bal[q['destination']]+=q['settled_minor']
    for r in ref:
        p,q=match[r['payment']];bal[p['source']]+=r['minor'];bal[q['destination']]-=conv(r['minor'],p['rate'])
    out=[f"{a}:{b['reported_close'][a]-bal[a]}" for a in sorted(bal) if b['reported_close'][a]!=bal[a]]
    assert len(out)==11,len(out)
    return ','.join(out)

@solver('Adjacent Powers')
def adjacent(d):
    x=d['observations.json'];p={}
    for _,a,b in x['probes']:assert p.setdefault(a,b)==b
    inv={v:k for k,v in p.items()}
    s=','.join(str(inv[t]) for t in x['target'])
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']
    return s

@solver('Broken Telegraph: Lost Codebook')
def telegraph(d):
    x=d['telegraph.json'];L=x['partial_lengths'];missing=sorted(k for k,v in L.items() if v is None)
    tx=[int(c) for c in x['transmitted_bits']];N=len(tx);n=x['lanes'];res=set()
    pos=[i for l in range(n) for i in range(l,N,n)]
    bursts=[[(s,l) for l in x['burst_lengths'] for s in range(a,b-l+1)] for a,b in x['burst_windows']]
    for assign in set(itertools.permutations(x['erased_length_multiset'])):
        T={**L,**dict(zip(missing,assign))};code={};c=0;prev=0
        for ln,ch in sorted((v,k) for k,v in T.items()):
            c<<=ln-prev;prev=ln
            if c>=1<<ln:break
            code[format(c,f'0{ln}b')]=ch;c+=1
        if len(code)!=len(T):continue
        for combo in itertools.product(*bursts):
            t=tx[:]
            for s,l in combo:
                for i in range(s,s+l):t[i]^=1
            bits=[0]*N
            for i,p in enumerate(pos):bits[p]=t[i]
            out='';cur=''
            for b in bits:
                cur+='01'[b]
                if cur in code:
                    out+=code[cur];cur=''
                    if len(out)>x['plaintext_length']:break
                elif len(cur)>8:break
            if not cur and len(out)==x['plaintext_length'] and zlib.crc32(out.encode())==x['crc32']:
                res.add(out+'|'+','.join(f'{s}:{l}' for s,l in combo)+'|'+','.join(f'{k}:{T[k]}' for k in missing))
    assert len(res)==1,res
    return res.pop()

@solver('Root Register')
def roots(d):
    x=d['observations.json'];p=x['p'];v=np.arange(p,dtype=np.int64)
    for co in (x['coefficients'],x['coefficients'][::-1]):
        r=np.zeros(p,np.int64)
        for c in co:r=(r*v+c)%p
        s=','.join(map(str,np.flatnonzero(r==0).tolist()))
        if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
    raise ValueError('roots')

@solver('Serpentine Film')
def film(d):
    x=d['observations.json']
    for par in (1,0):
      for useodd in (1,0):
        img={}
        for y,px,m in x['rows']:
            row=[v^((m^17) if useodd else m) for v in px]
            if y%2==par:row=row[::-1]
            img[y]=row
        flat=[v for y in sorted(img) for v in img[y]]
        al=x['alphabet']
        try:s=''.join(al[flat[i]] for i in x['indices'])
        except IndexError:continue
        if hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']:return s
    raise ValueError('film')

@solver('Binary Lattice')
def lattice(d):
    x=d['binary-calibration.json'];w=x['width'];T=x['traces'];a=np.array([t[0] for t in T]);b=np.array([t[1] for t in T]);rows=[];const=0
    for k in range(w):
        f=np.zeros(1<<w,np.int32);np.add.at(f,a,1-2*((b>>k)&1))
        h=1
        while h<(1<<w):
            f=f.reshape(-1,2*h);u=f[:,:h].copy();v=f[:,h:].copy();f[:,:h]=u+v;f[:,h:]=u-v;h*=2
        f=f.reshape(-1);m=int(np.argmax(np.abs(f)));assert (len(T)-abs(f[m]))//2<=x['max_faults_per_output_bit']
        rows.append(m);const|=int(f[m]<0)<<k
    n=1<<w;X=np.arange(n,dtype=np.int64);Y=np.full(n,const,np.int64)
    for k,m in enumerate(rows):
        par=X&m
        for s in (16,8,4,2,1):par^=par>>s
        Y^=(par&1)<<k
    inv=np.full(n,-1);inv[Y]=X;assert (inv>=0).all()
    return ','.join(f'{inv[c]:05x}' for c in x['capture'])

@solver('Black Pendulum: Phantom Clock')
def pendulum(d):
    x=d['sensor.json'];imp=x['impulses'];N=len(imp);R=x['readings'];res=[]
    xl,xh=x['initial_x_bounds'];vl,vh=x['initial_v_bounds'];kl,kh=x['clock_shifts']
    need=len(R)-x['corrupt_count']
    for dv in range(x['divisors'][0],x['divisors'][1]+1):
        for fv in range(x['final_velocity_bounds'][0],x['final_velocity_bounds'][1]+1):
            p=x['final_position'];v=fv;X=[p]
            for t in range(N-1,-1,-1):
                q=p-v;v=v-imp[t]+q//dv;p=q;X.append(p)
            if not(xl<=p<=xh and vl<=v<=vh):continue
            X.reverse()
            for k in range(kl,kh+1):
                if not all(0<=r['tick']+k+1<=N for r in R):continue
                for g in x['gain_options']:
                    b,c=collections.Counter(r['sensor']-g*X[r['tick']+k+1] for r in R).most_common(1)[0]
                    if c==need and x['bias_bounds'][0]<=b<=x['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r in R if r['sensor']!=g*X[r['tick']+k+1]+b)
                        res.append(f"{p},{v},{dv},{fv},{k},{g},{b}|{','.join(map(str,bad))}")
    assert len(res)==1,res
    return res[0]

@solver('Integer Lifts')
def lifts(d):
    x=d['observations.json'];v=[int(t) for t in x['terminal']]
    for i,j,c in x['operations'][::-1]:
        assert i!=j;v[i]-=c*v[j]**2
    s=','.join(map(str,v));assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256']
    return s

@solver('Exponent Ledger')
def exponent(d):
    x=d['observations.json'];p=x['p'];E=[]
    for b,y in x['calibration']:
        E.append(next(e for e in range(1,65536,2) if pow(b,e,p)==y))
    s=''.join(chr(pow(t,pow(E[j%8],-1,p-1),p)) for j,t in enumerate(x['target']))
    assert hashlib.sha256(s.encode()).hexdigest()==x['answer_sha256'],s
    return s

@solver('Trellis Echo')
def trellis(d):
    c=d['capture.json'];T=d['known-experiments.json']['training']
    X=[];Y=[]
    for t in T:
        h=0
        for i,b in enumerate(t['input']):
            x=(h<<1)|int(b);h=x&15;X.append(x);Y.append([int(v) for v in t['output'][3*i:3*i+3]])
    par=lambda v:bin(v).count('1')&1
    M=[];P=[]
    for ch in range(3):
        sc=[]
        for m in range(1,32):
            diff=sum(par(x&m)^y[ch] for x,y in zip(X,Y));sc.append((min(diff,len(X)-diff),m,int(diff>len(X)/2)))
        sc.sort();assert sc[0][0]<sc[1][0];M.append(sc[0][1]);P.append(sc[0][2])
    enc=c['encoded'];n=len(enc)//3;out=[[par(x&M[k])^P[k] for k in range(3)] for x in range(32)]
    cost=[0]+[10**9]*15;back=[]
    for i in range(n):
        r=[int(v) for v in enc[3*i:3*i+3]];new=[10**9]*16;bp=[None]*16
        for h in range(16):
            for b in (0,1):
                if i>=n-c['tail_bits'] and b:continue
                x=(h<<1)|b;v=cost[h]+sum(u!=w for u,w in zip(out[x],r))
                if v<new[x&15]:new[x&15]=v;bp[x&15]=(h,b)
        cost=new;back.append(bp)
    h=0;bits=[]
    for bp in back[::-1]:h,b=bp[h];bits.append(b)
    bits=bits[::-1][:n-c['tail_bits']]
    by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
    assert len(by)==c['payload_bytes'] and zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'),by
    return by[:-4].decode()+'|'+','.join(map(str,M))+'|'+''.join(map(str,P))

@solver('Ivory Mosaic: Missing Runs')
def nonogram(d):
    from ortools.sat.python import cp_model
    x=d['damaged-clues.json'];n=x['size'];m=cp_model.CpModel()
    g=[[m.NewBoolVar(f'{r}_{c}') for c in range(n)] for r in range(n)]
    def line(cells,clue):
        trans=[];s=0;trans.append((0,0,0))
        for i,r in enumerate(clue['runs']):
            if i:
                trans.append((s,0,s+1));s+=1;trans.append((s,0,s))
            if r is None:
                trans.append((s,1,s+1));s+=1;trans.append((s,1,s))
            else:
                for _ in range(r):trans.append((s,1,s+1));s+=1
        trans.append((s,0,s+1));trans.append((s+1,0,s+1))
        # drop duplicate zero loop on the start state
        trans=list(dict.fromkeys(trans))
        m.AddAutomaton(cells,0,[s,s+1],trans)
        m.Add(sum(cells)==clue['total'])
    for i in range(n):
        line(g[i],x['rows'][i]);line([g[r][i] for r in range(n)],x['columns'][i])
    h=n//2
    for q,(r0,c0) in zip(x['quadrants'],((0,0),(0,h),(h,0),(h,h))):
        m.Add(sum(g[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h))==q)
    m.Add(sum(g[i][i] for i in range(n))==x['diagonals'][0]);m.Add(sum(g[i][n-1-i] for i in range(n))==x['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.num_workers=16;s.parameters.max_time_in_seconds=500
    st=s.Solve(m);assert st in(cp_model.OPTIMAL,cp_model.FEASIBLE),st
    return ''.join(str(s.Value(v)) for r in g for v in r)

@solver('Cipher Cages')
def cages(d):
    from ortools.sat.python import cp_model
    x=d['cages.json'];n=x['size'];m=cp_model.CpModel()
    g=[m.NewIntVar(1,n,str(i)) for i in range(n*n)]
    for i in range(n):m.AddAllDifferent(g[i*n:i*n+n]);m.AddAllDifferent(g[i::n])
    for c in x['cages']:m.Add(sum(g[i] for i in c['cells'])==c['sum'])
    for i,v in x['givens']:m.Add(g[i]==v)
    s=cp_model.CpSolver();assert s.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(s.Value(v)) for v in g)

@solver('Twofold Inventory')
def inventory(d):
    x=d['inventory.json'];parts=[]
    for cl,k in enumerate(x['class_counts']):
        it=[i for i in x['items'] if i['class']==cl]
        C=list(itertools.combinations(it,k))
        parts.append((np.array([sum(i['mass'] for i in c) for c in C],np.int64),np.array([sum(i['flux'] for i in c) for c in C],np.int64),C))
    def size(S):
        r=1
        for i in S:r*=len(parts[i][2])
        return r
    n=len(parts)
    left=min((S for k in range(n+1) for S in itertools.combinations(range(n),k)),key=lambda S:max(size(S),size([i for i in range(n) if i not in S])))
    right=[i for i in range(n) if i not in left]
    print('  mitm',size(left),size(right))
    assert max(size(left),size(right))<6e7
    def combine(S):
        a=np.zeros(1,np.int64);b=np.zeros(1,np.int64)
        for i in S:
            a=np.add.outer(a,parts[i][0]).ravel();b=np.add.outer(b,parts[i][1]).ravel()
        return a,b
    la,lb=combine(left);ra,rb=combine(right);o=np.argsort(ra,kind='stable');rs=ra[o]
    need=x['total_mass']-la;lo=np.searchsorted(rs,need);
    hit=np.flatnonzero((lo<len(rs))&(rs[np.minimum(lo,len(rs)-1)]==need));sols=[]
    for i in hit:
        j=lo[i]
        while j<len(rs) and rs[j]==need[i]:
            if lb[i]+rb[o[j]]==x['total_flux']:sols.append((i,o[j]))
            j+=1
    assert len(sols)==1,len(sols)
    ids=[]
    for S,idx in zip((left,right),sols[0]):
        idx=int(idx);dims=[len(parts[i][2]) for i in S]
        for i,k in zip(S,np.unravel_index(idx,dims) if dims else []):ids+=[t['id'] for t in parts[i][2][int(k)]]
    return ','.join(sorted(ids))

def within2(a,b):
    prev={j:j for j in range(0,3) if j<=len(b)}
    for i in range(1,len(a)+1):
        cur={}
        for j in range(max(0,i-2),min(len(b),i+2)+1):
            v=i if j==0 else min(prev.get(j-1,9)+(a[i-1]!=b[j-1]),prev.get(j,9)+1,cur.get(j-1,9)+1)
            cur[j]=v
        prev=cur
    return prev.get(len(b),9)<=2

@solver('Scarred Inscription')
def inscription(d):
    x=d['inscriptions.json'];al=x['alphabet'];n=x['original_length'];out={}
    for r in x['records']:
        found=set()
        for cp in r['copies']:
            if len(cp)==n+1:bases={cp[:i]+cp[i+1:] for i in range(len(cp))}
            elif len(cp)==n-1:bases={cp[:i]+c+cp[i:] for i in range(n) for c in al}
            else:raise ValueError(len(cp))
            for b in bases:
                bb=b.encode();a=bytearray(bb)
                for i in range(n):
                    o=a[i]
                    for c in al.encode():
                        a[i]=c
                        if zlib.crc32(a)==r['crc32']:
                            s=a.decode()
                            if all(within2(s,q) for q in r['copies']):found.add(s)
                    a[i]=o
            if found:break
        assert len(found)==1,found
        out[r['index']]=found.pop()
    return ''.join(out[i] for i in sorted(out))

@solver('Rotated Bit Bus')
def bitbus(d):
    x=d['observations.json'];P=x['probes']
    X=np.array([[(a>>i)&1 for i in range(32)] for a,b in P]);Y=np.array([[(b>>i)&1 for i in range(32)] for a,b in P]);m=[]
    for j in range(32):
        s=(X^Y[:,j:j+1]).sum(0);sc=np.minimum(s,len(P)-s);i=int(np.argmin(sc));m.append((i,int(s[i]>len(P)/2)))
    assert len({i for i,_ in m})==32
    out=b''
    for y in x['target']:
        w=0
        for j,(i,inv) in enumerate(m):w|=(((y>>j)&1)^inv)<<i
        out+=w.to_bytes(4,'little')
    for s in (out,out.rstrip(b'\0')):
        if hashlib.sha256(s).hexdigest()==x['answer_sha256']:return s.decode()
    raise ValueError(out)

def gf2solve(eqs):
    piv={}
    for m,b in eqs:
        while m:
            c=m.bit_length()-1
            if c in piv:m^=piv[c][0];b^=piv[c][1]
            else:piv[c]=(m,b);break
        else:
            if b:return None
    sol=0
    for c in sorted(piv):
        m,b=piv[c]
        if (b^bin((m^(1<<c))&sol).count('1'))&1:sol|=1<<c
    return sol,len(piv)

@solver('Triangular Function')
def triangular(d):
    x=d['observations.json'];w=x['width'];P=x['probes'];funcs=[]
    for i in range(w):
        low=(1<<i)-1;pairs=list(itertools.combinations(range(i),2)) if i>=2 else [None]
        found=[]
        for pr in pairs:
            eq=(((a&low)|(1<<i),((a^b)>>i&1)^((a>>pr[0]&a>>pr[1]&1) if pr else 0)) for a,b in P)
            r=gf2solve(eq)
            if r:assert r[1]==i+1;found.append((r[0],pr))
        assert len(found)==1,(i,len(found))
        funcs.append(found[0])
    out=b''
    for y in x['target']:
        v=0
        for i,(sol,pr) in enumerate(funcs):
            t=(y>>i)&1
            t^=(sol>>i)&1
            t^=bin(v&sol&((1<<i)-1)).count('1')&1
            if pr:t^=(v>>pr[0])&(v>>pr[1])&1
            v|=t<<i
        out+=v.to_bytes(3,'little')
    for s in (out,out.rstrip(b'\0')):
        if hashlib.sha256(s).hexdigest()==x['answer_sha256']:return s.decode()
    raise ValueError(out)

@solver('Nonlinear Parity')
def nonlinear(d):
    x=d['logic-samples.json'];E=x['examples'];rng=random.Random(15)
    mons=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
    vec=lambda v:sum(1<<k for k,m in enumerate(mons) if v&m==m)
    V=[(vec(a),b) for a,b in E];tables=[]
    ev=[vec(v) for v in range(256)]
    for bit in range(8):
        best=None
        for it in range(30000):
            r=gf2solve((m,(b>>bit)&1) for m,b in rng.sample(V,40))
            if r is None or r[1]<37:continue
            err=sum((bin(m&r[0]).count('1')&1)!=(b>>bit)&1 for m,b in V)
            if err<len(V)*0.15:best=r[0];break
        assert best is not None,bit
        tables.append([bin(m&best).count('1')&1 for m in ev])
    S=[sum(tables[k][v]<<k for k in range(8)) for v in range(256)]
    assert len(set(S))==256
    inv={s:v for v,s in enumerate(S)}
    msg=bytes(inv[c] for c in x['ciphertext'])
    assert zlib.crc32(msg)==x['crc32'],msg
    return msg.decode()+'|'+bytes(S).hex()

def two_polys(R,p,deg,bad,seed=16):
    # R: (x,sum,product)
    rng=random.Random(seed)
    for it in range(60000):
        S=rng.sample(R,deg+1)
        s=gauss([[pow(x,i,p) for i in range(deg+1)] for x,_,_ in S],[v for _,v,_ in S],p)
        if s is None:continue
        good=[r for r in R if pev(s,r[0],p)==r[1]]
        if len(good)==len(R)-bad:break
    else:raise ValueError('sum')
    q=gauss([[pow(x,i,p) for i in range(2*deg+1)] for x,_,_ in good[:2*deg+1]],[v for _,_,v in good[:2*deg+1]],p)
    assert all(pev(q,x,p)==v for x,_,v in good)
    D=[0]*(2*deg+1)
    for i in range(deg+1):
        for j in range(deg+1):D[i+j]=(D[i+j]+s[i]*s[j])%p
    D=[(a-4*c)%p for a,c in zip(D,q)]
    h=[0]*(deg+1);h[deg]=next(v for v in range(1,p) if v*v%p==D[2*deg]);inv=pow(2*h[deg],-1,p)
    for k in range(1,deg+1):
        t=sum(h[i]*h[2*deg-k-i] for i in range(deg-k+1,deg) if deg-k<2*deg-k-i<=deg)
        h[deg-k]=(D[2*deg-k]-t)*inv%p
    for x,_,_ in good: assert pow(pev(h,x,p),2,p)==pev(D,x,p)
    half=pow(2,-1,p)
    f,g=sorted([[(a+c)*half%p for a,c in zip(s,h)],[(a-c)*half%p for a,c in zip(s,h)]])
    xs=sorted(x for x,v,w in R if pev(s,x,p)!=v)
    return f,g,xs

@solver('Parity Cathedral: Twin Choirs')
def choirs(d):
    x=d['paired-shares.json'];p=x['modulus']
    R=[(r['x'],sum(r['unordered_pair'])%p,r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in x['rows'] if r['unordered_pair']]
    f,g,xs=two_polys(R,p,x['degree_each'],x['bad_pairs'])
    c=lambda v:','.join(map(str,v))
    return f'{c(f)}|{c(g)}|{c(xs)}'

@solver('Blackout Timetable')
def timetable(d):
    x=d['gate-experiments.json'];N=d['network.json'];G={}
    lo,hi=x['period_range']
    for g in x['gates']:
        sols=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p) if sum(int((t-a)%p<s)!=o for t,o in g['observations'])==g['faults']]
        assert len(sols)==1,sols;G[g['gate']]=sols[0]
    nodes=N['nodes'];adj=collections.defaultdict(list)
    for e in N['edges']:adj[e[1]].append(e)
    cp=N['checkpoints'];pc=N['permit_color'];start,end=nodes[0],nodes[-1]
    colors={e[7] for e in N['edges']};assert len(colors)==4
    Q=[(0,0,(start,),'',0,0,None,0,frozenset())];front=collections.defaultdict(list)
    while Q:
        cost,t,path,vid,en,rk,last,cm,cols=heapq.heappop(Q);u=path[-1]
        cm2=cm|(1 if u==cp[0] else 0)|(2 if u==cp[1] else 0)
        if u==end and cm2==3 and vid and len(cols)==4:
            gs=';'.join(f'{k}:{p},{a},{s}' for k,(p,a,s) in sorted(G.items()))
            return f"{gs}|{'>'.join(path)}|{vid}|{cost}|{t}"
        key=(u,last,cm2,cols,bool(vid))
        F=front[key]
        if any(c<=cost and a<=t and b<=en and r<=rk and (pa,v)<=(path,vid) for c,a,b,r,pa,v in F):continue
        F.append((cost,t,en,rk,path,vid))
        for e in adj[u]:
            eid,_,v,toll,dur,ee,er,col,gate=e
            ne,nr=en+ee,rk+er
            if ne>N['energy'] or nr>N['risk']:continue
            p,a,s=G[gate];dt=t
            while (dt-a)%p>=s:dt+=1
            arr=dt+dur
            if arr>N['deadline']:continue
            fee=N['change_fee'] if last is not None and col!=last else 0
            opts=[(toll,vid)]
            if not vid and cm2&1 and col==pc:opts.append((max(0,toll-N['permit_discount']),eid))
            for tl,nv in opts:
                heapq.heappush(Q,(cost+tl+fee,arr,path+(v,),nv,ne,nr,col,cm2,cols|{col}))
    raise ValueError('noroute')

@solver('Latent Channel')
def latent(d):
    x=d['automaton.json'];T,E,obs=x['transition_cost'],x['emission_cost'],x['observations'];names=x['states'];n=len(names)
    INF=10**15;N=len(obs);C=[[INF]*n for _ in range(N)]
    C[N-1][x['terminal']]=E[x['terminal']][obs[-1]]
    for t in range(N-2,-1,-1):
        for i in range(n):C[t][i]=E[i][obs[t]]+min(T[i][j]+C[t+1][j] for j in range(n))
    prev=x['start'];path='';total=None
    order=sorted(range(n),key=lambda j:names[j])
    for t in range(N):
        v,_,j=min((T[prev][j]+C[t][j],names[j],j) for j in range(n))
        if total is None:total=v
        path+=names[j];prev=j
    return f'{total}|{path}'

@solver('Hidden Dendrite')
def dendrite(d):
    x=d['echo-ranges.json'];M=collections.defaultdict(list)
    for a,b,h in x['replicates']:M[tuple(sorted((a,b)))].append(h)
    W={k:collections.Counter(v).most_common(1)[0] for k,v in M.items()}
    assert all(c>=5 for h,c in W.values())
    cl={l:frozenset([l]) for l in x['leaves']};out=[]
    for (a,b),(h,_) in sorted(W.items(),key=lambda t:t[1][0]):
        if cl[a]!=cl[b]:
            u=cl[a]|cl[b]
            for l in u:cl[l]=u
            out.append(f"{h}:{','.join(sorted(u))}")
    assert len(out)==len(x['leaves'])-1
    return ';'.join(out)

@solver('Resonance Kernel')
def resonance(d):
    x=d['impulse-calibration.json'];r=d['shuffled-ring.json'];p=1000003;L=x['kernel_length'];T=x['trials'];rng=random.Random(17)
    for it in range(30000):
        S=rng.sample(T,L)
        c=gauss([[v%p for v in s[1:]]+[1] for s,y in S],[(y-s[0])%p for s,y in S],p)
        if c is None:continue
        c=[v if v<p//2 else v-p for v in c]
        K=[1]+c[:-1];b=c[-1]
        if sum(sum(a*s for a,s in zip(K,st))+b!=y for st,y in T)==x['faults']:break
    else:raise ValueError('kernel')
    ys=r['samples'];res=set()
    for rot in range(len(ys)):
        seq=ys[rot:]+ys[:rot];h=list(r['history_oldest_first']);out=[]
        for y in seq:
            v=y-b-sum(K[k]*h[-k] for k in range(1,L))
            if not 0<=v<256:break
            h.append(v);out.append(v)
        else:
            if zlib.crc32(bytes(out))==r['message_crc32']:res.add(bytes(out).decode())
    assert len(res)==1,res
    return res.pop()+'|'+','.join(map(str,K+[b]))

@solver('Projection Calc')
def projcalc(d):
    from ortools.sat.python import cp_model
    x=d['projection.json'];W,H_=x['width'],x['height'];m=cp_model.CpModel()
    g=[m.NewIntVar(0,x['max_cell'],str(i)) for i in range(W*H_)]
    for r in range(H_):m.Add(sum(g[r*W:r*W+W])==x['row_totals'][r])
    for c in range(W):m.Add(sum(g[c::W])==x['column_totals'][c])
    bad=[]
    for q in x['measurements']:
        b=m.NewBoolVar(q['id']);bad.append((q,b));e=sum(a*v for a,v in zip(q['mask'],g) if a)
        m.Add(e==q['reading']).OnlyEnforceIf(b.Not())
        m.Add(e!=q['reading']).OnlyEnforceIf(b)
    m.Add(sum(b for _,b in bad)==x['faults'])
    s=cp_model.CpSolver();s.parameters.num_workers=16;s.parameters.max_time_in_seconds=500
    assert s.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(s.Value(v)) for v in g)+'|'+','.join(sorted(q['id'] for q,b in bad if s.Value(b)))

@solver('Single-Pass Itinerary')
def itinerary(d):
    x=d['itinerary.json'];C=x['costs'];n=len(C);pre=[0]*n
    for a,b in x['precedence']:pre[b]|=1<<a
    full=(1<<n)-1
    @lru_cache(None)
    def f(u,mask):
        if mask==full:return (0,()) if u==n-1 else (10**12,())
        if u==n-1:return (10**12,())
        best=(10**12,())
        for v in range(n):
            if mask>>v&1 or C[u][v] is None or pre[v]&~mask:continue
            c,p=f(v,mask|1<<v);cand=(c+C[u][v],(v,)+p)
            if cand<best:best=cand
        return best
    assert not pre[0]
    c,p=f(0,1);assert c<10**12
    return f"{c}|{','.join(map(str,(0,)+p))}"

@solver('Archive of Echoes: Broken Directory')
def archive(d):
    card=d['directory-card.json'];B=collections.defaultdict(list)
    for k,v in d.items():
        if not k.startswith('fragments/'):continue
        b=base64.b64decode(v['base64'])
        if len(b)<8:continue
        for rev in 'AB':
            if rev=='A':par,o,L,crc=b[0],b[1],int.from_bytes(b[2:4],'little'),int.from_bytes(b[4:8],'little')
            else:crc,o,par,L=int.from_bytes(b[:4],'big'),b[4],b[5],int.from_bytes(b[6:8],'big')
            pl=b[8:]
            if len(pl)!=L or L%2:continue
            key=(par^(o*29))&255;pl=bytes(c^key for c in pl)
            out=bytearray();ok=True
            for i in range(0,L,2):
                cnt,val=(pl[i],pl[i+1]) if rev=='A' else (pl[i+1],pl[i])
                if not cnt:ok=False;break
                out+=bytes([val])*cnt
            if not ok:continue
            prev=0
            for i,c in enumerate(out):prev^=c;out[i]=prev
            if zlib.crc32(out)==crc:B[o,par].append((crc,bytes(out)))
    n=card['blocks'];res=set()
    def go(i,need,acc):
        if i<0:
            s=b''.join(acc)
            if hashlib.sha256(s).hexdigest()==card['archive_sha256']:res.add(s)
            return
        for (o,par),L in B.items():
            if o!=i%8 or (i==0 and par):continue
            for crc,pl in L:
                if (crc==card['terminal_crc32']) if need is None else (crc&255)==need:go(i-1,par,[pl]+acc)
    go(n-1,None,[])
    assert len(res)==1,(len(res),sum(map(len,B.values())))
    return res.pop().decode()

@solver('Circular Multiplication')
def circular(d):
    x=d['observations.json'];p=x['p'];P=x['probes'];n=len(P[0][0])
    # y[i]=sum_j k[j]*x[i-j]
    A=[];b=[]
    for u,v in P[:4]:
        for i in range(n):A.append([u[(i-j)%n] for j in range(n)]);b.append(v[i])
    k=gauss(A,b,p);assert k
    conv=lambda u:[sum(k[j]*u[(i-j)%n] for j in range(n))%p for i in range(n)]
    assert all(conv(u)==v for u,v in P),'noisy'
    M=[[k[(i-j)%n] for j in range(n)] for i in range(n)];out=[]
    for y in x['target']:out+=gauss(M,y,p)
    s=bytes(out).rstrip(b'\0')
    assert hashlib.sha256(s).hexdigest()==x['answer_sha256'],s
    return s.decode()

@solver('Ghost Instrument: Coupled Sensors')
def instrument(d):
    c=d['calibration.json'];A=d['instrument-a.json'];B=d['instrument-b.json'];n=8
    perm=[]
    for i in range(n):
        cnt=[sum(q['sensor_b'][i]==q['canonical'][j] for q in c['feature_pairs']) for j in range(n)]
        j=int(np.argmax(cnt));assert cnt[j]>=len(c['feature_pairs'])-c['feature_pair_faults'];perm.append(j)
    assert sorted(perm)==list(range(n))
    q=c['quantum'];gs=[]
    for g in c['gain_options']:
        for bi in range(c['bias_bounds'][0],c['bias_bounds'][1]+1):
            if sum((g*r['level']+bi)//q*q!=r['reading'] for r in c['gain_calibration'])==c['gain_faults']:gs.append((g,bi))
    p=2147483647;rng=random.Random(18);tried=set();res=set()
    RA=[([1]+r['features'],r['reading'],r['id']) for r in A['rows']]
    RB=[]
    for r in B['rows']:
        f=[0]*n
        for i,j in enumerate(perm):f[j]=r['features'][i]
        RB.append(([1]+f,r['reading'],r['id']))
    dot=lambda m,f:sum(a*b for a,b in zip(m,f))
    for it in range(60000):
        S=rng.sample(RA,9)
        m=gauss([[v%p for v in f] for f,y,_ in S],[y%p for f,y,_ in S],p)
        if m is None:continue
        m=tuple(v if v<p//2 else v-p for v in m)
        if m in tried or max(map(abs,m))>27:continue
        tried.add(m)
        ba=[i for f,y,i in RA if dot(m,f)!=y]
        if len(ba)!=A['bad_count']:continue
        for g,bi in gs:
            bb=[i for f,y,i in RB if (g*dot(m,f)+bi)//q*q!=y]
            if len(bb)==B['bad_count']:
                res.add(f"{','.join(map(str,m))}|{','.join(map(str,perm))}|{g},{bi}|{','.join(sorted(ba+bb))}")
    assert len(res)==1,(gs,len(tried),len(res))
    return res.pop()
