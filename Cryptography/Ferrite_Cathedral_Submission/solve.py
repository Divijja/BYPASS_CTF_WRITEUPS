"""Ferrite Cathedral (BYPASS CTF) - complete solver, folios 11..61.

Usage (run in an EMPTY working directory; it writes f<N>.json, keys.json, a*.txt there):
    pip install numpy sympy ortools z3-solver pillow
    python solve.py /path/to/Ferrite_Cathedral.json

Folios 1-10 were solved in an earlier session whose scripts were not kept; their
results are reproduced through FOLIO10_ANSWERS below (the canonical answers of folio 10),
which decrypt folio 11. Every later folio is solved from its own data by the sections
below, in order. Each section is one of the original per-folio scripts, inlined
unchanged except that the shared helper imports were hoisted to the top.
The run ends by printing the decrypted folio 61, which is the flag.
"""
import sys,json,base64,zlib,hashlib,struct,itertools,collections,re
ARCHIVE_PATH=sys.argv[1] if len(sys.argv)>1 else 'Ferrite_Cathedral.json'
FOLIO10_ANSWERS=['HVQEBSZR7QO2M272VYAPU6FYRS4ZP22L','D7LLPCSQZ567SXLDTUER653Z76QGF2K6']

# ======================================================================
# SHARED HELPERS (originally lib.py, dec.py, polylib.py)
# ======================================================================
_D=json.load(open(ARCHIVE_PATH))
_ENT=_D['archive']['entries']
def dec(i,answers):
    c=bytes.fromhex(_ENT[i-1])
    ks=hashlib.shake_256(b'FC'+i.to_bytes(4,'big')+'\n'.join(answers).encode()).digest(len(c))
    return zlib.decompress(bytes(a^b for a,b in zip(c,ks))).decode()

import json,base64,zlib,hashlib,struct,itertools,collections,re
def load(n): return json.load(open(f'f{n}.json'))['cryptograms']
def obs(c): return {x['name']:(x['json'] if 'json' in x else base64.b64decode(x['base64']) if 'base64' in x else x) for x in c['observations']}
def nxt(n,a):
    for x in itertools.permutations(a) if False else [a,a[::-1]]:
        try:
            t=dec(n+1,x)
        except zlib.error: continue
        open(f'f{n+1}.json','w').write(t)
        K=json.load(open('keys.json'));K[str(n+1)]=x;json.dump(K,open('keys.json','w'))
        print('OPENED',n+1,len(t))
        if not t.lstrip().startswith('{'): print('FINAL FOLIO:',t);return  # folio 61 is the plain-text flag
        for c in json.loads(t)['cryptograms']:
            print('##',c['record'],'\n',c['specification'])
            names=[ob['name'] for ob in c['observations']];print(' -',len(names),names[:4])
        return
    print('FAIL',a)

def solve_mod(M,n,p):
    r=0;piv=[]
    for col in range(n):
        q=next((i for i in range(r,len(M)) if M[i][col]%p),None)
        if q is None: continue
        M[r],M[q]=M[q],M[r];inv=pow(M[r][col],-1,p);M[r]=[v*inv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][col]%p:
                f=M[i][col];M[i]=[(u-f*v)%p for u,v in zip(M[i],M[r])]
        piv.append(col);r+=1
    if any(M[i][n]%p for i in range(r,len(M))): return None
    s=[0]*n
    for i,col in enumerate(piv): s[col]=M[i][n]
    return s
def bw(pts,K,e,p):
    M=[[pow(x,i,p) for i in range(K+e)]+[-y*pow(x,i,p)%p for i in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    s=solve_mod(M,K+2*e,p);Q=s[:K+e];E=s[K+e:]+[1];q=[0]*K
    for i in range(K-1,-1,-1):
        q[i]=Q[i+e]
        for j in range(e+1): Q[i+j]=(Q[i+j]-q[i]*E[j])%p
    assert not any(Q);return q
def arch(data,c,h='archive_sha256'):
    assert hashlib.sha256(data).hexdigest()==c[h],'digest'
    return data[256:304].decode()

def parity_fit(rows,n,iters=3000):
    import random
    best=(-1,0);rows=list(rows)
    for it in range(iters):
        random.shuffle(rows);basis={}
        for f,t in rows:
            while f:
                h=f.bit_length()-1
                if h not in basis: basis[h]=(f,t);break
                f^=basis[h][0];t^=basis[h][1]
            if len(basis)==n: break
        c=0
        for h in sorted(basis):
            f,t=basis[h];t^=bin(f&c).count('1')&1
            if t:c|=1<<h
        sc=sum((bin(f&c).count('1')&1)==t for f,t in rows)
        if sc>best[0]:best=(sc,c)
        if it>50 and best[0]>=.8*len(rows):break
    return best

def pmul(a,b,p):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): r[i+j]=(r[i+j]+x*y)%p
    return r
def psqrt(D,p):
    # D low->high, even degree, returns R with R^2=D (leading root choice arbitrary) or None
    while D and D[-1]==0: D=D[:-1]
    n=len(D)-1
    if n%2: return None
    m=n//2;lc=D[-1]
    r=next((x for x in range(p) if x*x%p==lc),None) if p<10**7 else None
    if r is None: return None
    R=[0]*(m+1);R[m]=r;inv2r=pow(2*r,-1,p)
    for k in range(m-1,-1,-1):
        # coefficient of x^(m+k) in R^2 must equal D[m+k]
        s=sum(R[i]*R[m+k-i] for i in range(k+1,m+1) if 0<=m+k-i<=m and m+k-i!=k)%p  # excluding terms with R[k]
        R[k]=(D[m+k]-s)*inv2r%p
    sq=pmul(R,R,p)
    return R if sq==D+[0]*(len(sq)-len(D)) else None
def peval(c,x,p):
    v=0
    for a in reversed(c): v=(v*x+a)%p
    return v


# ======================================================================
# SECTION bootstrap: open folio 11
# ======================================================================
t=dec(11,FOLIO10_ANSWERS);open('f11.json','w').write(t);print('opened folio 11',len(t))

# ======================================================================
# SECTION s11.py
# ======================================================================
import json,base64,hashlib,collections
F=json.load(open('f11.json'))['cryptograms']
o={x['name']:x for x in F[0]['observations']}
c=o['card.json']['json']; cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in c['calibration']]
perm=[];mask=[]
for j in range(8):
    n,k,m=max((collections.Counter(a[k]^b[j] for a,b in cal).most_common(1)[0][::-1]+ (0,) for k in range(8)) and [(collections.Counter(a[k]^b[j] for a,b in cal).most_common(1)[0][1],k,collections.Counter(a[k]^b[j] for a,b in cal).most_common(1)[0][0]) for k in range(8)])
    perm.append(k);mask.append(m);print(j,k,m,n)
lanes=[base64.b64decode(o[f'lanes/{j}.bin']['base64']) for j in range(8)]
out=bytearray(len(lanes[0])*8)
for j in range(8):
    for r,v in enumerate(lanes[j]): out[r*8+perm[j]]=v^mask[j]
data=bytes(out[:c['size']])
print(hashlib.sha256(data).hexdigest()==c['archive_sha256'])
a1=data[256:304].decode()
S=F[1]['observations'][0]['json'];p=S['p']
pos={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(pos[(a,b)],y) for a,b,y in S['shares']]
def solve(M,n):
    r=0;piv=[]
    for col in range(n):
        q=next((i for i in range(r,len(M)) if M[i][col]),None)
        if q is None: continue
        M[r],M[q]=M[q],M[r];inv=pow(M[r][col],-1,p);M[r]=[v*inv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][col]:
                f=M[i][col];M[i]=[(u-f*v)%p for u,v in zip(M[i],M[r])]
        piv.append(col);r+=1
    s=[0]*n
    for i,col in enumerate(piv): s[col]=M[i][n]
    return s
K,e=12,9
M=[[pow(x,i,p) for i in range(K+e)]+[-y*pow(x,i,p)%p for i in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
s=solve(M,K+2*e);Q=s[:K+e];Ep=s[K+e:]+[1];quo=[0]*K
for i in range(K-1,-1,-1):
    quo[i]=Q[i+e]
    for j in range(e+1): Q[i+j]=(Q[i+j]-quo[i]*Ep[j])%p
assert not any(Q)
a2=','.join(map(str,quo))
print(a1,'|',a2,hashlib.sha256(a2.encode()).hexdigest()==S['answer_sha256'])
for o_ in ([a1,a2],[a2,a1]):
    try: s=dec(12,o_);open('f12.json','w').write(s);json.dump({'12':o_},open('keys.json','w'));print('F12 OK',len(s));print(s[:7000]);break
    except Exception as ex: print(ex)

# ======================================================================
# SECTION r12.py
# ======================================================================
# Folio 12, record 1 "Resonance Kernel": robust 9-tap kernel fit, then rotate + invert the filter
import json,zlib,random,numpy as np
F=json.load(open('f12.json'))['cryptograms']
o={x['name']:x['json'] for x in F[0]['observations']}
cal=o['impulse-calibration.json'];ring=o['shuffled-ring.json']
lo,hi=cal['coefficient_range'];blo,bhi=cal['bias_range'];T=cal['trials']
X=np.array([t[0]+[1] for t in T],float);Y=np.array([t[1] for t in T],float)
best=None
for it in range(20000):
    S=random.sample(range(len(T)),10)
    s=np.linalg.lstsq(X[S],Y[S],rcond=None)[0];k=np.rint(s).astype(int)
    if k[0]!=1 or k[:9].min()<lo or k[:9].max()>hi or not blo<=k[9]<=bhi: continue
    sc=int((X@k==Y).sum())
    if best is None or sc>best[0]: best=(sc,k)
    if sc==len(T)-cal['faults']: break
assert best[0]==len(T)-cal['faults'];k=[int(v) for v in best[1]];coef,bias=k[:9],k[9]
ys=ring['samples'];n=len(ys)
for r in range(n):
    y=ys[r:]+ys[:r];x=list(ring['history_oldest_first'])
    for v in y: x.append(v-bias-sum(coef[j]*x[-j] for j in range(1,9)))
    m=x[8:]
    if all(0<=c<128 for c in m) and zlib.crc32(bytes(m))==ring['message_crc32']: break
msg=bytes(m).decode();a1=msg+'|'+','.join(map(str,coef+[bias]))
print(a1);open('a12_1.txt','w').write(a1)

# ======================================================================
# SECTION q.py
# ======================================================================
import json,base64,zlib,numpy as np
F=json.load(open('f12.json'))['cryptograms']
o={x['name']:x for x in F[1]['observations']}
cap=np.frombuffer(base64.b64decode(o['capture.i16']['base64']),'<i2').astype(float)
pil=np.frombuffer(base64.b64decode(o['pilot.i16']['base64']),'<i2').astype(float)
R=o['receiver.json']['json']
def bounds(n,b,p):
    w=np.array([b+((i+1)%p==0) for i in range(n)]);return np.concatenate([[0],np.cumsum(w)]),w
best=[]
for b in R['base_candidates']:
    for p in R['extra_period_candidates']:
        e,w=bounds(400,b,p)
        ref=np.repeat([(-1)**i for i in range(400)],w)[:len(pil)]
        best.append((abs(ref@pil)/np.abs(pil).sum(),b,p))
_,b,p=max(best);print(sorted(best)[-3:])
nbits=16+504
e,w=bounds(nbits*31,b,p);L=e[-1];sync=np.array([1 if c=='1' else -1 for c in R['sync']])
C=[]
for k,code in enumerate(R['chip_candidates']):
    tpl=np.repeat(np.outer(sync,code).ravel(),w[:16*31])
    for s in range(513):
        if s+L<=len(cap): C.append((tpl@cap[s:s+len(tpl)],k,s))
C.sort(key=lambda t:-abs(t[0]))
seen=set();msgs=[]
for v,k,s in C:
    if any(k==K and abs(s-S)<8 for K,S in seen) : continue
    seen.add((k,s))
    if len(seen)>30: break
    cs=np.concatenate([[0],np.cumsum(cap[s:s+L])])
    chips=cs[e[1:]]-cs[e[:-1]]
    soft=chips.reshape(nbits,31)@np.array(R['chip_candidates'][k])*np.sign(v)
    bits=(soft[16:]>0).astype(int).reshape(7,72).T
    nib=[]
    for cw in bits:
        cw=list(cw);syn=0
        for i,x in enumerate(cw):
            if x: syn^=i+1
        if syn: cw[syn-1]^=1
        nib.append(cw[2]*8+cw[4]*4+cw[5]*2+cw[6])
    m=bytes(nib[i]*16+nib[i+1] for i in range(0,72,2))
    if zlib.crc32(m[:32])==int.from_bytes(m[32:],'big'):
        print(k,s,v,m);open('a12_2.txt','w').write(m[:32].decode());break
a=[open('a12_1.txt').read(),open('a12_2.txt').read()]
for x in (a,a[::-1]):
    try: t=dec(13,x);open('f13.json','w').write(t);K=json.load(open('keys.json'));K['13']=x;json.dump(K,open('keys.json','w'));print("F13",len(t));break
    except Exception as ex: print(ex)
for c in json.loads(t)['cryptograms']:
    print(c['record'],'\n',c['specification']); 
    for ob in c['observations']: print(ob['name'],len(json.dumps(ob)),json.dumps(ob)[:1500])

# ======================================================================
# SECTION s13.py
# ======================================================================
A,B=load(13)
o=obs(A);card=o.pop('card.json')
fr=collections.defaultdict(list)
for v in o.values():
    s,prev,l,crc=struct.unpack('>HIHI',v[:12]);st=v[12:]
    if len(st)!=l: continue
    k=(prev^s*41)&255;p=bytearray();last=0
    for x in st: last=x^last^k;p.append(last)
    if zlib.crc32(p)==crc: fr[s].append((prev,crc,bytes(p)))
data=b'';par=0
for s in sorted(fr):
    pr,crc,p=next(f for f in fr[s] if f[0]==par);data+=p;par=crc
assert par==card['terminal_crc'] and hashlib.sha256(data).hexdigest()==card['archive_sha256']
a1=data[256:304].decode()
o=obs(B);card=o.pop('card.json')
S=collections.defaultdict(dict)
for v in o.values():
    if zlib.crc32(v[:-4])==int.from_bytes(v[-4:],'big'): S[int.from_bytes(v[:2],'big')][v[2]]=v[3:-4]
data=b''
for s in sorted(S):
    d=S[s];miss=[i for i in range(6) if i not in d]
    if miss:
        x=bytes(192)
        for v in d.values(): x=bytes(a^b for a,b in zip(x,v))
        d[miss[0]]=x
    data+=b''.join(d[i] for i in range(6))
data=data[:card['size']];assert hashlib.sha256(data).hexdigest()==card['archive_sha256']
a2=data[256:304].decode();print(a1,a2)
nxt(13,[a1,a2])

# ======================================================================
# SECTION s14.py
# ======================================================================
import random
A,B=load(14)
o=obs(A)['observations.json'];p=o['p']
c=bw([(x,(y-x**9)%p) for x,y in o['observations']],9,5,p)+[1]
a1=','.join(str(x) for x in range(p) if sum(k*x**i for i,k in enumerate(c))%p==0);print(a1)
o=obs(B)['logic-samples.json'];print({k:(len(v),str(v)[:200]) if isinstance(v,(list,str)) else v for k,v in o.items()})
ex=o['examples']
mon=[m for m in range(256) if bin(m).count('1')<=2]
feat=lambda x: sum(1<<i for i,m in enumerate(mon) if x&m==m)
F=[feat(x) for x,_ in ex];n=len(mon)
funcs=[]
for bit in range(8):
    rows=[(F[i],(y>>bit)&1) for i,(_,y) in enumerate(ex)]
    best=(0,0)
    for it in range(200000):
        random.shuffle(rows);basis={}
        for f,t in rows:
            while f:
                h=f.bit_length()-1
                if h not in basis: basis[h]=(f,t);break
                f^=basis[h][0];t^=basis[h][1]
            if len(basis)==n: break
        c=0
        for h in sorted(basis):
            f,t=basis[h];t^=bin(f&c).count('1')&1
            if t: c|=1<<h
        sc=sum((bin(f&c).count('1')&1)==t for f,t in rows)
        if sc>best[0]: best=(sc,c);stall=0
        if it>300 and best[0]>=0.85*len(rows): break
    print(bit,best[0],len(rows),it);funcs.append(best[1])
perm=[sum((bin(feat(x)&funcs[b]).count('1')&1)<<b for b in range(8)) for x in range(256)]
assert len(set(perm))==256
inv={v:i for i,v in enumerate(perm)}
for k,v in o.items():
    if k=='ciphertext':
        v=bytes.fromhex(v) if isinstance(v,str) else bytes(v)
        msg=bytes(inv[x] for x in v).decode();print(msg, zlib.crc32(msg.encode())==o["crc32"])
a2=msg+'|'+bytes(perm).hex()
nxt(14,[a1,a2])

# ======================================================================
# SECTION s15.py
# ======================================================================
A,B=load(15)
def sha(a,h): return hashlib.sha256(a.encode()).hexdigest()==h
o=obs(A)['observations.json'];p=o['p']
a,b=solve_mod([[s,u,t] for s,u,t in o['probes']],2,p)
s=o['terminal'];ai=pow(a,-1,p)
for u in o['inputs'][::-1]: s=(s-b*u)*ai%p
a1=str(s);o2=obs(B)['observations.json']
perm={u:v for _,u,v in o2['probes']}
inv={v:u for u,v in perm.items()}
a2=','.join(str(inv[t]) for t in o2['target'])
print(sha(a1,o['answer_sha256']),sha(a2,o2['answer_sha256']))
nxt(15,[a1,a2])

# ======================================================================
# SECTION s16.py
# ======================================================================
A,B=load(16)
o=obs(A)['observations.json'];v=[int(x) for x in o['terminal']]
for i,j,c in o['operations'][::-1]: v[i]-=c*v[j]**2
a1=','.join(map(str,v))
o=obs(B);K=o['known-experiments.json'];par=lambda x:bin(x).count('1')&1
def xs(bits):
    h=0;r=[]
    for b in bits:
        x=(h<<1)|int(b);r.append(x);h=x&15
    return r
masks=[];pol=[]
for ch in range(3):
    best=max((sum((par(x&m)^q)==int(t['output'][3*i+ch]) for t in K['training'] for i,x in enumerate(xs(t['input']))),m,q) for m in range(1,32) for q in (0,1))
    masks.append(best[1]);pol.append(best[2])
enc=o['capture.json']['encoded'];cost={0:(0,'')}
for i in range(len(enc)//3):
    new={}
    for h,(c,path) in cost.items():
        for b in (0,1):
            x=(h<<1)|b
            d=c+sum((par(x&masks[k])^pol[k])!=int(enc[3*i+k]) for k in range(3))
            n=x&15
            if n not in new or d<new[n][0]: new[n]=(d,path+str(b))
    cost=new
bits=cost[0][1][:-4];m=int(bits,2).to_bytes(len(bits)//8,'big')
assert zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big')
a2=m[:-4].decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pol))
print(a1[:80],a2);nxt(16,[a1,a2])

# ======================================================================
# SECTION s17.py
# ======================================================================
import heapq
A,B=load(17)
o=obs(A)['observations.json'];print([k for k in o])
P=o['probes'];cols=[]
for j in range(7):
    ok=[]
    for k in range(7):
        m={}
        if all(m.setdefault(c[i+j],p[i+k])==p[i+k] for p,c in P for i in range(0,len(p),7)) and len(set(m.values()))==len(m): ok.append((k,m))
    assert len(ok)==1,len(ok);cols.append(ok[0])
ct=o['target']
M={}
for k,m in cols: M.update(m)
assert len(M)==len(set(M.values()))==32,len(M)
out=[None]*len(ct)
for i in range(0,len(ct),7):
    for j,(k,m) in enumerate(cols): out[i+k]=M[ct[i+j]]
a1=''.join(out)[:o['length']];assert hashlib.sha256(a1.encode()).hexdigest()==o['answer_sha256'];print(a1,{k:o[k] for k in o if k!='probes'})
o=obs(B)['labyrinth.json'];print({k:o[k] for k in o if k!='rows'})
G=o['rows'];limit=next((o[k] for k in o if 'lim' in k or 'max' in k),10**6)
pos=next((r,c) for r,l in enumerate(G) for c,ch in enumerate(l) if ch=='S')
Q=[(0,'',pos,0,0,0)];seen=set()
while Q:
    t,path,(r,c),keys,doors,sw=heapq.heappop(Q)
    if G[r][c]=='X': break
    s=(r,c,keys,doors,sw,t%5)
    if s in seen: continue
    seen.add(s)
    for d,dr,dc in [('D',1,0),('L',0,-1),('R',0,1),('U',-1,0),('W',0,0)]:
        nr,nc=r+dr,c+dc
        if not(0<=nr<len(G) and 0<=nc<len(G[nr])) or G[nr][nc]=='#': continue
        ch=G[nr][nc];nt=t+(3 if ch=='~' and d!='W' else 1);k,dd,s2=keys,doors,sw
        if nt>limit: continue
        if d!='W':
            if ch in 'ABC':
                b=1<<'ABC'.index(ch)
                if not dd&b:
                    if not k&b: continue
                    dd|=b
            if ch=='!' and sw!=15: continue
            if ch=='%' and sw&5!=5: continue
            if ch=='?' and nt%5 not in (0,1): continue
            if ch=='X' and not(dd==7 and sw==15): continue
            if ch in 'abc': k|=1<<'abc'.index(ch)   # key bits double as picked-up flags
            if ch in '1234': s2^=1<<(int(ch)-1)
        heapq.heappush(Q,(nt,path+d,(nr,nc),k,dd,s2))
a2=f'{t}|{path}';print(a2)
if 'answer_sha256' in o: print(hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
nxt(17,[a1,a2])

# ======================================================================
# SECTION s18.py
# ======================================================================
import random
A,B=load(18)
o=obs(A)['phase-mesh.json'];p=o['modulus'];N=o['nodes']
E_=o['readings']
ix={n:i for i,n in enumerate(N)}
def rec(e):
    if isinstance(e,dict): v=list(e.values())
    else: v=e
    return v
R_=[rec(e) for e in E_];adj=collections.defaultdict(list)
for eid,a,b,d in R_: adj[a].append((b,-d));adj[b].append((a,d))
if False: N2=range(len(N));an=ix[o['anchor'][0]]
else: N2=N;an=o['anchor'][0]
best=None
for trial in range(30):
    ph={n:random.randrange(p) for n in N2};ph[an]=o['anchor'][1]
    # seed from anchor spanning votes
    for n,d in adj[an]: ph[n]=(o['anchor'][1]-d)%p
    for it in range(60):
        ch=0
        for n in N2:
            if n==an: continue
            v=collections.Counter((ph[m]+d)%p for m,d in adj[n]).most_common(1)[0][0]
            ch+=v!=ph[n];ph[n]=v
        if not ch: break
    bad=[eid for eid,a,b,d in R_ if (ph[b]-ph[a]-d)%p]
    if best is None or len(bad)<len(best[0]): best=(bad,ph)
    if len(bad)<=260: break
bad,ph=best;print(len(bad))
a1=','.join(str(ph[n]) for n in N2)+'|'+','.join(map(str,sorted(bad)))
o=obs(B)['observations.json'];print({k:v for k,v in o.items() if k!='weights'})
W=o['weights'];n=len(W);tw=o['sum'];tc=o['check']
def half(r):
    R=[(0,0,0,())]
    for i in r: R+=[(s+W[i],c+(i+1)**3,m+1,t+(i,)) for s,c,m,t in R]
    return R
L=collections.defaultdict(list)
for s,c,m,t in half(range(17)): L[(s,c,m)].append(t)
md=o.get('modulus')
sols=[t0+t for s,c,m,t in half(range(17,34)) for t0 in L.get((tw-s,tc-c,15-m),[])]
print(len(sols));a2=','.join(map(str,sorted(sols[0])));assert hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'];print('faults',load(18)[0]['observations'][0]['json']['faults'])
nxt(18,[a1,a2])

# ======================================================================
# SECTION s19.py
# ======================================================================
A,B=load(19)
o=obs(A)['observations.json'];p=65537
lg={pow(3,e,p):e for e in range(65536)}
es=[lg[c] for _,c in o['calibration']]
a1=''.join(chr(pow(t,pow(es[j%8],-1,65536),p)) for j,t in enumerate(o['target']))
o=obs(B);c=o['card.json'];S=c['samples']
pl=[]
for i in range(8):
    d=o[f'planes/{i}.rle'];b=[]
    for k in range(0,len(d),5): b+=[d[k]]*int.from_bytes(d[k+1:k+5],'little')
    pl.append(b)
exp=[sum(pl[i][n]<<i for i in range(8)) for n in range(c['size'])]
m=[];
for j in range(8):
    sc,k,q=max((sum(((s>>k)&1)^q==(t>>j)&1 for s,t in S),k,q) for k in range(8) for q in (0,1));m.append((k,q))
assert len({k for k,_ in m})==8
data=bytes(sum((((v>>j)&1)^q)<<k for j,(k,q) in enumerate(m)) for v in exp)
a2=arch(data,c);print(a1,a2);nxt(19,[a1,a2])

# ======================================================================
# SECTION s20.py
# ======================================================================
import random
A,B=load(20)
o=obs(A)['inscriptions.json'];AL=o['alphabet'];L=o['original_length']
def ed(a,b):
    pr=list(range(len(b)+1))
    for i,x in enumerate(a):
        c=[i+1]
        for j,y in enumerate(b): c.append(min(pr[j]+(x!=y),pr[j+1]+1,c[j]+1))
        pr=c
    return pr[-1]
def score(s,C):
    d=[ed(s,c) for c in C];return sum(max(0,x-2)*100+x for x in d),max(d)
def moves(s):
    for i in range(L):
        for a in AL: yield s[:i]+a+s[i+1:]
    for i in range(L):
        t=s[:i]+s[i+1:]
        for j in range(L):
            for a in AL: yield t[:j]+a+t[j:]
def recon(r):
    C=r['copies'];ok=lambda s:zlib.crc32(s.encode())==r['crc32']
    for trial in range(40):
        s=(random.choice(C)+random.choice(AL)*2)[:L];cur=score(s,C)[0]
        while True:
            for i in range(L):
                pass
            best=cur;bs=s
            for t in set(t for t in moves(s)):
                sc=0
                for c in C:
                    x=ed(t,c);sc+=max(0,x-2)*100+x
                    if sc>=best: break
                if sc<best: best,bs=sc,t;break
            if bs==s: break
            s,cur=bs,best
        if score(s,C)[1]<=2:
            if ok(s): return s
            for t in moves(s):
                if ok(t) and score(t,C)[1]<=2: return t
    raise Exception('no')
a1=''.join(recon(r) for r in sorted(o['records'],key=lambda r:r['index']));print(a1,flush=True);open('a20_1','w').write(a1)
o=obs(B)['telegraph.json'];bits=o['transmitted_bits'];n=len(bits);pl=o['partial_lengths']
miss=[k for k,v in pl.items() if v is None]
order=[i for l in range(4) for i in range(l,n,4)]
(w1,w2)=o['burst_windows']
def bursts(w): return [(s,l) for l in o['burst_lengths'] for s in range(w[0],w[1]-l+1)]
def codes(lens):
    code=0;prev=0;d={}
    for l,ch in sorted((l,c) for c,l in lens.items()):
        code<<=l-prev;prev=l
        if code>=1<<l: return None
        d[format(code,f'0{l}b')]=ch;code+=1
    return d
found=None
for perm in itertools.permutations(o['erased_length_multiset']):
    d=codes({**pl,**dict(zip(miss,perm))})
    if not d: continue
    for b1 in bursts(w1):
        for b2 in bursts(w2):
            t=list(map(int,bits))
            for s,l in (b1,b2):
                for i in range(s,s+l): t[i]^=1
            src=[0]*n
            for k,i in enumerate(order): src[i]=t[k]
            out='';cur=''
            for x in src:
                cur+='01'[x]
                if cur in d: out+=d[cur];cur=''
                elif len(cur)>8: break
            if not cur and len(out)==o['plaintext_length'] and zlib.crc32(out.encode())==o['crc32']:
                found=out+'|'+f'{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}'+'|'+','.join(f'{c}:{l}' for c,l in sorted(zip(miss,perm)))
        if found: break
    if found: break
print(found);nxt(20,[a1,found])

# ======================================================================
# SECTION s21.py
# ======================================================================
import random
A,B=load(21)
o=obs(A)['observations.json'];p=o['p'];P=o['probes']
while True:
    S=random.sample(P,7);R=[solve_mod([x+[1,y[r]] for x,y in S],7,p) for r in range(6)]
    if any(r is None for r in R): continue
    good=sum(sum((sum(a*b for a,b in zip(R[r],x+[1]))-y[r])%p!=0 for r in range(6))==0 for x,y in P)
    if good>=25: break
out=[]
for y in o['target']:
    x=solve_mod([R[r][:6]+[(y[r]-R[r][6])%p] for r in range(6)],6,p);out+=x
a1=bytes(out).rstrip(b'\0').decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==o['answer_sha256'])
def cw(n):
    d=[(n>>k)&1 for k in (3,2,1,0)];c=[0,0,d[0],0,d[1],d[2],d[3]]
    c[0]=c[2]^c[4]^c[6];c[1]=c[2]^c[5]^c[6];c[3]=c[4]^c[5]^c[6];return c
o=obs(B);T=o['codebook-calibration.json']['training'];c=o['capture.json']
m=[max((sum((cw(n)[k]^q)==ob[j] for n,ob in T),k,q) for k in range(7) for q in (0,1))[1:] for j in range(7)]
print(m,len(T));assert len({k for k,_ in m})==7
W=c['word_count'];b=c['bits']
for order in itertools.permutations(range(7)):
    for mode in (0,1):
        nib=[]
        for w in range(W):
            word=[0]*7
            for plane,j in enumerate(order):
                k,q=m[j];word[k]=int(b[plane*W+w] if mode==0 else b[w*7+plane])^q
            sy=0
            for i,x in enumerate(word):
                if x:sy^=i+1
            if sy: word[sy-1]^=1
            nib.append(word[2]*8+word[4]*4+word[5]*2+word[6])
            if w==15 and not all(32<=nib[i]*16+nib[i+1]<127 for i in range(0,16,2)): break
        if len(nib)<W: continue
        msg=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2))
        if zlib.crc32(msg[:-4])==int.from_bytes(msg[-4:],'big'): break
    else: continue
    break
print(order,mode,msg)
a2=msg[:-4].decode()+'|'+','.join(str(k) for k,_ in m)+'|'+''.join(str(q) for _,q in m)
nxt(21,[a1,a2])

# ======================================================================
# SECTION s22.py
# ======================================================================
A,B=load(22)
o=obs(A)
fx=o['assembler-fixtures.json']['fixtures']
order=[];mask=[]
for j in range(3):
    pk=[bytes.fromhex(f['packed']) for f in fx]
    sc,k,m=max((collections.Counter(p[j]^f['logical'][k] for p,f in zip(pk,fx)).most_common(1)[0][1],k,collections.Counter(p[j]^f['logical'][k] for p,f in zip(pk,fx)).most_common(1)[0][0]) for k in range(3))
    order.append(k);mask.append(m)
def unpack(h):
    b=bytes.fromhex(h);r=[]
    for i in range(0,len(b),3):
        L=[0]*3
        for j in range(3): L[order[j]]=b[i+j]^mask[j]
        r.append(L)
    return r
T=[(bytes.fromhex(t['before']),unpack(t['packed_stream']),bytes.fromhex(t['exported_after'])) for t in o['compound-traces.json']['traces']]
ops=sorted({i[0] for _,p,_ in T for i in p});print(order,mask,ops,max(i[1] for _,p,_ in T for i in p),max(i[2] for _,p,_ in T for i in p))
cand=[set(range(16)) for _ in range(16)]
for s,p,e in T:
    wr={a%16 for _,a,b in p}; mb={b%16 for _,a,b in p}
    for i in range(16):
        cand[i]-={r for r in cand[i] if r not in wr and r not in mb and e[i]!=s[r]}
print([sorted(c) for c in cand])
perm=[c.pop() if len(c)==1 else None for c in cand];assert sorted(perm)==list(range(16))
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,n,a,b):
    a%=16
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+b)&255
    elif n=='ROL': k=b%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': c=b%16;r[a],r[c]=r[c],r[a]
    elif n=='MIX': r[a]=(r[a]+r[b%16])&255
    elif n=='MUL': r[a]=(r[a]*(b|1))&255
    else: r[a]^=r[b%16]
def ok(mp,t):
    s,p,e=t;r=list(s)
    for c,a,b in p:
        if c not in mp: return True
        step(r,mp[c],a,b)
    return all(e[i]==r[perm[i]] for i in range(16))
sols=[]
def rec(mp):
    if len(mp)==len(ops): sols.append(dict(mp));return
    c=ops[len(mp)]
    for n in N:
        if n in mp.values(): continue
        mp[c]=n
        if all(ok(mp,t) for t in T): rec(mp)
        del mp[c]
rec({});print(sols)
mp=sols[0]
r=[0]*16
ex=bytes.fromhex(o['terminal.json']['exported'])
for i in range(16): r[perm[i]]=ex[i]
pr=unpack(o['program.bin'].hex())
for c,a,b in pr[::-1]:
    n=mp[c];a%=16
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]-b)&255
    elif n=='ROL': k=(8-b%8)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': d=b%16;r[a],r[d]=r[d],r[a]
    elif n=='MIX': assert b%16!=a;r[a]=(r[a]-r[b%16])&255
    elif n=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
    else: assert b%16!=a;r[a]^=r[b%16]
a1=bytes(r).hex()+'|'+','.join(map(str,order))+'|'+','.join(map(str,mask))+'|'+','.join(map(str,perm))+'|'+','.join(f'{c}:{mp[c]}' for c in ops)
o=obs(B)['observations.json'];print([k for k in o])
P=o['probes'];m=[]
for j in range(32):
    sc,k,q=max((sum(((x>>k)&1)^q==(y>>j)&1 for x,y in P),k,q) for k in range(32) for q in (0,1));m.append((k,q))
assert len({k for k,_ in m})==32
tg=o['target']
out=b''.join(sum((((y>>j)&1)^q)<<k for j,(k,q) in enumerate(m)).to_bytes(4,'little') for y in tg)
a2=out.rstrip(b'\0').decode()
if 'length' in o: a2=out[:o['length']].decode()
print(a1[:90],a2,hashlib.sha256(a2.encode()).hexdigest()==o.get('answer_sha256'))
nxt(22,[a1,a2])

# ======================================================================
# SECTION s23.py
# ======================================================================
import numpy as np
A,B=load(23)
o=obs(A);c=o['calibration.json'];F=c['feature_pairs']
perm=[]
for j in range(8):
    n,k=max((sum(f['sensor_b'][j]==f['canonical'][k] for f in F),k) for k in range(8));perm.append(k);assert n>=13
Q=c['quantum']
gb=max((sum((g*r['level']+b)//Q*Q==r['reading'] for r in c['gain_calibration']),g,b) for g in c['gain_options'] for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1))
allg=[(g,b) for g in c['gain_options'] for b in range(-65,66) if sum((g*r['level']+b)//Q*Q==r['reading'] for r in c['gain_calibration'])==gb[0]]
print(perm,gb,allg)
_,g,b=gb
ra=o['instrument-a.json']['rows'];rb=o['instrument-b.json']['rows']
X=np.array([[1]+r['features'] for r in ra]);y=np.array([r['reading'] for r in ra])
XB=[]
for r in rb:
    v=[0]*8
    for j,k in enumerate(perm): v[k]=r['features'][j]
    XB.append([1]+v)
XB=np.array(XB);yb=np.array([r['reading'] for r in rb])
rng=np.random.default_rng(1);found=None
for it in range(400000):
    I=rng.choice(len(ra),9,replace=False)
    try: s=np.linalg.solve(X[I].astype(float),y[I].astype(float))
    except: continue
    w=np.rint(s).astype(int)
    if np.abs(w).max()>27 or np.abs(s-w).max()>1e-6: continue
    okA=X@w==y; okB=(g*(XB@w)+b)//Q*Q==yb
    if (~okA).sum()==o['instrument-a.json']['bad_count'] and (~okB).sum()==o['instrument-b.json']['bad_count']: found=w;break
w=found
rej=sorted([r['id'] for r,k in zip(ra,okA) if not k]+[r['id'] for r,k in zip(rb,okB) if not k])
a1=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{g},{b}|'+','.join(rej)
o=obs(B)['observations.json'];bs=o['bases']
def dg(n):
    d=[]
    for q in bs: d.append(n%q);n//=q
    return d
P=[(dg(n),e) for n,e in o['probes']]
pm=[]
for j in range(11):
    cs=[k for k in range(11) if all(e[j]==d[k] for d,e in P)];assert len(cs)==1,cs;pm.append(cs[0])
d=[0]*11
for j,k in enumerate(pm): d[k]=o['target'][j]
n=0;m=1
for q,x in zip(bs,d): n+=x*m;m*=q
a2=str(n);print(a1[:100],a2,hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
for gg in allg[:]:
    a1=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{gg[0]},{gg[1]}|'+','.join(rej)
    nxt(23,[a1,a2])

# ======================================================================
# SECTION s24.py
# ======================================================================
A,B=load(24)
o=obs(A)['observations.json']
T={(s,i):(out,n) for s,i,out,n in o['probes']}
s=0;r=[]
for y in o['target']:
    c=[(i,n) for (st,i),(out,n) in T.items() if st==s and out==y];assert len(c)==1;r.append(c[0][0]);s=c[0][1]
a1=''.join(map(str,r))
o=obs(B);c=o['binary-calibration.json'];W=c['width'];tr=c['traces']
masks=[parity_fit([(x|1<<W,(y>>j)&1) for x,y in tr],W+1) for j in range(W)]
print([m[0] for m in masks],len(tr))
fwd=lambda x:sum((bin((x|1<<W)&m).count('1')&1)<<j for j,(_,m) in enumerate(masks))
off=fwd(0);img={}
for k in range(W):
    v=fwd(1<<k)^off;t=1<<k
    while v:
        h=v.bit_length()-1
        if h not in img: img[h]=(v,t);break
        v^=img[h][0];t^=img[h][1]
    assert v
def inv(y):
    y^=off;x=0
    while y:
        h=y.bit_length()-1;y^=img[h][0];x^=img[h][1]
    return x
key=[k for k in c if k not in('width','traces')]+[k for k in o if k!='binary-calibration.json'];print(key)
m=c.get('main') or c.get('target') or c.get('capture')
if m is None:
    v=o[[k for k in o if k!='binary-calibration.json'][0]]
    m=v if isinstance(v,(list,bytes)) else next(x for x in v.values() if isinstance(x,list))
a2=','.join(f'{inv(y):05x}' for y in m)
print(a1,a2[:60]);nxt(24,[a1,a2])

# ======================================================================
# SECTION s25.py
# ======================================================================
import random,z3
A,B=load(25)
o=obs(A);c=o['calibration.json'];p=c['modulus'];L=c['channel_labels']
# perm[j] = canonical index stored in exported slot j
perm=[max((sum(l['exported'][j]==l['canonical'][k] for l in L),k) for k in range(6))[1] for j in range(6)]
assert sorted(perm)==list(range(6))
def canon(v):
    r=[0]*6
    for j,k in enumerate(perm): r[k]=v[j]
    return r
S=[(s['id'],s['stimulus'],canon(s['exported'])) for s in c['samples']]
while True:
    R=random.sample(S,7);M=[solve_mod([x+[1,y[r]] for _,x,y in R],7,p) for r in range(6)]
    if any(m is None for m in M): continue
    bad=[i for i,x,y in S if any((sum(a*b for a,b in zip(M[r],x+[1]))-y[r])%p for r in range(6))]
    if len(bad)==c['sample_faults']: break
k=o['capture.json'];fb=k['initial_feedback'];AL=k['alphabet'];msg=''
for blk in k['blocks']:
    y=canon(blk)
    z=solve_mod([M[r][:6]+[(y[r]-M[r][6])%p] for r in range(6)],6,p)
    msg+=''.join(AL[(a-f)%p] for a,f in zip(z,fb));fb=y
if 'length' in k: msg=msg[:k['length']]
print({x:v for x,v in k.items() if x not in('blocks','alphabet')})
a1=msg+'|'+','.join(sorted(bad))
o=obs(B)['cages.json'];V=[z3.Int(f'v{i}') for i in range(64)];s=z3.Solver()
s.add([z3.And(v>=1,v<=8) for v in V])
for i in range(8): s.add(z3.Distinct(V[8*i:8*i+8]),z3.Distinct(V[i::8]))
for g in o['cages']: s.add(sum(V[i] for i in g['cells'])==g['sum'])
for i,d in o['givens']: s.add(V[i]==d)
assert s.check()==z3.sat
a2=''.join(str(s.model()[v]) for v in V)
if 'answer_sha256' in o: print(hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
print(msg,a2)
nxt(25,[a1,a2])

# ======================================================================
# SECTION s26.py
# ======================================================================
import z3
A,B=load(26)
c=obs(A)['parallel-corpus.json']
def parse(u):
    S=O=V=None
    for w in u.split():
        if w[-2:] in('ak','um','es') and not w.endswith(('il','or')): V=(w[:-2],w[-2:])
        elif w[:2]=='qu': assert S is None,u;S=w[2:]
        else: assert w[:2]=='za',u;O=w[2:]
    return S,V,O
T={'ak':'past','um':'present','es':'future'}
N=collections.defaultdict(collections.Counter);Vb=collections.defaultdict(collections.Counter)
for e in c['examples']:
    S,V,O=parse(e['utterance']);g=e['gloss']
    assert T[V[1]]==g[5] or g[5]=='?'
    for body,n,num in ((S,g[0],g[1]),(O,g[3],g[4])):
        if n!='?': N[body][(n,num)]+=1
    if g[2]!='?': Vb[V[0]][g[2]]+=1
assert all(len(v)==1 for v in N.values()) and all(len(v)==1 for v in Vb.values())
out=[]
for q in c['queries']:
    S,V,O=parse(q);g=[]
    def noun(b):
        if b in N: return list(next(iter(N[b])))
        stem,num=(b[:-2],'one') if b.endswith('il') else (b[:-2],'many')
        hits={v[0] for k,x in N.items() for v in x if k.rstrip('ilor')==b.rstrip('ilor') or (k.startswith(stem.rstrip('v')) and k[len(stem.rstrip('v')):] in('il','or','vor'))}
        print('unseen noun',b,hits);return [hits.pop() if len(hits)==1 else '??',num]
    v=next(iter(Vb[V[0]])) if V[0] in Vb else (print('unseen verb',V[0]) or '??')
    out.append('-'.join(noun(S)+[v]+noun(O)+[T[V[1]]]))
a1='|'.join(out);print(a1.count('??'))
o=obs(B)['seating.json'];names=o['names'];X={n:z3.Int(n) for n in names};s=z3.Solver()
s.add(z3.Distinct(*X.values()),*[z3.And(x>=0,x<10) for x in X.values()])
for k in o['constraints']:
    a,b,v=X[k['a']],X[k['b']],k['value'];d=z3.If(a>b,a-b,b-a);t=k['kind']
    s.add(d==v if t=='distance' else a<b if t=='before' else d%2==v if t=='parity' else d>=v)
assert s.check()==z3.sat;m=s.model();a2=','.join(sorted(names,key=lambda n:m[X[n]].as_long()))
if '??' not in a1: nxt(26,[a1,a2])
json.dump([a1,a2],open('a26.json','w'))

# ======================================================================
# SECTION s27.py
# ======================================================================
import z3,functools
A,B=load(27)
o=obs(A)['projection.json']
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
M=o['measurements'];m=len(M);rows=[];lo=[];hi=[]
def add(c,l,h): rows.append(c);lo.append(l);hi.append(h)
for i in range(6):
    for idx,tot in ((range(6*i,6*i+6),o['row_totals'][i]),(range(i,36,6),o['column_totals'][i])):
        c=np.zeros(36+m);c[list(idx)]=1;add(c,tot,tot)
for n,x in enumerate(M):
    c=np.zeros(36+m);c[:36]=x['mask'];U=150
    c[36+n]=-U;add(c,-np.inf,x['reading']);c=c.copy();c[36+n]=U;add(c,x['reading'],np.inf)
c=np.zeros(36+m);c[36:]=1;add(c,0,7)
r=milp(c,constraints=LinearConstraint(np.array(rows),lo,hi),integrality=np.ones(36+m),bounds=Bounds(0,[3]*36+[1]*m),options={'time_limit':250})
v=[int(round(x)) for x in r.x[:36]]
a1=''.join(map(str,v))+'|'+','.join(sorted(x['id'] for x in M if sum(a*b for a,b in zip(x['mask'],v))!=x['reading']))
print(a1,len(M))
o=obs(B)['parse.json'];print({k:o[k] for k in o if k not in('terminals','leaf_costs','rules','symbols')})
t=o['terminals'];lc=o['leaf_costs'];R=o['rules']
@functools.lru_cache(None)
def best(A_,i,j):
    if j-i==1: return (lc[A_][t[i]],f'{A_}({t[i]})')
    c=[]
    for P,l,r,w in R:
        if P!=A_: continue
        for k in range(i+1,j):
            x,y=best(l,i,k),best(r,k,j)
            c.append((x[0]+y[0]+w,f'{A_}({x[1]},{y[1]})'))
    return min(c) if c else (10**9,'~')
cost,tree=best(o.get('root','A'),0,len(t));a2=f'{cost}|{tree}'
if 'answer_sha256' in o: print(hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
print(a2[:80]);json.dump([a1,a2],open('a27.json','w'))
nxt(27,[a1,a2])

# ======================================================================
# SECTION s28.py
# ======================================================================
import io,random,numpy as np
from PIL import Image
A,B=load(28)
o=obs(A);card=o['plate-card.json']
im=lambda b:np.array(Image.open(io.BytesIO(b)).convert('RGB'))[:,:,::-1]
frames=[]
for n in range(4):
    r=im(o[f'plate-{n}-reference.bmp']);e=im(o[f'plate-{n}-exposed.bmp']);H,W=r.shape[:2]
    pts=[[(int(x),int(y)) for y,x in zip(*np.where((r==c).all(axis=2)))] for c in card['fiducial_bgr']]
    S=set(pts[2]);got=set()
    for p0 in pts[0]:
        for p1 in pts[1]:
            dx,dy=p1[0]-p0[0],p1[1]-p0[1]
            if (dx and dy) or not(dx or dy): continue
            for vx,vy in ((-dy,dx),(dy,-dx)):
                if (p0[0]+vx,p0[1]+vy) not in S: continue
                C=[(p0[0]+x*dx+y*vx,p0[1]+x*dy+y*vy,x,y) for y in range(1,16) for x in range(1,16)]
                if not all(0<=a<W and 0<=b<H for a,b,_,_ in C): continue
                for c in range(3):
                    bits=[int(r[b,a,(x+2*y+c)%3]^e[b,a,(x+2*y+c)%3])&1 for a,b,x,y in C][:208]
                    f=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                    if zlib.crc32(f[:22])==int.from_bytes(f[22:],'big') and f[1]==20 and f[0]<3: got.add(f)
    print(n,len(got));frames+=list(got)
a1=None
for t in itertools.permutations(frames,3):
    if [f[0] for f in t]==[0,1,2]:
        m=b''.join(f[2:22] for f in t)
        if zlib.crc32(m)==card['combined_crc32']: a1=m.decode()
print(a1)
o=obs(B);cap=o['captures.json'];ch={c['channel']:c for c in o['channel-calibration.json']['channels']}
res={}
for r in cap['records']:
    c=ch[r['channel']];p=c['modulus'];T=c['test_vectors'];best=(0,)
    for (x1,y1),(x2,y2) in itertools.combinations(T,2):
        if (x1-x2)%p==0: continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        sc=sum((g*x+b-y)%p==0 for x,y in T)
        if sc>best[0]: best=(sc,g,b)
        if sc>=len(T)-2: break
    res[r['channel']]=(p,(r['captured']-best[2])*pow(best[1],-1,p)%p)
while True:
    x,m=0,1
    for k in random.sample(list(res),17):
        p,v=res[k];x+=m*((v-x)*pow(m,-1,p)%p);m*=p
        if m>>165: break
    bad=[k for k,(p,v) in res.items() if x%p!=v]
    if x>>150==0 and len(bad)==5: break
assert hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']
a2=f'{x}|'+','.join(sorted(bad));print(a2,len(res))
nxt(28,[a1,a2])

# ======================================================================
# SECTION p29m.py
# ======================================================================
from collections import Counter
A=load(29)[0];o=obs(A);cal=o['codec-calibration.json']
tab=[None]*95
for w in cal['witnesses']: tab[w['index']]=Counter(w['observations']).most_common(1)[0][0]
assert None not in tab and len(set(tab))==95
def ibwt(L,p):
    n=len(L);order=sorted(range(n),key=lambda i:(L[i],i))
    out=[];j=order[p]
    for _ in range(n): out.append(L[j]);j=order[j]
    return bytes(out)

import re
from collections import defaultdict
files=[o[n] for n in sorted(o) if n.startswith('weaves')]
def mtf(rs,t):
    t=list(t);L=[]
    for i in range(0,len(rs),2):
        cnt,idx=rs[i],rs[i+1]
        if cnt==0 or idx>=len(t): return None,None
        ch=t.pop(idx);t.insert(0,ch);L+=[ch]*cnt
    return bytes(L),t

def mtf2(rs,t):
    t=list(t);L=[]
    for i in range(0,len(rs),2):
        cnt,idx=rs[i],rs[i+1]
        if cnt==0 or idx>=len(t): return None
        for _ in range(cnt):
            ch=t.pop(idx);t.insert(0,ch);L.append(ch)
    return bytes(L)
res={}
for n in sorted(o):
    if not n.startswith('weaves'): continue
    b=o[n];crc,size,prev=struct.unpack('>IHB',b[:7]);L=mtf2(b[7:],tab)
    if L is None or len(L)!=size: continue
    for p in range(size):
        P=ibwt(L,p)
        if zlib.crc32(P)==crc: res[P]=(n,prev,crc)
for P,v in sorted(res.items()): print(P,v)
Ps=sorted(res)
for cand in [b''.join(Ps),b''.join(P[3:] for P in Ps),b'\n'.join(Ps)]:
    print(hashlib.sha256(cand).hexdigest())
print(o['archive-card.json'])
ansA=''.join(P[3:].decode() for P in Ps)
open('a29.txt','w').write(ansA)

# ======================================================================
# SECTION p29b.py
# ======================================================================
import json,numpy as np
S=json.load(open('f29.json'))['cryptograms'][1]['observations'][0]['json']
imp=S['impulses'];T=len(imp)
X0,V0,D=np.meshgrid(np.arange(-150,151),np.arange(-50,51),np.arange(12,49),indexing='ij')
x=X0.ravel().astype(np.int64);v=V0.ravel().astype(np.int64);d=D.ravel().astype(np.int64)
xs=np.zeros((T,x.size),np.int64)
for t in range(T):
    v=v+imp[t]-np.floor_divide(x,d);x=x+v;xs[t]=x
ok=np.where((x==S['final_position'])&(v>=-460)&(v<=460))[0]
print(len(ok))
R=S['readings']
for i in ok:
  for k in range(-3,4):
    for g in S['gain_options']:
      pts=[(r['tick'],r['sensor']-g*xs[r['tick']+k,i]) for r in R if 0<=r['tick']+k<T]
      from collections import Counter
      b,c=Counter(p[1] for p in pts).most_common(1)[0]
      if c>=len(R)-6 and -600<=b<=600:
        bad=sorted(t for t,y in pts if y!=b)
        print(X0.ravel()[i],V0.ravel()[i],D.ravel()[i],v[i],k,g,b,bad,c,len(pts))
        ans29b=f"{X0.ravel()[i]},{V0.ravel()[i]},{D.ravel()[i]},{v[i]},{k},{g},{b}|"+",".join(map(str,bad))

# ======================================================================
# SECTION FOLIO 29 -> open folio 30
# ======================================================================
# glue: the two folio-29 answers were combined into the key by hand during the solve
nxt(29,[open('a29.txt').read(),ans29b])

# ======================================================================
# SECTION p30.py
# ======================================================================
A,B=load(30)
J=A['observations'][0]['json'];a,b=J['first'],J['second'];S,Dl,In=J['substitution'],J['deletion'],J['insertion']
n,m=len(a),len(b);INF=10**18
C=[[INF]*(m+1) for _ in range(n+1)];C[n][m]=0
for i in range(n,-1,-1):
  for j in range(m,-1,-1):
    if i==n and j==m: continue
    v=INF
    if i<n: v=min(v,Dl[a[i]]+C[i+1][j])
    if j<m: v=min(v,In[b[j]]+C[i][j+1])
    if i<n and j<m: v=min(v,S[a[i]][b[j]]+C[i+1][j+1])
    C[i][j]=v
i=j=0;ops=''
while (i,j)!=(n,m):
    if i<n and Dl[a[i]]+C[i+1][j]==C[i][j]: ops+='D';i+=1
    elif j<m and In[b[j]]+C[i][j+1]==C[i][j]: ops+='I';j+=1
    else: ops+='M';i+=1;j+=1
ansA=f'{C[0][0]}|{ops}'
o=obs(B);card=o['card.json'];ppm=o['film.ppm']
hdr=ppm.split(b'\n',3);W,H=map(int,hdr[1].split());px=hdr[3]
proto={c['nibble']:sum(c['samples'])//3 for c in card['calibration']}
nib=[]
for r in range(H):
    row=[min(proto,key=lambda k:abs(proto[k]-px[3*(r*W+x)])) for x in range(W)]
    s=card['row_left_shifts'][r]%W;row=row[-s:]+row[:-s] if s else row
    nib+=row
data=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib),2))[:card['size']]
ansB=arch(data,card)
print(ansA[:60],ansB);nxt(30,[ansA,ansB])

# ======================================================================
# SECTION p31.py
# ======================================================================
A,B=load(31)
J=A['observations'][0]['json'];It=J['items'];cc=J['class_counts']
cls=[[x for x in It if x['class']==k] for k in range(5)]
def combos(ks):
    res=[((0,0),[])]
    for k in ks:
        new=[]
        for (m,f),ids in res:
            for c in itertools.combinations(cls[k],cc[k]):
                new.append(((m+sum(x['mass'] for x in c),f+sum(x['flux'] for x in c)),ids+[x['id'] for x in c]))
        res=new
    return res
print([len(c) for c in cls])
L=combos([0,1,2]);R={}
for s,ids in combos([3,4]): R.setdefault(s,[]).append(ids)
sol=[]
for (m,f),ids in L:
    k=(J['total_mass']-m,J['total_flux']-f)
    for r in R.get(k,[]): sol.append(sorted(ids+r,key=lambda s:int(s[1:])))
print(len(sol));ansA=','.join(sol[0])
J=B['observations'][0]['json'];T=J['transition_cost'];EM=J["emission_cost"];ob=J['observations'];N=len(ob);K=len(T);INF=10**9
# G[t][j]: min cost from obs t..end given state at t is j (includes emission at t and transitions after)
G=[[INF]*K for _ in range(N)]
for j in range(K): G[N-1][j]=EM[j][ob[N-1]] if j==J['terminal'] else INF
for t in range(N-2,-1,-1):
    for j in range(K): G[t][j]=EM[j][ob[t]]+min(T[j][k]+G[t+1][k] for k in range(K))
prev=J['start'];best=min(T[prev][j]+G[0][j] for j in range(K));path='';cur=best
for t in range(N):
    for j in range(K):
        if T[prev][j]+G[t][j]==cur: path+=J['states'][j];cur-=T[prev][j]+EM[j][ob[t]];prev=j;break
ansB=f'{best}|{path}'
print(ansA,ansB[:40]);nxt(31,[ansA,ansB])

# ======================================================================
# SECTION p32.py
# ======================================================================
import random
A,B=load(32)
J=A['observations'][0]['json'];W=J['width'];P=J['probes']
bit=lambda v,i:(v>>i)&1
def gf2solve(rows,n):
    # rows: (mask,int rhs); returns solution or None
    basis={}
    for f,t in rows:
        while f:
            h=f.bit_length()-1
            if h not in basis: basis[h]=(f,t);break
            f^=basis[h][0];t^=basis[h][1]
        else:
            if t: return None
    s=0
    for h in sorted(basis):
        f,t=basis[h];t^=bin(f&s).count('1')&1
        if t: s|=1<<h
    return s
model=[]
for i in range(W):
    pairs=[(a,b) for a in range(i) for b in range(a+1,i)] if i>=2 else [None]
    sols=[]
    for pr in pairs:
        rows=[]
        for x,y in P:
            f=1|sum(bit(x,j)<<(j+1) for j in range(i))
            t=bit(y,i)^bit(x,i)^(bit(x,pr[0])&bit(x,pr[1]) if pr else 0)
            rows.append((f,t))
        s=gf2solve(rows,i+1)
        if s is not None: sols.append((pr,s))
    assert len(sols)==1,(i,len(sols));model.append(sols[0])
def F(x):
    y=0
    for i,(pr,s) in enumerate(model):
        v=bit(x,i)^(s&1)
        for j in range(i): v^=bit(s,j+1)&bit(x,j)
        if pr: v^=bit(x,pr[0])&bit(x,pr[1])
        y|=v<<i
    return y
assert all(F(x)==y for x,y in P)
def Finv(y):
    x=0
    for i,(pr,s) in enumerate(model):
        v=bit(y,i)^(s&1)
        for j in range(i): v^=bit(s,j+1)&bit(x,j)
        if pr: v^=bit(x,pr[0])&bit(x,pr[1])
        x|=v<<i
    return x
msg=b''.join(Finv(t).to_bytes(3,'little') for t in J['target']).rstrip(b'\0').decode()
print(repr(msg),hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])
ansA=msg
J=B['observations'][0]['json'];p=J['modulus'];K=J['order'];Tr=J['traces']
eqs=[(tr[:K][::-1],tr[K]) for tr in Tr]
best=None
for it in range(400):
    S=random.sample(eqs,K)
    M=[list(a)+[b] for a,b in S];s=solve_mod(M,K,p)
    if s is None: continue
    sc=sum(sum(c*v for c,v in zip(s,a))%p==b for a,b in eqs)
    if not best or sc>best[0]: best=(sc,s)
print(best[0]);c=best[1]
# verify per-trace one alteration
for tr in Tr:
    v=tr[:K]
    for t in range(K,18): v.append(sum(ci*vi for ci,vi in zip(c,v[::-1][:K]))%p)
    assert sum(a!=b for a,b in zip(v,tr))==1
v=list(J['terminal_seed'])
for _ in range(J['forecast_count']): v.append(sum(ci*vi for ci,vi in zip(c,v[::-1][:K]))%p)
ansB=','.join(map(str,c))+'|'+','.join(map(str,v[K:]))
print(ansB[:80]);nxt(32,[ansA,ansB])

# ======================================================================
# SECTION p33.py
# ======================================================================
import random
from fractions import Fraction as Fr
import numpy as np
A,B=load(33)
J=A['observations'][0]['json'];R=J['rows'];N=len(R);print(N)
res=[]
for a,b in itertools.combinations(range(6),2):
    X=[[1]+r['features']+[r['features'][a]*r['features'][b]] for r in R];y=[r['output'] for r in R]
    best=None
    for it in range(3000):
        S=random.sample(range(N),8)
        try: s=np.linalg.solve(np.array([X[i] for i in S],float),np.array([y[i] for i in S],float))
        except np.linalg.LinAlgError: continue
        si=np.rint(s).astype(int)
        if np.abs(s-si).max()>1e-6 or np.abs(si).max()>J['bound'] or si[-1]==0: continue
        bad=[R[i]['id'] for i in range(N) if int(np.dot(X[i],si))!=y[i]]
        if len(bad)==J['corrupt_rows']: res.append(((a,b),tuple(si),tuple(sorted(bad))));break
print(set(res))
(pa,co,bad)=res[0]
ansA=f'{pa[0]},{pa[1]}|'+','.join(map(str,co))+'|'+','.join(bad)
J=B['observations'][0]['json'];p=J['p'];C=J['coefficients']
roots=[x for x in range(p) if 0==(lambda x:__import__('functools').reduce(lambda acc,c:(acc*x+c)%p,C[::-1],0))(x)]
ansB=','.join(map(str,roots));print(len(roots),hashlib.sha256(ansB.encode()).hexdigest()==J['answer_sha256'])
print(ansA);nxt(33,[ansA,ansB])

# ======================================================================
# SECTION p34.py
# ======================================================================
A,B=load(34)
J=A['observations'][0]['json'];p=J['modulus'];d=J['degree_each'];R=[r for r in J['rows'] if r.get('unordered_pair')];print(len(R),len(J['rows']));e=J['bad_pairs']
S=bw([(r['x'],sum(r['unordered_pair'])%p) for r in R],d+1,e,p)
Q=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in R],2*d+1,e,p)
D=[(a-4*b)%p for a,b in itertools.zip_longest(pmul(S,S,p),Q,fillvalue=0)]
T=psqrt(D,p);inv2=pow(2,-1,p)
f=[(a+b)*inv2%p for a,b in itertools.zip_longest(S,T,fillvalue=0)];g=[(a-b)*inv2%p for a,b in itertools.zip_longest(S,T,fillvalue=0)]
bad=sorted(r['x'] for r in R if sorted(r['unordered_pair'])!=sorted([peval(f,r['x'],p),peval(g,r['x'],p)]))
print(len(bad),f[-1]!=g[-1],len(f),len(g))
lo,hi=sorted([f,g])
ansA=','.join(map(str,lo))+'|'+','.join(map(str,hi))+'|'+','.join(map(str,bad))
J=B['observations'][0]['json']
OPS={'ADD':lambda a,b:(a+b)%256,'SUB':lambda a,b:(a-b)%256,'MUL':lambda a,b:a*b%256,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)%256}
def ev(ex,mp):
    st=[]
    for t in ex:
        if isinstance(t,int): st.append(t)
        else: b=st.pop();a=st.pop();st.append(OPS[mp[t]](a,b))
    return st[0]
sols=[]
for perm in itertools.permutations(OPS):
    mp=dict(zip(J['operators'],perm))
    bad=sum(ev(c['expression'],mp)!=c['result'] for c in J['calibration'])
    if bad==J['faults']:
        msg=bytes(ev(x,mp) for x in J['program']);sols.append((msg,mp))
print(len(sols))
msg,mp=sols[0];print(msg,zlib.crc32(msg)==J['crc32'])
ansB=msg.decode()+'|'+','.join(f'{t}:{mp[t]}' for t in sorted(mp))
print(ansB);nxt(34,[ansA,ansB])

# ======================================================================
# SECTION p35.py
# ======================================================================
import numpy as np,random
from collections import Counter
A,B=load(35);o=obs(A)
L=o['left-register.json']['records'];Rr=o['right-register.json'];cal=Rr['calibration'];RR=Rr['records']
tr=[]
for j in range(5):
    cands=[]
    for i in range(5):
        for s in (1,-1):
            off,c=Counter(r[j]-s*l[i] for l,r in cal).most_common(1)[0]
            if c>=len(cal)-2: cands.append((i,s,off))
    assert len(cands)==1,(j,cands);tr.append(cands[0])
print(tr)
pairs=[]
for l in L:
    t=[s*l['signature'][i]+off for i,s,off in tr]
    m=[r['id'] for r in RR if sum(a==b for a,b in zip(t,r['signature']))>=4]
    assert len(m)==1,(l['id'],m);pairs.append(f"{l['id']}:{m[0]}")
ansA=','.join(sorted(pairs))
J=obs(B)['network.json'];n=len(J['nodes'])
perm=[]
for slot in range(n):
    perm.append(Counter(c.index(e[slot]) for c,e in J['label_calibration']).most_common(1)[0][0])
assert sorted(perm)==list(range(n))
P=np.array([t['probe'] for t in J['probe_tests']]);M=np.array([t['measured'] for t in J['probe_tests']])
Adj=np.zeros((n,n),int)
for slot in range(n):
    v=perm[slot];y=M[:,slot];best=None
    for it in range(500):
        S=random.sample(range(len(P)),40)
        x=np.rint(np.linalg.lstsq(P[S],y[S],rcond=None)[0]).astype(int)
        if not set(x)<= {0,1}: continue
        sc=int((P@x==y).sum())
        if best is None or sc>best[0]: best=(sc,x)
        if sc>=len(P)-J['max_corrupt_per_channel']: break
    assert best[0]>=len(P)-6,(slot,best[0]);Adj[v]=best[1]
assert (Adj==Adj.T).all() and not Adj.diagonal().any()
E=sorted(f"{J['nodes'][a]}>{J['nodes'][b]}" for a in range(n) for b in range(a+1,n) if Adj[a,b])
ansB=','.join(E)+'|'+','.join(map(str,perm))
print(ansA[:80],ansB[-80:]);nxt(35,[ansA,ansB])

# ======================================================================
# SECTION p36.py
# ======================================================================
A,B=load(36);J=A['observations'][0]['json']
res=[];mods=[]
for t in J['tables']:
    p=t['p'];rows=t['rows'];sols=set()
    for S in itertools.combinations(range(len(rows)),5):
        M=[list(rows[i]) for i in S];s=solve_mod([r[:] for r in M],5,p)
        if s is None: continue
        # require unique: check rank via checking full rank (solve_mod returns a particular sol); verify count
        if sum(sum(a*x for a,x in zip(r[:5],s))%p==r[5]%p for r in rows)==len(rows)-3: sols.add(tuple(s))
    assert len(sols)==1,(p,sols);res.append(list(sols.pop()));mods.append(p)
N=1
for p in mods: N*=p
xs=[]
for k in range(5):
    x=0
    for r,p in zip(res,mods): x+=r[k]*(N//p)*pow(N//p,-1,p)
    xs.append(x%N)
ansA=','.join(map(str,xs));print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
o=obs(B);card=o['directory-card.json']
frags=[o[k] for k in sorted(o) if k.startswith('fragments')]
blocks=set()
for b in frags:
    h,pl=b[:8],b[8:]
    for rev in 'AB':
        if rev=='A': tag,ordn,ln,crc=struct.unpack('<BBHI',h)
        else: crc,ordn,tag,ln=struct.unpack('>IBBH',h)
        if ln!=len(pl) or ln%2: continue
        w=(tag^(ordn*29))&255;u=bytes(x^w for x in pl);out=[]
        ok=True
        for i in range(0,ln,2):
            c,v=(u[i],u[i+1]) if rev=='A' else (u[i+1],u[i])
            if c==0: ok=False;break
            out+=[v]*c
        if not ok: continue
        pt=bytearray();prev=0
        for d in out: prev=d^prev;pt.append(prev)
        if zlib.crc32(bytes(pt))==crc: blocks.add((tag,ordn,crc,bytes(pt)))
print(len(blocks))
nb=card['blocks'];sols=[]
def dfs(chain,tag):
    if len(chain)==nb:
        if chain[-1][2]==card['terminal_crc32']:
            data=b''.join(c[3] for c in chain)
            if hashlib.sha256(data).hexdigest()==card['archive_sha256']: sols.append(data)
        return
    for blk in blocks:
        if blk[0]==tag and blk[1]==len(chain)%8: dfs(chain+[blk],blk[2]&255)
dfs([],0);print(len(sols))
ansB=sols[0].decode();print(ansB[:100])
nxt(36,[ansA,ansB])

# ======================================================================
# SECTION p37.py
# ======================================================================
import random
from ortools.sat.python import cp_model
A,B=load(37);J=A['observations'][0]['json'];n=J['size']
def runs_options(runs,total):
    idx=[i for i,r in enumerate(runs) if r is None];known=sum(r for r in runs if r is not None);rem=total-known
    if not idx: return [runs]
    out=[]
    for split in itertools.product(range(1,rem+1),repeat=len(idx)):
        if sum(split)==rem:
            r=list(runs)
            for i,v in zip(idx,split): r[i]=v
            out.append(r)
    return out
def placements(runs):
    k=len(runs);res=[]
    def rec(i,pos,cells):
        if i==k: res.append(tuple(cells+[0]*(n-len(cells))));return
        rest=sum(runs[i+1:])+len(runs)-i-1
        for s in range(pos,n-rest-runs[i]+1):
            c=cells+[0]*(s-len(cells))+[1]*runs[i]
            if i<k-1: c=c+[0]
            rec(i+1,len(c),c)
    rec(0,0,[]);return res
m=cp_model.CpModel();X=[[m.NewBoolVar('') for _ in range(n)] for _ in range(n)]
tot=0
for lines,get in ((J['rows'],lambda i:X[i]),(J['columns'],lambda j:[X[i][j] for i in range(n)])):
    for i,l in enumerate(lines):
        T=set()
        for r in runs_options(l['runs'],l['total']): T.update(placements(r))
        tot+=len(T);m.AddAllowedAssignments(get(i),list(T))
print('tuples',tot)
h=n//2;q=J['quadrants']
for k,(r0,c0) in enumerate([(0,0),(0,h),(h,0),(h,h)]): m.Add(sum(X[i][j] for i in range(r0,r0+h) for j in range(c0,c0+h))==q[k])
m.Add(sum(X[i][i] for i in range(n))==J['diagonals'][0]);m.Add(sum(X[i][n-1-i] for i in range(n))==J['diagonals'][1])
s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True
class CB(cp_model.CpSolverSolutionCallback):
    def __init__(s):super().__init__();s.sols=[]
    def on_solution_callback(s):
        s.sols.append(''.join(str(s.Value(X[i][j])) for i in range(n) for j in range(n)))
        if len(s.sols)>=2: s.StopSearch()
cb=CB();s.Solve(m,cb);print('solutions',len(cb.sols));ansA=cb.sols[0]
J=B['observations'][0]['json'];p=J['p'];INF=257
def mob(M,x):
    a,b,c,d=M
    if x==INF: return a*pow(c,-1,p)%p if c%p else INF
    den=(c*x+d)%p
    return (a*x+b)*pow(den,-1,p)%p if den else INF
pr=J['probes'];best=None
for it in range(3000):
    S=random.sample(pr,3)
    if any(INF in t for t in S): continue
    rows=[[x,1,(-y*x)%p,(-y)%p,0] for x,y in S]
    # fix d=1 or c=1 variants: solve a,b,c with d=1
    for fix in range(4):
        M=[[r[k] for k in range(4) if k!=fix]+[(-r[fix])%p] for r in rows]
        sol=solve_mod(M,3,p)
        if sol is None: continue
        sol.insert(fix,1);a,b,c,d=sol
        if (a*d-b*c)%p==0: continue
        sc=sum(mob(sol,x)==y for x,y in pr)
        if not best or sc>best[0]: best=(sc,sol)
print(best[0],len(pr))
Mf=best[1];inv={mob(Mf,x):x for x in range(258)}
msg=bytes(inv[t] for t in J['target']).decode()
print(msg,hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])
nxt(37,[ansA,msg])

# ======================================================================
# SECTION p38.py
# ======================================================================
from collections import Counter
A,B=load(38);o=obs(A);card=o['card.json'];W=card['width']
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in card['calibration']]
pos=[];mask=[]
for j in range(W):
    (pj,mj),c=Counter((i,a[i]^b[j]) for a,b in cal for i in range(W)).most_common(1)[0]
    assert c>=len(cal)-card['faults'];pos.append(pj);mask.append(mj)
lanes=[o[f'lanes/{j}.bin'] for j in range(W)];nw=len(lanes[0])
data=bytearray()
for w in range(nw):
    word=[0]*W
    for j in range(W): word[pos[j]]=lanes[j][w]^mask[j]
    data+=bytes(word)
data=bytes(data[:card['size']]);ansA=arch(data,card);print(pos,ansA)
o=obs(B);J=o['compound-traces.json'];R=o['recording.json'];S=J['states'];I=J['input_symbols']
out={}
for t in J['traces']: out.setdefault((t['start'],t['inputs'][0]),Counter())[t['outputs'][0]]+=1
assert all(len(c)==1 for c in out.values()) and len(out)==44
out={k:c.most_common(1)[0][0] for k,c in out.items()}
votes={}
for t in J['traces']:
    if len(t['inputs'])<2: continue
    cand=[s for s in S if out[(s,t['inputs'][1])]==t['outputs'][1]]
    if len(cand)==1: votes.setdefault((t['start'],t['inputs'][0]),Counter())[cand[0]]+=1
nxts={k:votes[k].most_common(1)[0][0] for k in out}
print(min(votes[k].most_common(1)[0][1]/sum(votes[k].values()) for k in out))
# verify ends
def run(s,inp):
    for a in inp: s=nxts[(s,a)]
    return s
print('end mismatches',sum(run(t['start'],t['inputs'])!=t['end'] for t in J['traces']))
s=R['initial'];inp=''
for e in R['encoded']:
    a=[a for a in I if out[(s,a)]==e];assert len(a)==1;inp+=a[0];s=nxts[(s,a[0])]
print(s==R['terminal'],zlib.crc32(inp.encode())==R['crc32'])
tbl='\n'.join(f'{st},{a},{out[(st,a)]},{nxts[(st,a)]}' for st in sorted(S) for a in I)
ansB=inp+'|'+hashlib.sha256(tbl.encode()).hexdigest()
nxt(38,[ansA,ansB])

# ======================================================================
# SECTION p39.py
# ======================================================================
from collections import Counter
A,B=load(39);o=obs(A);card=o['card.json']
good={}
for k,b in o.items():
    if not k.startswith('blocks'): continue
    seq,par,ln,crc=struct.unpack('>HIHI',b[:12]);pl=b[12:]
    if ln!=len(pl): continue
    w=(par^(seq*41))&255;pt=bytearray();prev=0
    for x in pl: v=x^w^prev;pt.append(v);prev=v
    if zlib.crc32(bytes(pt))==crc: good[(seq,par)]=(crc,bytes(pt))
print({k:v[0] for k,v in good.items()})
data=b'';par=0;seq=min(s for s,_ in good)
while (seq,par) in good: crc,pt=good[(seq,par)];data+=pt;par=crc;seq+=1
print(par==card['terminal_crc'],len(data))
ansA=arch(data[:card['size']],card)
o=obs(B);cap={r['channel']:r['captured'] for r in o['captures.json']['records']};chs=o['channel-calibration.json']['channels']
res={}
for c in chs:
    p=c['modulus'];tv=c['test_vectors'];best=None
    for (x1,y1),(x2,y2) in itertools.combinations(tv,2):
        if (x1-x2)%p==0: continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        sc=sum((g*x+b)%p==y for x,y in tv)
        if not best or sc>best[0]: best=(sc,g,b)
    assert best[0]==len(tv)-2 and best[1];_,g,b=best
    res[c['channel']]=(p,(cap[c['channel']]-b)*pow(g,-1,p)%p)
cfg=o['captures.json'];ids=sorted(res)
def crt(L):
    x,N=0,1
    for p,r in L: x+= (r-x)*pow(N,-1,p)%p*N;N*=p
    return x%N
sol=set()
for bad in itertools.combinations(ids,5):
    x=crt([res[i] for i in ids if i not in bad])
    if x<2**150 and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cfg['sha256']: sol.add((x,bad))
print(sol)
x,bad=sol.pop();ansB=f'{x}|'+','.join(bad)
nxt(39,[ansA,ansB])

# ======================================================================
# SECTION p40.py
# ======================================================================
from collections import Counter
A,B=load(40);J=A['observations'][0]['json'];p=251;P=J['probes']
best=None
for a in range(p):
    sc=0
    for i in range(1,64):
        sc+=Counter((c[i]-m[i]-a*c[i-1])%p for m,c in P).most_common(1)[0][1]
    if not best or sc>best[0]: best=(sc,a)
print(best);a=best[1]
K=[Counter((c[0]-m[0])%p for m,c in P).most_common(1)[0][0]]+[Counter((c[i]-m[i]-a*c[i-1])%p for m,c in P).most_common(1)[0][0] for i in range(1,64)]
T=J['target'];msg=bytes(((T[i]-K[i]-(a*T[i-1] if i else 0))%p) for i in range(len(T))).decode()
print(msg,hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];AL=J['alphabet'];n=J['original_length']
def ed(s,t):
    d=list(range(len(t)+1))
    for i in range(1,len(s)+1):
        prev=d[0];d[0]=i
        for j in range(1,len(t)+1):
            cur=d[j];d[j]=min(d[j]+1,d[j-1]+1,prev+(s[i-1]!=t[j-1]));prev=cur
    return d[-1]
outs=[]
for r in sorted(J['records'],key=lambda r:r['index']):
    cps=r['copies'];base=sorted(cps,key=lambda s:-len(s))[0];sols=set()
    stage1=set()
    if len(base)==n+1: stage1={base[:i]+base[i+1:] for i in range(len(base))}
    else: stage1={base[:i]+ch+base[i:] for i in range(len(base)+1) for ch in AL}
    for s in stage1:
        for i in range(n):
            for ch in AL:
                t=s[:i]+ch+s[i+1:]
                if zlib.crc32(t.encode())==r['crc32'] and all(ed(t,c)<=2 for c in cps): sols.add(t)
    assert len(sols)==1,(r['index'],sols);outs.append(sols.pop())
ansB=''.join(outs);print(ansB)
nxt(40,[msg,ansB])

# ======================================================================
# SECTION p41.py
# ======================================================================
import sys
A,B=load(41);J=A['observations'][0]['json'];T=J['terminals'];n=len(T)
def solve(leaf):
    best={}
    for i in range(n):
        for s in J['symbols']: best[(i,i+1,s)]=(J['leaf_costs'][s][T[i]],leaf(s,i))
    for L in range(2,n+1):
        for i in range(n-L+1):
            j=i+L
            for P,l,r,c in J['rules']:
                for k in range(i+1,j):
                    a=best[(i,k,l)];b=best[(k,j,r)];cand=(a[0]+b[0]+c,f'{P}({a[1]},{b[1]})')
                    if (i,j,P) not in best or cand<best[(i,j,P)]: best[(i,j,P)]=cand
    return best[(0,n,J['root'])]
J2=B['observations'][0]['json'];x=[int(v) for v in J2['terminal']]
for i,j,c in reversed(J2['operations']): x[i]-=c*x[j]**2
ansB=','.join(map(str,x));print(ansB,hashlib.sha256(ansB.encode()).hexdigest()==J2['answer_sha256'])
for name,leaf in [('term',lambda s,i:f'{s}({T[i]})'),('zero',lambda s,i:f'{s}(0)'),('pos',lambda s,i:f'{s}({i})')]:
    c,t=solve(leaf);ansA=f'{c}|{t}';print(name,ansA[:80])
    try: dec(42,[ansA,ansB]);print('works',name);nxt(41,[ansA,ansB]);break
    except zlib.error: pass

# ======================================================================
# SECTION p42.py
# ======================================================================
from collections import Counter
A,B=load(42);J=A['observations'][0]['json']
for hi in (True,False):
    sp=(lambda v:(v>>4,v&15)) if hi else (lambda v:(v&15,v>>4))
    jn=(lambda l,r:l<<4|r) if hi else (lambda l,r:r<<4|l)
    F={};G={}
    for x,y in J['probes']:
        L,R=sp(x);L1,R1=sp(y);F.setdefault(R,Counter())[L^L1]+=1;G.setdefault(L1,Counter())[R^R1]+=1
    F={k:c.most_common(1)[0][0] for k,c in F.items()};G={k:c.most_common(1)[0][0] for k,c in G.items()}
    try:
        out=bytes(jn((lambda L1,R1:(L1^F[R1^G[L1]],R1^G[L1]))(*sp(t))[0],(lambda L1,R1:R1^G[L1])(*sp(t))) for t in J['target'])
        print(hi,out,hashlib.sha256(out).hexdigest()==J['answer_sha256'])
        if hashlib.sha256(out).hexdigest()==J['answer_sha256']: ansA=out.decode()
    except KeyError as e: print(hi,'missing',e)


import random,numpy as np
J=B['observations'][0]['json'];R=J['rows'];N=len(R);res=set()
for a,b in itertools.combinations(range(6),2):
    X=[[1]+r['features']+[r['features'][a]*r['features'][b]] for r in R];y=[r['output'] for r in R]
    for it in range(3000):
        S=random.sample(range(N),8)
        try: s=np.linalg.solve(np.array([X[i] for i in S],float),np.array([y[i] for i in S],float))
        except np.linalg.LinAlgError: continue
        si=np.rint(s).astype(int)
        if np.abs(s-si).max()>1e-6 or np.abs(si).max()>J['bound'] or si[-1]==0: continue
        bad=[R[i]['id'] for i in range(N) if int(np.dot(X[i],si))!=y[i]]
        if len(bad)==J['corrupt_rows']: res.add(((a,b),tuple(int(v) for v in si),tuple(sorted(bad))));break
print(res);(pa,co,bad)=res.pop()
ansB=f'{pa[0]},{pa[1]}|'+','.join(map(str,co))+'|'+','.join(bad)
nxt(42,[ansA,ansB])

# ======================================================================
# SECTION p43g.py
# ======================================================================
from collections import defaultdict,Counter
A,B=load(43);c=obs(B)['parallel-corpus.json']
TS={'ak':'past','um':'present','es':'future'}
def parse(u):
    S=O=V=None
    for w in u.split():
        if w[:2]=='qu' and w[-2:] in('il','or'): S=w[2:]
        elif w[:2]=='za' and w[-2:] in('il','or'): O=w[2:]
        else: V=(w[:-2],w[-2:])
    return S,V,O
N=defaultdict(Counter);Vb=defaultdict(Counter);tc=Counter()
for e in c['examples']:
    S,V,O=parse(e['utterance']);g=e['gloss'];tc[(V[1],g[5])]+=1
    for body,n,num in ((S,g[0],g[1]),(O,g[3],g[4])):
        N[body][(n,num)]+=1
    Vb[V[0]][g[2]]+=1
print(tc)
amb={k:v for k,v in N.items() if len([x for x in v if x[0]!='?'])!=1};print('amb nouns',amb)
print('amb verbs',{k:v for k,v in Vb.items() if len([x for x in v if x!='?'])!=1})
lex={k:[x for x in v if x[0]!='?'][0] for k,v in N.items() if [x for x in v if x[0]!='?']}
num_by_suffix=Counter((k[-2:],v[1]) for k,v in lex.items());print(num_by_suffix)
# per noun forms
forms=defaultdict(dict)
for k,(n,num) in lex.items(): forms[n][num]=k
for n,f in sorted(forms.items()): print(n,f)
vlex={k:[x for x in v if x!='?'][0] for k,v in Vb.items()}
out=[]
for q in c['queries']:
    S,V,O=parse(q);out.append('-'.join([*lex[S],vlex[V[0]],*lex[O],TS[V[1]]]))
ansB='|'.join(out).lower();print(ansB[:200])
import random
J=A['observations'][0]['json'];p=J['p'];INF=257
def mob(M,x):
    a,b,c,d=M
    if x==INF: return a*pow(c,-1,p)%p if c%p else INF
    den=(c*x+d)%p
    return (a*x+b)*pow(den,-1,p)%p if den else INF
pr=J['probes'];best=None
for it in range(3000):
    S3=random.sample(pr,3)
    if any(INF in t for t in S3): continue
    rows=[[x,1,(-y*x)%p,(-y)%p] for x,y in S3]
    for fix in range(4):
        M=[[r[k] for k in range(4) if k!=fix]+[(-r[fix])%p] for r in rows]
        sol=solve_mod(M,3,p)
        if sol is None: continue
        sol.insert(fix,1);a,b,cc,d=sol
        if (a*d-b*cc)%p==0: continue
        sc=sum(mob(sol,x)==y for x,y in pr)
        if not best or sc>best[0]: best=(sc,sol)
print(best[0],len(pr))
inv={mob(best[1],x):x for x in range(258)}
msg=bytes(inv[t] for t in J['target']).decode();print(msg,hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])
nxt(43,[msg,ansB])

# ======================================================================
# SECTION p44.py
# ======================================================================
A,B=load(44);J=A['observations'][0]['json'];print({k:v for k,v in J.items() if k!='probes'},len(J['probes']))
blocks=[(p[i:i+7],c[i:i+7]) for p,c in J['probes'] for i in range(0,len(p),7)]
perm=[]
for j in range(7):
    ok=[]
    for i in range(7):
        m={};good=True
        for p,c in blocks:
            if m.setdefault(p[i],c[j])!=c[j]: good=False;break
        if good: ok.append(i)
    perm.append(ok)
print(perm)
perm=[x[0] for x in perm];S={}
for p,c in blocks:
    for j in range(7): S[p[perm[j]]]=c[j]
inv={v:k for k,v in S.items()};print(len(S))
T=J['target'];out=''
for i in range(0,len(T),7):
    blk=T[i:i+7];pl=['?']*7
    for j in range(7): pl[perm[j]]=inv.get(blk[j],'?')
    out+=''.join(pl)
msg=out[:J['length']];print(msg,hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])
A_,B_=load(44);o=obs(B_);card=o['card.json'];ppm=o['film.ppm']
hdr=ppm.split(b'\n',3);W,H=map(int,hdr[1].split());px=hdr[3]
proto={c['nibble']:sum(c['samples'])//3 for c in card['calibration']}
nib=[]
for r in range(H):
    row=[min(proto,key=lambda k:abs(proto[k]-px[3*(r*W+x)])) for x in range(W)]
    s=card['row_left_shifts'][r]%W;row=row[-s:]+row[:-s] if s else row
    nib+=row
data=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib),2))[:card['size']]
ansB=arch(data,card)

print(ansB);nxt(44,[msg,ansB])

# ======================================================================
# SECTION p45.py
# ======================================================================
from ortools.sat.python import cp_model
A,B=load(45);J=A['observations'][0]['json'];n=J['size']
m=cp_model.CpModel();X=[m.NewIntVar(1,n,'') for _ in range(n*n)]
for r in range(n): m.AddAllDifferent(X[r*n:(r+1)*n]);m.AddAllDifferent(X[r::n])
for c in J['cages']: m.Add(sum(X[i] for i in c['cells'])==c['sum'])
for i,v in J['givens']: m.Add(X[i]==v)
s=cp_model.CpSolver();assert s.Solve(m)==cp_model.OPTIMAL
ansA=''.join(str(s.Value(x)) for x in X)
m.AddBoolOr([m.NewBoolVar('') for _ in range(0)]) 
# uniqueness check
m2=m;bs=[];
for i,x in enumerate(X):
    b=m.NewBoolVar('');m.Add(x!=s.Value(x)).OnlyEnforceIf(b);m.Add(x==s.Value(x)).OnlyEnforceIf(b.Not());bs.append(b)
m.AddBoolOr(bs);print('unique',cp_model.CpSolver().Solve(m)==cp_model.INFEASIBLE)
J=B['observations'][0]['json'];W=J['width']
def tobits(v,lsb_left): b=[(v>>i)&1 for i in range(W)];return b if lsb_left else b[::-1]
def frombits(b,lsb_left):
    b=b if lsb_left else b[::-1];return sum(x<<i for i,x in enumerate(b))
def F(rule,b): return [(rule>>(4*b[i-1]+2*b[i]+b[(i+1)%W]))&1 for i in range(W)]
def step(rule,a,b): return b,[x^y for x,y in zip(a,F(rule,b))]
def back(rule,a,b): return [x^y for x,y in zip(b,F(rule,a))],a
rot=lambda b,k:b[k:]+b[:k]
sols=[]
for lsb in (True,False):
    for rule in range(256):
        # compute canonical results for calibrations then find rotation
        ks=set(range(W))
        for cal in J['calibration']:
            a,b=tobits(cal['initial'][0],lsb),tobits(cal['initial'][1],lsb)
            for _ in range(cal['steps']): a,b=step(rule,a,b)
            ea,eb=tobits(cal['exported'][0],lsb),tobits(cal['exported'][1],lsb)
            ks&={k for k in ks if rot(a,k)==ea and rot(b,k)==eb}
            if not ks: break
        for k in ks: sols.append((lsb,rule,k))
print(sols)
for lsb,rule,k in sols:
    a,b=tobits(J['exported_terminal'][0],lsb),tobits(J['exported_terminal'][1],lsb)
    a,b=rot(a,(W-k)%W),rot(b,(W-k)%W)
    for _ in range(J['main_steps']): a,b=back(rule,a,b)
    for rr,kk in ((rule,k),(rule,(W-k)%W)):
        ansB=f'{rr},{kk},{frombits(a,lsb)},{frombits(b,lsb)}'
        try: dec(46,[ansA,ansB]);print('OK',ansB);nxt(45,[ansA,ansB])
        except zlib.error: print('no',ansB)

# ======================================================================
# SECTION p46.py
# ======================================================================
from fractions import Fraction as Fr
import random
A,B=load(46);J=A['observations'][0]['json'];al=J['alphabet'];w=J['weights'];tot=sum(w)
tag=Fr(int(J['tag_hex'],16),2**J['denominator_power']);lo,width=Fr(0),Fr(1);out=''
cum=[sum(w[:i]) for i in range(len(w)+1)]
for _ in range(J['length']):
    pos=(tag-lo)/width*tot;i=max(k for k in range(len(w)) if cum[k]<=pos)
    out+=al[i];lo+=width*Fr(cum[i],tot);width*=Fr(w[i],tot)
print(out,zlib.crc32(out.encode())==J['crc32']);ansA=out
J=B['observations'][0]['json'];p=J['p'];n=17;P=J['probes']
for conv in (lambda i,j:(i-j)%n, lambda i,j:(i+j)%n):
    eqs=[([x[conv(i,j)] for j in range(n)],y[i]) for x,y in P for i in range(n)]
    best=None
    for it in range(50):
        S=random.sample(eqs,n+3);s=solve_mod([a+[b] for a,b in S],n,p)
        if s is None: continue
        sc=sum(sum(k*v for k,v in zip(s,a))%p==b for a,b in eqs)
        if not best or sc>best[0]: best=(sc,s)
    k=best[1];print(best[0],len(eqs))
    # invert: y = M x, M[i][m] = k[j] where conv(i,j)=m
    msg=b''
    for y in J['target']:
        M=[[0]*n+[y[i]] for i in range(n)]
        for i in range(n):
            for j in range(n): M[i][conv(i,j)]=(M[i][conv(i,j)]+k[j])%p
        x=solve_mod(M,n,p);msg+=bytes(x)
    msg=msg.rstrip(b'\0');print(msg,hashlib.sha256(msg).hexdigest()==J['answer_sha256'])
    if hashlib.sha256(msg).hexdigest()==J['answer_sha256']: ansB=msg.decode()
nxt(46,[ansA,ansB])

# ======================================================================
# SECTION p47.py
# ======================================================================
A,B=load(47);J=A['observations'][0]['json'];p=J['p'];C=J['coefficients']
import numpy as np
xs=np.arange(p,dtype=np.int64);v=np.zeros(p,np.int64)
for c in C[::-1]: v=(v*xs+c)%p
ansA=','.join(map(str,np.where(v==0)[0]));print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];T={(s,o):(i,n) for s,i,o,n in J['probes']}
s=0;inp=''
for o in J['target']: i,s=T[(s,o)];inp+=str(i)
print(inp,hashlib.sha256(inp.encode()).hexdigest()==J['answer_sha256'])
nxt(47,[ansA,inp])

# ======================================================================
# SECTION p48.py
# ======================================================================
A,B=load(48);J=A['observations'][0]['json'];p=J['p']
pts=[(x,(y-pow(x,9,p))%p) for x,y in J['observations']]
q=bw(pts,9,5,p)+[1]
roots=[x for x in range(p) if sum(c*pow(x,i,p) for i,c in enumerate(q))%p==0]
ansA=','.join(map(str,roots));print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];G=J['rows'];TL=J['time_limit'];H=len(G);Wd=len(G[0])
find=lambda ch:next((r,c) for r in range(H) for c in range(Wd) if G[r][c]==ch)
S=find('S')
MV={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
def trans(st,t,m):
    (r,c),pk,dr,bt=st
    if m=='W': return (st,t+1)
    nr,nc=r+MV[m][0],c+MV[m][1];ch=G[nr][nc]
    if ch=='#': return None
    nt=t+(3 if ch=='~' else 1)
    if ch=='!' and bt!=15: return None
    if ch=='%' and (bt&5)!=5: return None
    if ch=='?' and nt%5 not in (0,1): return None
    if ch=='X':
        if pk==7 and dr==7 and bt==15: return (((nr,nc),pk,dr,bt),nt)
        return None
    if ch in 'abc': pk|=1<<'abc'.index(ch)
    if ch in 'ABC':
        k=1<<'ABC'.index(ch)
        if not dr&k:
            if not pk&k: return None
            dr|=k
    if ch in '1234': bt^=1<<(int(ch)-1)
    return (((nr,nc),pk,dr,bt),nt)
X=find('X')
layers=[set() for _ in range(TL+4)];layers[0].add((S,0,0,0));best=None
for t in range(TL+1):
    for st in layers[t]:
        if st[0]==X: best=t;break
        for m in MV:
            r=trans(st,t,m)
            if r and r[1]<=TL: layers[r[1]].add(r[0])
    if best is not None: break
print('min time',best)
# backward feasibility: good[t] = states at t that can reach X exactly at time best
good=[set() for _ in range(best+1)];good[best]={s for s in layers[best] if s[0]==X}
for t in range(best-1,-1,-1):
    for st in layers[t]:
        for m in MV:
            r=trans(st,t,m)
            if r and r[1]<=best and r[0] in good[r[1]]: good[t].add(st);break
st=(S,0,0,0);t=0;path=''
while st[0]!=X:
    for m in sorted(MV):
        r=trans(st,t,m)
        if r and r[1]<=best and r[0] in good[r[1]]: st,t=r;path+=m;break
ansB=f'{best}|{path}';print(ansB)
nxt(48,[ansA,ansB])

# ======================================================================
# SECTION p49.py
# ======================================================================
from collections import Counter
A,B=load(49);J=A['observations'][0]['json'];bs=J['bases'];k=len(bs)
def digs(v):
    d=[]
    for b in bs: d.append(v%b);v//=b
    return d
perm=[]
for j in range(k):
    ok=[i for i in range(k) if all(digs(v)[i]==e[j] for v,e in J['probes'])]
    perm.append(ok)
print(perm)
from collections import Counter
cnt=Counter();
for j in range(k):
    sc={i:sum(digs(v)[i]==e[j] for v,e in J['probes']) for i in range(k)};perm[j]=max(sc,key=sc.get)
assert len(set(perm))==k
d=[0]*k
for j in range(k): d[perm[j]]=J['target'][j]
v=0
for b,x in zip(reversed(bs),reversed(d)): v=v*b+x
ansA=str(v);print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];p=J['modulus'];nodes=J['nodes'];ix={n:i for i,n in enumerate(nodes)};n=len(nodes)
D=[[None]*n for _ in range(n)]
for r in J['readings']:
    a,b=ix[r['a']],ix[r['b']];D[a][b]=r['delta']%p;D[b][a]=(-r['delta'])%p
a0=ix[J['anchor'][0]];ph=[None]*n;ph[a0]=J['anchor'][1]
rel=[Counter([D[a0][v]]+[(D[a0][u]+D[u][v])%p for u in range(n) if u not in(a0,v)]).most_common(1)[0][0] if v!=a0 else 0 for v in range(n)]
ph=[(J['anchor'][1]+r)%p for r in rel]
for it in range(5):
    new=[ph[a0] if v==a0 else Counter((ph[u]+D[u][v])%p for u in range(n) if u!=v).most_common(1)[0][0] for v in range(n)]
    if new==ph: break
    ph=new
bad=sorted(r['id'] for r in J['readings'] if (ph[ix[r['b']]]-ph[ix[r['a']]])%p!=r['delta']%p)
print(len(bad),len(J['readings']))
ansB=','.join(map(str,ph))+'|'+','.join(bad)
nxt(49,[ansA,ansB])

# ======================================================================
# SECTION p50.py
# ======================================================================
import random
from sympy import isprime
A,B=load(50);J=A['observations'][0]['json'];p=J['p'];P=J['probes'];n=6
M=[]
for i in range(n):
    eqs=[(x+[1],y[i]) for x,y in P];best=None
    for it in range(300):
        S=random.sample(eqs,7);s=solve_mod([a+[b] for a,b in S],7,p)
        if s is None: continue
        sc=sum(sum(u*v for u,v in zip(s,a))%p==b for a,b in eqs)
        if not best or sc>best[0]: best=(sc,s)
    M.append(best[1])
msg=b''
for y in J['target']:
    rows=[r[:n]+[(y[i]-r[n])%p] for i,r in enumerate(M)];msg+=bytes(solve_mod(rows,n,p))
msg=msg.rstrip(b'\0');print(msg,hashlib.sha256(msg).hexdigest()==J['answer_sha256']);ansA=msg.decode()
o=obs(B);be=o['bench.json'];mi=o['mirrors.json']
pr=[q for q in range(*be['prime_interval']) if isprime(q) and sum((a*b+c)%q==r for a,b,c,r in be['register_tests'])>=len(be['register_tests'])-be['register_faults']]
print(pr);p=pr[0]
best=None;tc=be['tag_calibration']
for (x1,t1),(x2,t2) in itertools.combinations(tc,2):
    if (x1-x2)%p==0: continue
    g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p;sc=sum((g*x+b)%p==t for x,t in tc)
    if not best or sc>best[0]: best=(sc,g,b)
print(best);_,g,b=best;gi=pow(g,-1,p)
d=mi['degree'];e=mi['corrupted_pairs']
R=[((r['tag']-b)*gi%p,r['pair']) for r in mi['rows']]
S=bw([(x,sum(pq)%p) for x,pq in R],d+1,e,p);Q=bw([(x,pq[0]*pq[1]%p) for x,pq in R],2*d+1,e,p)
Dd=[(u-4*v)%p for u,v in itertools.zip_longest(pmul(S,S,p),Q,fillvalue=0)];T=psqrt(Dd,p);i2=pow(2,-1,p)
f=[(u+v)*i2%p for u,v in itertools.zip_longest(S,T,fillvalue=0)];h=[(u-v)*i2%p for u,v in itertools.zip_longest(S,T,fillvalue=0)]
bad=sorted(x for x,pq in R if sorted(pq)!=sorted([peval(f,x,p),peval(h,x,p)]));print(len(bad))
lo,hi=sorted([f,h])
ansB=f'{p},{g},{b}|'+','.join(map(str,lo))+'|'+','.join(map(str,hi))+'|'+','.join(map(str,bad))
nxt(50,[ansA,ansB])

# ======================================================================
# SECTION p51.py
# ======================================================================
import random
from collections import Counter
from sympy.ntheory import discrete_log
A,B=load(51);J=A['observations'][0]['json'];p=J['p']
es=[discrete_log(p,y,g) for g,y in J['calibration']];print(es)
ds=[pow(e,-1,65536) for e in es]
msg=bytes(pow(t,ds[j%8],p) for j,t in enumerate(J['target']));print(msg,hashlib.sha256(msg).hexdigest()==J['answer_sha256']);ansA=msg.decode()
o=obs(B);C=o['calibration.json'];cap=o['capture.json'];q=C['modulus'];n=6
perm=[Counter(l['canonical'].index(l['exported'][s]) for l in C['channel_labels']).most_common(1)[0][0] for s in range(n)];print(perm)
Ss=C['samples'];best=None
for it in range(3000):
    S=random.sample(Ss,7)
    Mrows=[]
    okk=True
    for i in range(n):
        s=solve_mod([x['stimulus']+[1,x['exported'][i]] for x in S],7,q)
        if s is None: okk=False;break
        Mrows.append(s)
    if not okk: continue
    good=[x['id'] for x in Ss if all(sum(a*b for a,b in zip(Mrows[i],x['stimulus']+[1]))%q==x['exported'][i] for i in range(n))]
    if not best or len(good)>len(best[0]): best=(good,Mrows)
good,Mrows=best;bad=sorted(x['id'] for x in Ss if x['id'] not in good);print(len(bad),bad)
al=cap['alphabet'];fb=cap['initial_feedback'];pt=''
for e in cap['blocks']:
    z=solve_mod([r[:n]+[(e[i]-r[n])%q] for i,r in enumerate(Mrows)],n,q)
    pt+=''.join(al[(zi-f)%q] for zi,f in zip(z,fb))
    canon=[0]*n
    for s in range(n): canon[perm[s]]=e[s]
    fb=canon
print(pt,zlib.crc32(pt.encode())==cap['crc32'])
ansB=pt+'|'+','.join(bad)
nxt(51,[ansA,ansB])

# ======================================================================
# SECTION p52.py
# ======================================================================
from collections import Counter
A,B=load(52);J=A['observations'][0]['json'];p=J['p'];P=J['probes']
c=Counter()
for (s1,i1,t1),(s2,i2,t2) in itertools.combinations(P,2):
    sol=solve_mod([[s1,i1,t1],[s2,i2,t2]],2,p)
    if sol: c[tuple(sol)]+=1
(a,b),_=c.most_common(1)[0];print(a,b,_)
s=J['terminal'];ai=pow(a,-1,p)
for x in reversed(J['inputs']): s=(s-b*x)*ai%p
ansA=str(s);print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];W=J['width'];P=J['probes']
bit=lambda v,i:(v>>i)&1
def gf2solve(rows,n):
    # rows: (mask,int rhs); returns solution or None
    basis={}
    for f,t in rows:
        while f:
            h=f.bit_length()-1
            if h not in basis: basis[h]=(f,t);break
            f^=basis[h][0];t^=basis[h][1]
        else:
            if t: return None
    s=0
    for h in sorted(basis):
        f,t=basis[h];t^=bin(f&s).count('1')&1
        if t: s|=1<<h
    return s
model=[]
for i in range(W):
    pairs=[(a,b) for a in range(i) for b in range(a+1,i)] if i>=2 else [None]
    sols=[]
    for pr in pairs:
        rows=[]
        for x,y in P:
            f=1|sum(bit(x,j)<<(j+1) for j in range(i))
            t=bit(y,i)^bit(x,i)^(bit(x,pr[0])&bit(x,pr[1]) if pr else 0)
            rows.append((f,t))
        s=gf2solve(rows,i+1)
        if s is not None: sols.append((pr,s))
    assert len(sols)==1,(i,len(sols));model.append(sols[0])
def F(x):
    y=0
    for i,(pr,s) in enumerate(model):
        v=bit(x,i)^(s&1)
        for j in range(i): v^=bit(s,j+1)&bit(x,j)
        if pr: v^=bit(x,pr[0])&bit(x,pr[1])
        y|=v<<i
    return y
assert all(F(x)==y for x,y in P)
def Finv(y):
    x=0
    for i,(pr,s) in enumerate(model):
        v=bit(y,i)^(s&1)
        for j in range(i): v^=bit(s,j+1)&bit(x,j)
        if pr: v^=bit(x,pr[0])&bit(x,pr[1])
        x|=v<<i
    return x
msg=b''.join(Finv(t).to_bytes(3,'little') for t in J['target']).rstrip(b'\0').decode()
print(repr(msg),hashlib.sha256(msg.encode()).hexdigest()==J['answer_sha256'])

print(msg)
nxt(52,[ansA,msg])

# ======================================================================
# SECTION p53.py
# ======================================================================
A,B=load(53);J=A['observations'][0]['json'];P=J['probes']
mp=[]
for j in range(32):
    best=max(((i,m) for i in range(32) for m in (0,1)),key=lambda im:sum(((y>>j)&1)==(((x>>im[0])&1)^im[1]) for x,y in P))
    mp.append(best)
assert len({i for i,_ in mp})==32
def inv(y):
    x=0
    for j,(i,m) in enumerate(mp): x|=(((y>>j)&1)^m)<<i
    return x
msg=b''.join(inv(t).to_bytes(4,'little') for t in J['target']).rstrip(b'\0');print(msg,hashlib.sha256(msg).hexdigest()==J['answer_sha256']);ansA=msg.decode()
o=obs(B);cap=o['capture.json'];cal=o['codebook-calibration.json']
def enc(nib):
    d=[(nib>>3)&1,(nib>>2)&1,(nib>>1)&1,nib&1];c=[0]*8;c[3],c[5],c[6],c[7]=d
    c[1]=c[3]^c[5]^c[7];c[2]=c[3]^c[6]^c[7];c[4]=c[5]^c[6]^c[7];return c[1:]
perm=[];pol=[]
for k in range(7):
    i,b=max(((i,b) for i in range(7) for b in (0,1)),key=lambda ib:sum(obs_[k]==(enc(n)[ib[0]]^ib[1]) for n,obs_ in cal['training']))
    perm.append(i);pol.append(b)
print(perm,pol)
tagmap={t['tag']:t['actual_plane'] for t in cal['plane_tags']};W=cap['word_count'];bits=cap['bits']
planes={tagmap[t]:bits[s*W:(s+1)*W] for s,t in enumerate(cap['planes'])}
nibs=[]
for w in range(W):
    c=[0]*7
    for k in range(7): c[perm[k]]=int(planes[k][w])^pol[k]
    syn=0
    for pos in range(1,8):
        if c[pos-1]: syn^=pos
    if syn: c[syn-1]^=1
    nibs.append(c[2]<<3|c[4]<<2|c[5]<<1|c[6])
for hi in (True,False):
    by=bytes((nibs[i]<<4|nibs[i+1]) if hi else (nibs[i+1]<<4|nibs[i]) for i in range(0,W,2))
    if zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'): print('ok',hi,by[:-4]);m2=by[:-4].decode()
ansB=m2+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))
nxt(53,[ansA,ansB])

# ======================================================================
# SECTION p54.py
# ======================================================================
A,B=load(54);o=obs(A);card=o['card.json'];bb=card['block_bytes']
lanes={}
for k,b in o.items():
    if not k.startswith('shards'): continue
    st,ln=struct.unpack('>HB',b[:3]);blk=b[3:3+bb];crc=struct.unpack('>I',b[3+bb:7+bb])[0]
    if zlib.crc32(b[:3+bb])==crc: lanes[(st,ln)]=blk
data=b''
for st in range(card['stripes']):
    have={ln:lanes[(st,ln)] for (s,ln) in lanes if s==st}
    miss=[l for l in range(7) if l not in have]
    assert len(miss)<=1
    if miss:
        x=bytes(bb)
        for l,b in have.items(): x=bytes(u^v for u,v in zip(x,b))
        have[miss[0]]=x
    data+=b''.join(have[l] for l in range(6))
ansA=arch(data[:card['size']],card);print(ansA)
o=obs(B);rc=o['rack-card.json'];p=rc['field'];d=rc['degree']
groups={}
for k,b in o.items():
    if not k.startswith('shards'): continue
    sid=k.split('/')[1][:-4];tag=b[:10];x=b[10];vals=struct.unpack('>20H',b[11:51]);groups.setdefault(tag,[]).append((sid,x,vals))
chunks={};bad=[]
for tag,sh in groups.items():
    cols=[bw([(x,v[c]) for _,x,v in sh],d+1,rc['corrupt_per_group'],p) for c in range(20)]
    for sid,x,v in sh:
        if any(sum(cols[c][i]*pow(x,i,p) for i in range(d+1))%p!=v[c] for c in range(20)): bad.append(sid)
    fr=bytes(cols[c][r] for r in range(d+1) for c in range(20))
    idx,ln=fr[0],fr[1];txt=fr[2:2+ln];crc=struct.unpack('>I',fr[2+ln:6+ln])[0]
    assert zlib.crc32(fr[:2+ln])==crc,tag;chunks[idx]=txt.decode()
print(sorted(chunks),len(bad))
ansB=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
nxt(54,[ansA,ansB])

# ======================================================================
# SECTION p55.py
# ======================================================================
from collections import Counter
from sympy import Poly,symbols,GF
A,B=load(55);J=A['observations'][0]['json'];p=J['p']
by={}
for L,x,y in J['probes']: by.setdefault(L,[]).append((x,y))
F={}
for L,pts in by.items():
    c=Counter()
    for (x1,y1),(x2,y2) in itertools.combinations(pts,2):
        if (x1-x2)%p: a=(y1-y2)*pow(x1-x2,-1,p)%p;c[(a,(y1-a*x1)%p)]+=1
    F[L]=c.most_common(1)[0][0];print(L,len(pts),c.most_common(2))
v=J['terminal']
for L in reversed(J['program']): a,b=F[L];v=(v-b)*pow(a,-1,p)%p
ansA=str(v);print(ansA,hashlib.sha256(ansA.encode()).hexdigest()==J['answer_sha256'])
J=B['observations'][0]['json'];p=J['prime'];dn,dd,e=J['numerator_degree'],J['denominator_degree'],J['faults'];R=J['rows']
na=dn+e+1;nb=dd+e  # Bp monic deg dd+e
M=[[pow(x,i,p) for i in range(na)]+[(-y*pow(x,i,p))%p for i in range(nb)]+[y*pow(x,nb,p)%p] for x,y in R]
s=solve_mod(M,na+nb,p);Ac=s[:na];Bc=s[na:]+[1]
X=symbols('x');PA=Poly(Ac[::-1],X,modulus=p);PB=Poly(Bc[::-1],X,modulus=p);g=PA.gcd(PB)
N=PA.quo(g);D=PB.quo(g);lc=D.LC();inv=pow(int(lc)%p,-1,p);N=N*inv;D=D*inv
nc=[int(c)%p for c in N.all_coeffs()[::-1]];dc=[int(c)%p for c in D.all_coeffs()[::-1]]
print(len(nc)-1,len(dc)-1)
ev=lambda c,x:sum(a*pow(x,i,p) for i,a in enumerate(c))%p
bad=sorted(x for x,y in R if ev(nc,x)*pow(ev(dc,x),-1,p)%p!=y);print(len(bad))
ansB=','.join(map(str,nc))+'|'+','.join(map(str,dc))+'|'+','.join(map(str,bad))
nxt(55,[ansA,ansB])

# ======================================================================
# SECTION p56.py
# ======================================================================
A,B=load(56);J=A['observations'][0]['json'];n=11;Dm=J['distance'];Pl=J['placement'];I=J['interaction']
best=[10**18,None];sols=[]
def dfs(i,used,asg,cost):
    if cost>best[0]: return
    if i==n:
        if cost<best[0]: best[0]=cost;best[1]=list(asg);sols.clear()
        if cost==best[0]: sols.append(list(asg))
        return
    for s in range(n):
        if s in used or Pl[i][s] is None: continue
        c=cost+Pl[i][s]+sum(I[i][j]*Dm[s][asg[j]] for j in range(i))
        asg.append(s);used.add(s);dfs(i+1,used,asg,c);asg.pop();used.discard(s)
dfs(0,set(),[],0);print(best,len(sols))
ansA=','.join(map(str,best[1]))+f'|{best[0]}'
o=obs(B);card=o['card.json'];cal=card['calibration']
m,b=max(((m,b) for m in range(1,256,2) for b in range(256)),key=lambda mb:sum((mb[0]*x+mb[1])%256==y for x,y in cal))
print(m,b,sum((m*x+b)%256==y for x,y in cal),len(cal))
mi=pow(m,-1,256);prev=card['initial_feedback'];out=bytearray()
for e in o['capture.bin']: out.append(((e-b)*mi%256)^prev);prev=e
ansB=arch(bytes(out),card);print(ansB)
nxt(56,[ansA,ansB])

# ======================================================================
# SECTION p57.py
# ======================================================================
from ortools.sat.python import cp_model
A,B=load(57);o=A['observations'][0]['json'];names=o['names']
m=cp_model.CpModel();X={nm:m.NewIntVar(0,9,nm) for nm in names};m.AddAllDifferent(list(X.values()))
for k in o['constraints']:
    a,b,v=X[k['a']],X[k['b']],k['value'];d=m.NewIntVar(0,9,'');m.AddAbsEquality(d,a-b);t=k['kind']
    if t=='distance': m.Add(d==v)
    elif t=='before': m.Add(a<b)
    elif t=='parity': q=m.NewIntVar(0,5,'');m.Add(d==2*q+v)
    elif t=='gap': m.Add(d>=v)
    else: raise Exception(t)
s=cp_model.CpSolver();assert s.Solve(m)==cp_model.OPTIMAL
seat=','.join(sorted(names,key=lambda nm:s.Value(X[nm])))
J=B['observations'][0]['json'];It=J['items'];cc=J['class_counts']
cls=[[x for x in It if x['class']==k] for k in range(5)]
def combos(ks):
    res=[((0,0),[])]
    for k in ks:
        new=[]
        for (m,f),ids in res:
            for c in itertools.combinations(cls[k],cc[k]):
                new.append(((m+sum(x['mass'] for x in c),f+sum(x['flux'] for x in c)),ids+[x['id'] for x in c]))
        res=new
    return res
print([len(c) for c in cls])
L=combos([0,1,2]);R={}
for s,ids in combos([3,4]): R.setdefault(s,[]).append(ids)
sol=[]
for (m,f),ids in L:
    k=(J['total_mass']-m,J['total_flux']-f)
    for r in R.get(k,[]): sol.append(sorted(ids+r,key=lambda s:int(s[1:])))
print(len(sol));ansA=','.join(sol[0])

print(seat,len(sol));nxt(57,[seat,','.join(sol[0])])

# ======================================================================
# SECTION p58.py
# ======================================================================
from ortools.sat.python import cp_model
A,B=load(58);J=A['observations'][0]['json'];p=J['p']
rows=[]
for xs,ys in J['probes']:
    # S_i = alpha*S0 + const (track coefficients of S0 as linear [cS0, const]); y_i = a x_i + b + S_i
    cS,cc=1,0
    for x,y in zip(xs,ys):
        rows.append([x,1,cS,(y-cc)%p])  # a*x + b + cS*S0 = y - cc
        cS,cc=(3*cS)%p,(3*cc+5*x+y)%p
a,b,S0=solve_mod(rows,3,p);print(a,b,S0)
assert all((r[0]*a+r[1]*b+r[2]*S0)%p==r[3] for r in rows)
S=S0;out=bytearray()
for y in J['target']:
    x=(y-b-S)*pow(a,-1,p)%p;out.append(x);S=(3*S+5*x+y)%p
print(out,hashlib.sha256(bytes(out)).hexdigest()==J['answer_sha256']);ansA=out.decode()
J=B['observations'][0]['json'];W,H=J['width'],J['height']
m=cp_model.CpModel();X=[m.NewIntVar(0,J['max_cell'],'') for _ in range(W*H)]
for r in range(H): m.Add(sum(X[r*W:(r+1)*W])==J['row_totals'][r])
for c in range(W): m.Add(sum(X[c::W])==J['column_totals'][c])
ok=[]
for meas in J['measurements']:
    bv=m.NewBoolVar('');m.Add(sum(k*x for k,x in zip(meas['mask'],X))==meas['reading']).OnlyEnforceIf(bv);ok.append(bv)
m.Add(sum(ok)==len(ok)-J['faults'])
s=cp_model.CpSolver();assert s.Solve(m)==cp_model.OPTIMAL
grid=[s.Value(x) for x in X];bad=[meas['id'] for meas,bv in zip(J['measurements'],ok) if not s.Value(bv)]
# uniqueness
m.AddBoolOr([X[i]!=grid[i] for i in range(36)]) if False else None
bs=[]
for i,x in enumerate(X):
    bb=m.NewBoolVar('');m.Add(x!=grid[i]).OnlyEnforceIf(bb);m.Add(x==grid[i]).OnlyEnforceIf(bb.Not());bs.append(bb)
m.AddBoolOr(bs);print('unique',cp_model.CpSolver().Solve(m)==cp_model.INFEASIBLE)
ansB=''.join(map(str,grid))+'|'+','.join(sorted(bad))
nxt(58,[ansA,ansB])

# ======================================================================
# SECTION p59.py
# ======================================================================
import numpy as np
A,B=load(59);o=obs(A);rc=o['receiver.json']
cap=np.frombuffer(o['capture.i16'],'<i2').astype(np.int64);pl=np.frombuffer(o['pilot.i16'],'<i2')
# timing from pilot
runs=[];cur=1
for i in range(1,len(pl)):
    if pl[i]==pl[i-1]: cur+=1
    else: runs.append(cur);cur=1
runs.append(cur);print(runs[:45])
base=min(runs);per=[i+1 for i,r in enumerate(runs) if r==base+1];print(base,per[:5])
p=per[0];assert all(x%p==0 for x in per[:-1])
sync=[int(c) for c in rc['sync']];nbits=len(sync)+rc['payload_bytes']*2*7;nch=nbits*31
k=np.arange(nch);pos=k*base+k//p;ln=base+((k+1)%p==0)
cs=np.concatenate([[0],np.cumsum(cap)])
def chips(st):
    a=st+pos;b=a+ln;ok=b<=len(cap);v=np.zeros(nch);v[ok]=cs[b[ok]]-cs[a[ok]];return v
res=[]
for st in range(rc['start_interval'][0],rc['start_interval'][1]+1):
    ch=chips(st)[:len(sync)*31].reshape(len(sync),31)
    for ci,code in enumerate(rc['chip_candidates']):
        bits=ch@np.array(code);sc=np.dot(bits,np.array([1 if s else -1 for s in sync]))
        res.append((abs(sc),st,ci,np.sign(sc)))
res.sort(reverse=True);print(res[:6])
def ham_dec(c):
    syn=0
    for i in range(7):
        if c[i]: syn^=i+1
    if syn: c[syn-1]^=1
    return c[2]<<3|c[4]<<2|c[5]<<1|c[6]
out=[]
for sc,st,ci,sg in res[:6]:
    ch=chips(st).reshape(nbits,31);bits=(ch@np.array(rc['chip_candidates'][ci])*sg>0).astype(int)
    pay=bits[len(sync):];nw=len(pay)//7
    words=[[pay[j*nw+w] for j in range(7)] for w in range(nw)]
    nibs=[ham_dec(list(w)) for w in words]
    by=bytes(nibs[i]<<4|nibs[i+1] for i in range(0,len(nibs),2))
    good=zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big');print(st,ci,good,by[:32])
    if good: out.append(by[:32].decode())
print(out)
J=B['observations'][0]['json'];p=J['modulus'];d=J['degree_each'];R=[r for r in J['rows'] if r.get('unordered_pair')];e=J['bad_pairs']
S=bw([(r['x'],sum(r['unordered_pair'])%p) for r in R],d+1,e,p);Q=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in R],2*d+1,e,p)
D=[(a-4*b)%p for a,b in itertools.zip_longest(pmul(S,S,p),Q,fillvalue=0)];T=psqrt(D,p);i2=pow(2,-1,p)
f=[(a+b)*i2%p for a,b in itertools.zip_longest(S,T,fillvalue=0)];g=[(a-b)*i2%p for a,b in itertools.zip_longest(S,T,fillvalue=0)]
bad=sorted(r['x'] for r in R if sorted(r['unordered_pair'])!=sorted([peval(f,r['x'],p),peval(g,r['x'],p)]));print(len(bad))
lo,hi=sorted([f,g]);ansB=','.join(map(str,lo))+'|'+','.join(map(str,hi))+'|'+','.join(map(str,bad))
nxt(59,[out[0],ansB])

# ======================================================================
# SECTION p60.py
# ======================================================================
A,B=load(60)
o=obs(A)
fx=o['assembler-fixtures.json']['fixtures']
order=[];mask=[]
for j in range(3):
    pk=[bytes.fromhex(f['packed']) for f in fx]
    sc,k,m=max((collections.Counter(p[j]^f['logical'][k] for p,f in zip(pk,fx)).most_common(1)[0][1],k,collections.Counter(p[j]^f['logical'][k] for p,f in zip(pk,fx)).most_common(1)[0][0]) for k in range(3))
    order.append(k);mask.append(m)
def unpack(h):
    b=bytes.fromhex(h);r=[]
    for i in range(0,len(b),3):
        L=[0]*3
        for j in range(3): L[order[j]]=b[i+j]^mask[j]
        r.append(L)
    return r
T=[(bytes.fromhex(t['before']),unpack(t['packed_stream']),bytes.fromhex(t['exported_after'])) for t in o['compound-traces.json']['traces']]
ops=sorted({i[0] for _,p,_ in T for i in p});print(order,mask,ops,max(i[1] for _,p,_ in T for i in p),max(i[2] for _,p,_ in T for i in p))
cand=[set(range(16)) for _ in range(16)]
for s,p,e in T:
    wr={a%16 for _,a,b in p}; mb={b%16 for _,a,b in p}
    for i in range(16):
        cand[i]-={r for r in cand[i] if r not in wr and r not in mb and e[i]!=s[r]}
print([sorted(c) for c in cand])
perm=[c.pop() if len(c)==1 else None for c in cand];assert sorted(perm)==list(range(16))
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,n,a,b):
    a%=16
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+b)&255
    elif n=='ROL': k=b%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': c=b%16;r[a],r[c]=r[c],r[a]
    elif n=='MIX': r[a]=(r[a]+r[b%16])&255
    elif n=='MUL': r[a]=(r[a]*(b|1))&255
    else: r[a]^=r[b%16]
def ok(mp,t):
    s,p,e=t;r=list(s)
    for c,a,b in p:
        if c not in mp: return True
        step(r,mp[c],a,b)
    return all(e[i]==r[perm[i]] for i in range(16))
sols=[]
def rec(mp):
    if len(mp)==len(ops): sols.append(dict(mp));return
    c=ops[len(mp)]
    for n in N:
        if n in mp.values(): continue
        mp[c]=n
        if all(ok(mp,t) for t in T): rec(mp)
        del mp[c]
rec({});print(sols)
mp=sols[0]
r=[0]*16
ex=bytes.fromhex(o['terminal.json']['exported'])
for i in range(16): r[perm[i]]=ex[i]
pr=unpack(o['program.bin'].hex())
for c,a,b in pr[::-1]:
    n=mp[c];a%=16
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]-b)&255
    elif n=='ROL': k=(8-b%8)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': d=b%16;r[a],r[d]=r[d],r[a]
    elif n=='MIX': assert b%16!=a;r[a]=(r[a]-r[b%16])&255
    elif n=='MUL': r[a]=(r[a]*pow(b|1,-1,256))&255
    else: assert b%16!=a;r[a]^=r[b%16]
a1=bytes(r).hex()+'|'+','.join(map(str,order))+'|'+','.join(map(str,mask))+'|'+','.join(map(str,perm))+'|'+','.join(f'{c}:{mp[c]}' for c in ops)

from ortools.sat.python import cp_model
J=B['observations'][0]['json'];n=J['size']
def runs_options(runs,total):
    idx=[i for i,r in enumerate(runs) if r is None];known=sum(r for r in runs if r is not None);rem=total-known
    if not idx: return [runs]
    out=[]
    for split in itertools.product(range(1,rem+1),repeat=len(idx)):
        if sum(split)==rem:
            r=list(runs)
            for i,v in zip(idx,split): r[i]=v
            out.append(r)
    return out
def placements(runs):
    k=len(runs);res=[]
    def rec(i,pos,cells):
        if i==k: res.append(tuple(cells+[0]*(n-len(cells))));return
        rest=sum(runs[i+1:])+len(runs)-i-1
        for s in range(pos,n-rest-runs[i]+1):
            c=cells+[0]*(s-len(cells))+[1]*runs[i]
            if i<k-1: c=c+[0]
            rec(i+1,len(c),c)
    rec(0,0,[]);return res
m=cp_model.CpModel();X=[[m.NewBoolVar('') for _ in range(n)] for _ in range(n)]
tot=0
for lines,get in ((J['rows'],lambda i:X[i]),(J['columns'],lambda j:[X[i][j] for i in range(n)])):
    for i,l in enumerate(lines):
        T=set()
        for r in runs_options(l['runs'],l['total']): T.update(placements(r))
        tot+=len(T);m.AddAllowedAssignments(get(i),list(T))
print('tuples',tot)
h=n//2;q=J['quadrants']
for k,(r0,c0) in enumerate([(0,0),(0,h),(h,0),(h,h)]): m.Add(sum(X[i][j] for i in range(r0,r0+h) for j in range(c0,c0+h))==q[k])
m.Add(sum(X[i][i] for i in range(n))==J['diagonals'][0]);m.Add(sum(X[i][n-1-i] for i in range(n))==J['diagonals'][1])
s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True
class CB(cp_model.CpSolverSolutionCallback):
    def __init__(s):super().__init__();s.sols=[]
    def on_solution_callback(s):
        s.sols.append(''.join(str(s.Value(X[i][j])) for i in range(n) for j in range(n)))
        if len(s.sols)>=2: s.StopSearch()
cb=CB();s.Solve(m,cb);print('solutions',len(cb.sols));nono=cb.sols[0]

print(a1[:80]);nxt(60,[a1,nono])

# ======================================================================
print('\nFLAG:',open('f61.json').read().strip())
