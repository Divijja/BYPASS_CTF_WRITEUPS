"""Marlene's Ledger - complete solver (stdlib only).   Usage: python solve_all.py Marlenes_Ledger.json

Stage 0: solve the 4 calibration puzzles -> SHA256(compact JSON of answers) = first "previous answer".
Stage n: page n is zlib(base64 XOR HMAC-SHA256 keystream), key = SHA256(prev_answer || salt);
         its plaintext is puzzle n, whose canonical answer keys page n+1. Page 24 is the flag.
"""
import sys, json, itertools, hashlib, hmac, struct, base64, zlib

LEDGER = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'Marlenes_Ledger.json', encoding='utf-8'))
NOTES, ANS = {}, {}
def put(n, v): ANS[n] = v

def solve(A, b, p):
    """Gaussian elimination mod p; returns None if singular/inconsistent."""
    M = [list(r) + [v] for r, v in zip(A, b)]; n = len(A[0]); r = 0
    for c in range(n):
        piv = next((i for i in range(r, len(M)) if M[i][c] % p), None)
        if piv is None: return None
        M[r], M[piv] = M[piv], M[r]; iv = pow(M[r][c], -1, p); M[r] = [x * iv % p for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c] % p: f = M[i][c]; M[i] = [(x - f * y) % p for x, y in zip(M[i], M[r])]
        r += 1
    if any(M[i][n] % p for i in range(n, len(M))): return None
    return [M[i][n] for i in range(n)]

# ---------------- calibration ----------------
def calibration():
    a, b, c, e = LEDGER['calibration']
    # 1) linear register over F257: each output column is an unknown row; use non-erased probes
    A = [solve([x for x, y in a['probes'] if y[j] is not None], [y[j] for x, y in a['probes'] if y[j] is not None], a['p']) for j in range(4)]
    # 2) damaged polynomial: find 7 rows whose interpolant disagrees with exactly 5 rows
    p = b['p']; R = b['rows']; B = None
    for S in itertools.combinations(range(18), 7):
        co = solve([[pow(R[i][0], k, p) for k in range(7)] for i in S], [R[i][1] for i in S], p)
        if co is None: continue
        bad = [i for i, (x, y) in enumerate(R) if sum(q * pow(x, k, p) for k, q in enumerate(co)) % p != y]
        if len(bad) == 5: B = [co, bad]; break
    # 3) CRT
    M = 1
    for m in c['moduli']: M *= m
    C = sum(r * (M // m) * pow(M // m, -1, m) for r, m in zip(c['residues'], c['moduli'])) % M
    # 4) subset moments (12 choose 6)
    E = [list(S) for S in itertools.combinations(range(12), 6)
         if all(sum(pow(e['elements'][i], k, 257) for i in S) % 257 == e['moments_1_to_6'][k - 1] for k in range(1, 7))]
    assert len(E) == 1
    return hashlib.sha256(json.dumps([A, B, C, E[0]], separators=(',', ':')).encode()).hexdigest()

# ---------------- page decryption ----------------
def decrypt(n, prev):
    nb = LEDGER['notebook']; salt = bytes.fromhex(nb['salt'])
    body = base64.b64decode(nb['pages'][n - 1]['body'])
    key = hashlib.sha256(prev.encode() + salt).digest()
    ks = b''.join(hmac.new(key, struct.pack('>HI', n, i), hashlib.sha256).digest() for i in range(len(body) // 32 + 1))
    pt = zlib.decompress(bytes(u ^ v for u, v in zip(body, ks)))
    assert hashlib.sha256(pt).hexdigest() == nb['pages'][n - 1]['sha256'], 'bad page hash'
    return pt

# ---------------- one solver per note ----------------
def note1():
    import json,random,zlib,itertools
    d=NOTES[1];ev={e['name']:e['json'] for e in d['evidence']}
    c=ev['calibration.json'];p=c['modulus'];L=c['channel_labels']
    # exported[i]=canonical[perm[i]]
    perm=[max(range(6),key=lambda j:sum(r['exported'][i]==r['canonical'][j] for r in L)) for i in range(6)]
    assert sorted(perm)==list(range(6))
    S=c['samples']
    def can(y):
        o=[0]*6
        for i,j in enumerate(perm): o[j]=y[i]
        return o
    X=[s['stimulus']+[1] for s in S];Y=[can(s['exported']) for s in S]
    while True:
        idx=random.sample(range(36),7)
        W=[solve([X[i] for i in idx],[Y[i][k] for i in idx],p) for k in range(6)]
        if None in W: continue
        bad=[S[i]['id'] for i in range(36) if any(sum(a*b for a,b in zip(W[k],X[i]))%p!=Y[i][k] for k in range(6))]
        if len(bad)==9: break
    cap=ev['capture.json'];prev=cap['initial_feedback'];msg=''
    for blk in cap['blocks']:
        cur=can(blk)
        z=solve([w[:6] for w in W],[(cur[k]-W[k][6])%p for k in range(6)],p)
        msg+=''.join(cap['alphabet'][(z[i]-prev[i])%p] for i in range(6));prev=cur
    print(msg,sorted(bad),cap['crc32'],zlib.crc32(msg.encode()))
    ans=msg+'|'+','.join(sorted(bad));print(ans)
    put(1,ans)


def note2():
    import json,random
    d=NOTES[2];j=d['evidence'][0]['json'];p=j['modulus'];T=j['traces']
    def step(h,c): return sum(a*b for a,b in zip(c,h[::-1][:11]))%p
    def sim(t,c):
        h=t[:11]
        for _ in t[11:]: h.append(step(h,c))
        return h
    while True:
        S=random.sample(T,11)
        c=solve([t[:11][::-1] for t in S],[t[11] for t in S],p)
        if c and all(sum(a!=b for a,b in zip(sim(t,c),t))==1 for t in T): break
    h=j['terminal_seed'][:]
    for _ in range(32): h.append(step(h,c))
    put(2,','.join(map(str,c))+'|'+','.join(map(str,h[11:])))
    print(len(T),c)


def note3():
    import json,random
    j=NOTES[3]['evidence'][0]['json'];T=j['traces'];W=[]
    par=lambda v:bin(v).count('1')&1
    X=[x|1<<20 for x,y in T]
    for b in range(20):
        while True:
            piv={};
            for i in random.sample(range(len(T)),len(T)):
                v,r=X[i],T[i][1]>>b&1
                while v:
                    h=v.bit_length()-1
                    if h not in piv: piv[h]=(v,r);break
                    v^=piv[h][0];r^=piv[h][1]
                if len(piv)==21: break
            w=0
            for h in sorted(piv):
                v,r=piv[h]
                if par(v&w&~(1<<h))^r: w|=1<<h
            if sum(par(x&w)!=(T[i][1]>>b&1) for i,x in enumerate(X))<=j['max_faults_per_output_bit']: W.append(w);break
    # invert
    def enc(x): return sum(par((x|1<<20)&w)<<b for b,w in enumerate(W))
    c=enc(0);A=[[ (w>>k)&1 for k in range(20)] for w in W]
    out=[]
    for y in j['capture']:
        s=solve(A,[((y^c)>>b)&1 for b in range(20)],2);x=sum(v<<k for k,v in enumerate(s));assert enc(x)==y;out.append('%05x'%x)
    put(3,','.join(out));print(len(T),out[:5])


def note4():
    import json
    d=NOTES[4];a=d['evidence'][0]['json'];m=d['evidence'][1]['json']
    R=a['register_tests']
    ps=[p for p in range(a['prime_interval'][0],a['prime_interval'][1]+1) if all(p%q for q in range(2,257)) and sum((x*y+z-r)%p==0 for x,y,z,r in R)==len(R)-a['register_faults']]
    assert len(ps)==1;p=ps[0]
    C=a['tag_calibration']
    for i in range(len(C)):
        for k in range(i+1,len(C)):
            (x1,t1),(x2,t2)=C[i],C[k]
            g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p
            if sum((g*x+b-t)%p==0 for x,t in C)==len(C)-3: G,B=g,b
    X=[(r['tag']-B)*pow(G,-1,p)%p for r in m['rows']]
    pairs=[r['pair'] for r in m['rows']]
    def ev(c,x): return sum(q*pow(x,i,p) for i,q in enumerate(c))%p
    def bw(ys,k,e):
        A=[[pow(x,i,p) for i in range(k+e+1)]+[-y*pow(x,i,p)%p for i in range(e)] for x,y in zip(X,ys)]
        s=solve(A,[y*pow(x,e,p)%p for x,y in zip(X,ys)],p);assert s
        N=s[:k+e+1];E=s[k+e+1:]+[1]
        Q=[0]*(k+1)
        for i in range(k,-1,-1):
            Q[i]=N[i+e];
            for j in range(e+1): N[i+j]=(N[i+j]-Q[i]*E[j])%p
        assert not any(N);return Q
    n=m['degree'];f=m['corrupted_pairs']
    S=bw([sum(v)%p for v in pairs],n,f);M=bw([v[0]*v[1]%p for v in pairs],2*n,f)
    S2=[0]*(2*n+1)
    for i in range(n+1):
        for j in range(n+1): S2[i+j]+=S[i]*S[j]
    D=[(S2[i]-4*M[i])%p for i in range(2*n+1)]
    r=[0]*(n+1);r[n]=next(v for v in range(1,p) if v*v%p==D[2*n])
    for i in range(n-1,-1,-1):
        cross=sum(r[j]*r[n+i-j] for j in range(i+1,n)) %p
        r[i]=(D[n+i]-cross)*pow(2*r[n],-1,p)%p
    for x in X: assert ev(r,x)**2%p==ev(D,x)
    h=pow(2,-1,p)
    P=[(S[i]+r[i])*h%p for i in range(n+1)];Q=[(S[i]-r[i])*h%p for i in range(n+1)]
    bad=sorted(x for x,v in zip(X,pairs) if sorted(v)!=sorted([ev(P,x),ev(Q,x)]))
    assert len(bad)==f
    j=lambda v:','.join(map(str,v))
    lo,hi=sorted([P,Q])
    ans=f'{p},{G},{B}|{j(lo)}|{j(hi)}|{j(bad)}';put(4,ans);print(ans)


def note5():
    import json,collections
    d=NOTES[5];j=d['evidence'][0]['json'];p=j['modulus'];N=j['nodes'];E=j['readings']
    ph={};a,v=j['anchor']
    adj=collections.defaultdict(dict)
    for e in E: adj[e['a']][e['b']]=e['delta']; adj[e['b']][e['a']]=-e['delta']%p
    for n in N:
        if n!=a:
            ph[n]=collections.Counter([(v+adj[a][n])%p]*1+[(v+adj[a][m]+adj[m][n])%p for m in N if m not in(a,n)]).most_common(1)[0][0]
    ph[a]=v
    for _ in range(20):
        for n in N:
            if n!=a: ph[n]=collections.Counter((ph[m]-adj[n][m])%p for m in adj[n]).most_common(1)[0][0]
    bad=sorted(e['id'] for e in E if (ph[e['b']]-ph[e['a']]-e['delta'])%p)
    print(len(bad),j['faults']);assert len(bad)==j['faults']
    put(5,','.join(str(ph[n]) for n in N)+'|'+','.join(bad))


def note6():
    import json,random,hashlib
    d=NOTES[6];cap=d['evidence'][0]['json'];ch=d['evidence'][1]['json']['channels']
    K={}
    for c in ch:
        p=c['modulus'];T=c['test_vectors']
        for i in range(len(T)):
            for k in range(i+1,len(T)):
                (x1,t1),(x2,t2)=T[i],T[k]
                if (x1-x2)%p==0: continue
                g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p
                if g and sum((g*x+b-t)%p==0 for x,t in T)==len(T)-2: K[c['channel']]=(p,g,b)
    R=[(r['channel'],*K[r['channel']],r['captured']) for r in cap['records']]
    res=[(n,p,(v-b)*pow(g,-1,p)%p) for n,p,g,b,v in R]
    while True:
        x,M=0,1
        for n,p,r in random.sample(res,min(len(res)-5,17)):
            x+=M*((r-x)*pow(M,-1,p)%p);M*=p
        if x<2**150 and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']: break
    ans=f"{x}|"+','.join(sorted(n for n,p,r in res if x%p!=r));put(6,ans);print(len(res),ans)


def note7():
    import json,functools
    j=NOTES[7]['evidence'][0]['json'];S=j['symbols'];T=j['terminals'];L=j['leaf_costs'];R=j['rules']
    @functools.lru_cache(None)
    def best(A,i,k):
        if k-i==1: return (L[A][T[i]],f'{A}({T[i]})')
        c=[]
        for P,l,r,w in R:
            if P==A:
                for m in range(i+1,k):
                    a=best(l,i,m);b=best(r,m,k);c.append((a[0]+b[0]+w,f'{A}({a[1]},{b[1]})'))
        return min(c)
    c,t=best(j['root'],0,len(T));put(7,f'{c}|{t}');print(c,t[:80])


def note8():
    import json,itertools,hashlib
    j=NOTES[8]['evidence'][0]['json'];w=j['width'];P=j['probes'];F=[]
    def gauss(rows,n):
        piv={}
        for v,r in rows:
            while v:
                h=v.bit_length()-1
                if h not in piv: piv[h]=(v,r);break
                v^=piv[h][0];r^=piv[h][1]
            if not v and r: return None
        s=0
        for h in sorted(piv):
            v,r=piv[h]
            if (bin(v&s).count('1')&1)^r: s|=1<<h
        return s
    for i in range(w):
        found=[]
        for pr in (itertools.combinations(range(i),2) if i>=2 else [None]):
            rows=[]
            for x,y in P:
                t=((x^y)>>i)&1
                if pr: t^=(x>>pr[0])&(x>>pr[1])&1
                rows.append((x&((1<<i)-1)|1<<i,t))
            s=gauss(rows,i+1)
            if s is not None: found.append((s,pr))
        assert len(found)==1,(i,len(found));F.append(found[0])
    def inv(y):
        x=0
        for i,(s,pr) in enumerate(F):
            b=((y>>i)&1)^(s>>i&1)^(bin(x&s&((1<<i)-1)).count('1')&1)
            if pr: b^=(x>>pr[0])&(x>>pr[1])&1
            x|=b<<i
        return x
    m=b''.join(inv(y).to_bytes(3,'little') for y in j['target']).rstrip(b'\0')
    assert hashlib.sha256(m).hexdigest()==j['answer_sha256']
    put(8,m.decode());print(m)


def note9():
    import json,hashlib
    j=NOTES[9]['evidence'][0]['json'];W=j['weights'];n=len(W)
    def half(off,l):
        for m in range(1<<l):
            I=[off+i for i in range(l) if m>>i&1]
            yield len(I),sum(W[i] for i in I),sum((i+1)**3 for i in I),I
    H={}
    for k,s,c,I in half(0,17): H[(k,s,c)]=I
    for k,s,c,I in half(17,n-17):
        a=H.get((15-k,j['sum']-s,j['check']-c))
        if a is not None:
            ans=','.join(map(str,a+I))
            if hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']: put(9,ans);print(ans)


def note10():
    import json,hashlib,collections
    j=NOTES[10]['evidence'][0]['json'];P=j['probes'];p=251
    for a in range(1,p):
      for T in range(5,11):
        cnt=[collections.Counter() for _ in range(T)];z=collections.Counter()
        for m,c in P:
            for i in range(1,len(m)): cnt[i%T][(c[i]-m[i]-a*c[i-1])%p]+=1
            z[(c[0]-m[0])%p]+=1
        if sum(sum(x.values())-x.most_common(1)[0][1] for x in cnt)<=2:
            k=[x.most_common(1)[0][0] for x in cnt]
            iv=(z.most_common(1)[0][0]-k[0])*pow(a,-1,p)%p
            prev=iv;out=[]
            for i,c in enumerate(j['target']): out.append((c-k[i%T]-a*prev)%p);prev=c
            b=bytes(out)
            for cand in (b,b.rstrip(b'\0')):
                if hashlib.sha256(cand).hexdigest()==j['answer_sha256']: put(10,cand.decode());print(cand)


def note11():
    import json,hashlib
    j=NOTES[11]['evidence'][0]['json']
    for hi in (True,False):
        sp=lambda v:(v>>4,v&15) if hi else (v&15,v>>4)
        jn=lambda L,R:L<<4|R if hi else R<<4|L
        F={};G={};ok=True
        for x,y in j['probes']:
            L,R=sp(x);a,b=sp(y)
            ok&=F.setdefault(R,L^a)==L^a and G.setdefault(a,R^b)==R^b
        print(hi,ok,len(F),len(G))
        if not ok: continue
        out=[]
        for y in j['target']:
            a,b=sp(y);R=b^G[a];out.append(jn(a^F[R],R))
        m=bytes(out)
        if hashlib.sha256(m).hexdigest()==j['answer_sha256']: put(11,m.decode());print(m)
        else: print('mismatch',m)


def note12():
    import json,hashlib,random
    T=NOTES[12]['evidence'][0]['json']
    x=[0]*5;M=1
    for t in T['tables']:
        p=t['p'];R=t['rows']
        for _ in range(100000):
            S=random.sample(R,5)
            s=solve([r[:5] for r in S],[r[5] for r in S],p)
            if s and sum((sum(a*b for a,b in zip(r,s))-r[5])%p==0 for r in R)==len(R)-3: break
        else: raise Exception(p)
        for i in range(5): x[i]+=M*((s[i]-x[i])*pow(M,-1,p)%p)
        M*=p
    a=','.join(map(str,x));assert hashlib.sha256(a.encode()).hexdigest()==T['answer_sha256'];put(12,a);print(a)


def note13():
    import json,hashlib
    j=NOTES[13]['evidence'][0]['json'];P=j['probes'];p=257
    for a in range(1,p):
      for b in range(p):
        S0=(P[0][1][0]-a*P[0][0][0]-b)%p
        def fits(x,y):
            S=S0
            for u,v in zip(x,y):
                if (a*u+b+S)%p!=v: return False
                S=(3*S+5*u+v)%p
            return True
        if fits(*P[0]) and all(fits(*q) for q in P):
            S=S0;out=[]
            for v in j['target']:
                u=(v-b-S)*pow(a,-1,p)%p;out.append(u);S=(3*S+5*u+v)%p
            print(a,b,S0,out)
            m=bytes(out)
            for c in (m,m.rstrip(b'\0')):
                if hashlib.sha256(c).hexdigest()==j['answer_sha256']: put(13,c.decode());print(c)


def note14():
    import json,hashlib
    j=NOTES[14]['evidence'][0]['json'];O=j['observations'];p=257
    A=[[pow(x,i,p) for i in range(14)]+[-y*pow(x,i,p)%p for i in range(5)] for x,y in O]
    s=solve(A,[(y*pow(x,5,p)-pow(x,14,p))%p for x,y in O],p)
    N=s[:14]+[1];E=s[14:]+[1];Q=[0]*10
    for i in range(9,-1,-1):
        Q[i]=N[i+5]
        for k in range(6): N[i+k]=(N[i+k]-Q[i]*E[k])%p
    assert not any(N)
    r=[x for x in range(p) if sum(c*pow(x,i,p) for i,c in enumerate(Q))%p==0]
    a=','.join(map(str,r));print(a)
    assert hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256'];put(14,a)


def note15():
    import json,hashlib
    j=NOTES[15]['evidence'][0]['json'];P=j['probes']
    def mul(a,b):
        r=0
        while b:
            if b&1: r^=a
            a<<=1
            if a&256: a^=0x11b
            b>>=1
        return r
    inv=[0]+[next(y for y in range(1,256) if mul(x,y)==1) for x in range(1,256)]
    def solve(rows,n):
        M=[r[:] for r in rows];r=0
        for c in range(n):
            piv=next((i for i in range(r,len(M)) if M[i][c]),None)
            if piv is None: return None
            M[r],M[piv]=M[piv],M[r];iv=inv[M[r][c]];M[r]=[mul(v,iv) for v in M[r]]
            for i in range(len(M)):
                if i!=r and M[i][c]:
                    f=M[i][c];M[i]=[u^mul(f,v) for u,v in zip(M[i],M[r])]
            r+=1
        if any(M[i][n] for i in range(n,len(M))): return None
        return [M[i][n] for i in range(n)]
    import random
    while True:
        S=random.sample(P,8)
        W=[solve([x+[1,y[k]] for x,y in S],8) for k in range(7)]
        if None in W: continue
        good=0
        for x,y in P:
            v=x+[1]
            o=[]
            for w in W:
                t=0
                for q,c in zip(w,v): t^=mul(q,c)
                o.append(t)
            good+=o==y
        print(good) if good>20 else None
        if good>=len(P)-11: break
    out=[]
    for y in j['target']:
        s=solve([W[k][:7]+[y[k]^W[k][7]] for k in range(7)],7);out+=s
    m=bytes(out).rstrip(b'\0')
    assert hashlib.sha256(m).hexdigest()==j['answer_sha256'];put(15,m.decode());print(m)


def note16():
    import json,hashlib,collections
    j=NOTES[16]['evidence'][0]['json'];p=257
    cs=collections.Counter()
    for t in j['probes']:
        c=solve([t[i:i+9] for i in range(len(t)-9)],[t[i+9] for i in range(len(t)-9)],p)
        if c: cs[tuple(c)]+=1
    print(cs.most_common(2));c=cs.most_common(1)[0][0]
    h=j['terminal'][:]
    for _ in range(96):
        old=(h[8]-sum(c[i]*h[i-1] for i in range(1,9)))*pow(c[0],-1,p)%p;h=[old]+h
    for cand in (h[:9],h[96:105]):
        a=','.join(map(str,cand))
        if hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256']: put(16,a);print(a)


def note17():
    import json,zlib,sys
    d=NOTES[17];a=d['evidence'][0]['json'];b=d['evidence'][1]['json']
    ex=[(e['gloss'],e['encoded']) for e in a['examples']];S=a['symbols']
    def ok(D,s,w):
        return all(not(w.startswith(v) or v.startswith(w)) for t,v in D.items() if t!=s)
    def options(g,enc,D):
        res=[]
        def rec(i,pos,new):
            if i==len(g):
                if pos==len(enc): res.append(new)
                return
            s=g[i];cur=D.get(s) or new.get(s)
            if cur:
                if enc.startswith(cur,pos): rec(i+1,pos+len(cur),new)
                return
            for L in (2,3,4):
                w=enc[pos:pos+L]
                if len(w)==L and ok({**D,**new},s,w): rec(i+1,pos+L,{**new,s:w})
        rec(0,0,{});return res
    sols=[]
    def dfs(D,rem):
        if len(sols)>20: return
        best=None
        for k,(g,e) in enumerate(rem):
            o=options(g,e,D)
            if not o: return
            if len(o)==1 and not o[0]: continue
            if best is None or len(o)<len(best): best=o
            if len(o)==1: break
        if best is None: sols.append(D);return
        rem=[(g,e) for g,e in rem if not all(c in D for c in g)]
        for n in best: dfs({**D,**n},rem)
    dfs({},ex);print(len(ex),len(sols))
    for D in sols:
        enc=b['encoded'];inv={v:k for k,v in D.items()};i=0;m=''
        while i<len(enc):
            for L in (2,3,4):
                if enc[i:i+L] in inv: m+=inv[enc[i:i+L]];i+=L;break
            else: break
        if i==len(enc) and len(m)==b['symbol_count'] and zlib.crc32(m.encode())==b['crc32'] and len(D)==len(S):
            ans=m+'|'+','.join(D[s] for s in S);put(17,ans);print(ans);break


def note18():
    import json,random,itertools
    j=NOTES[18]['evidence'][0]['json'];R=j['rows'];p=1000003;n=len(R)
    def feat(r,a,b): f=r['features'];return [1]+f+[f[a]*f[b]]
    found=None
    while not found:
        for a,b in itertools.combinations(range(6),2):
            S=random.sample(R,8)
            s=solve([feat(r,a,b) for r in S],[r['output'] for r in S],p)
            if not s: continue
            s=[v if v<p//2 else v-p for v in s]
            if max(map(abs,s))>j['bound']: continue
            bad=sorted(r['id'] for r in R if sum(x*y for x,y in zip(s,feat(r,a,b)))!=r['output'])
            if len(bad)==j['corrupt_rows']: found=f"{a},{b}|{','.join(map(str,s))}|{','.join(bad)}";break
    put(18,found);print(n,found)


def note19():
    import json,zlib
    j=NOTES[19]['evidence'][0]['json'];N=j['width']**2
    rows=[(1<<int(k),v) for k,v in j['known'].items()]+[(sum(1<<c for c in set(q['cells']) if q['cells'].count(c)%2),q['parity']) for q in j['parities']]
    piv={}
    for v,r in rows:
        while v:
            h=v.bit_length()-1
            if h not in piv: piv[h]=(v,r);break
            v^=piv[h][0];r^=piv[h][1]
        assert v or not r
    print(len(piv),N);s=0
    for h in sorted(piv):
        v,r=piv[h]
        if (bin(v&s).count('1')&1)^r: s|=1<<h
    a=''.join(str(s>>i&1) for i in range(N));assert zlib.crc32(a.encode())==j['checksum'];put(19,a);print(a)


def note20():
    import json,hashlib
    j=NOTES[20]['evidence'][0]['json'];p=65537
    dl={};x=1
    for e in range(65536): dl[x]=e;x=x*3%p
    E=[dl[v] for g,v in j['calibration']];print(E)
    T=j['target'];H=j['answer_sha256']
    def chk(m,name):
        b=bytes(m)
        if hashlib.sha256(b).hexdigest()==H: put(20,b.decode());print(name,b);return True
    inv=lambda e:pow(e,-1,65536)
    m=[]
    for i,t in enumerate(T):
        e=E[i%8];c=[]
        for a in range(256):
            if pow(a,e,p)==t: c.append(a)
        m.append(c)
    print(m[:6])
    if all(len(c)==1 for c in m): chk([c[0] for c in m],'pow')
    # alt: t = 3^(e*a)
    for name,f in [('g^(e*a)',lambda e,t:(dl[t]*pow(e,-1,65536))%65536),('g^(a/e)',lambda e,t:(dl[t]*e)%65536)]:
        chk([f(E[i%8],t) for i,t in enumerate(T)] if all(f(E[i%8],t)<256 for i,t in enumerate(T)) else [0],name)


def note21():
    import json,hashlib,itertools
    j=NOTES[21]['evidence'][0]['json']
    C=[]
    for p,s,pr,a,b,q,c in j['rows']:
        r=[v for v in range(p) if (v*v-s*v+pr)%p==0]
        g=[v for v in r if (a*v*v+b*v)%p==q and (v**3+3*v+5)%p==c]
        print(p,r,g);C.append((p,g or r))
    for ch in itertools.product(*[g for p,g in C]):
        x,M=0,1
        for (p,_),v in zip(C,ch): x+=M*((v-x)*pow(M,-1,p)%p);M*=p
        if x<2**105 and hashlib.sha256(str(x).encode()).hexdigest()==j['answer_sha256']: put(21,str(x));print(x);break


def note22():
    import json,hashlib
    j=NOTES[22]['evidence'][0]['json'];c=j['coefficients'];p=j['p']
    # brute-force roots via Horner
    r=[]
    for x in range(p):
        v=0
        for q in reversed(c): v=(v*x+q)%p
        if v==0: r.append(x)
    a=','.join(map(str,r));print(a)
    assert hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256'];put(22,a)


def note23():
    import json,hashlib,random,collections
    j=NOTES[23]['evidence'][0]['json'];P=j['probes'];n=len(P);print(n)
    bit=lambda v,i:v>>i&1;par=lambda v:bin(v).count('1')&1
    def best_const(vals):
        c=collections.Counter(vals).most_common(1)[0];return c
    for k0 in range(32):
        D0=[bit(y,0)^bit(x,k0) for x,y in P];pi=[k0];ok=True
        for i in range(1,32):
            cands=[]
            for k in range(32):
                c=best_const([bit(y,i)^bit(x,k)^d for (x,y),d in zip(P,D0)])
                cands.append((c[1],k,c[0]))
            top=max(cands)
            if top[0]<n-17: ok=False;break
            pi.append(top[1])
        if not ok or len(set(pi))!=32: continue
        print('k0',k0,pi)
        # fit D0 = par(x&m)^b robustly
        for _ in range(100000):
            S=random.sample(range(n),33)
            piv={}
            for idx in S:
                x=P[idx][0]|1<<32;r=D0[idx]
                while x:
                    h=x.bit_length()-1
                    if h not in piv: piv[h]=(x,r);break
                    x^=piv[h][0];r^=piv[h][1]
                if len(piv)==33: break
            if len(piv)<33: continue
            s=0
            for h in sorted(piv):
                v,r=piv[h]
                if par(v&s)^r: s|=1<<h
            m=s&0xffffffff;b=s>>32
            if sum(par(x&m)^b!=d for (x,y),d in zip(P,D0))<=17: break
        else: continue
        print('m',hex(m),'b',b,par(m))
        L=lambda x:par(x&m)
        c=[best_const([bit(y,i)^bit(x,pi[i])^L(x) for x,y in P])[0] for i in range(32)]
        bad=sum((bit(y,i)!=bit(x,pi[i])^L(x)^c[i]) for x,y in P for i in range(32));print('faults',bad)
        out=[]
        for y in j['target']:
            z=0
            for i in range(32): z|=(bit(y,i)^c[i])<<pi[i]
            l=par(z&m)  # even popcount
            x=z^(0xffffffff if l else 0);out.append(x.to_bytes(4,'little'))
        msg=b''.join(out);print(msg)
        for cand in (msg,msg.rstrip(b'\0')):
            if hashlib.sha256(cand).hexdigest()==j['answer_sha256']: put(23,cand.decode());print('OK')
        break


if __name__ == '__main__':
    prev = calibration()
    for n in range(1, 25):
        pt = decrypt(n, prev)
        if n == 24:
            print('FLAG:', pt.decode()); break
        NOTES[n] = json.loads(pt)
        globals()['note%d' % n]()
        prev = ANS[n]
        print(f'note {n:2d} solved ->', prev[:60])
