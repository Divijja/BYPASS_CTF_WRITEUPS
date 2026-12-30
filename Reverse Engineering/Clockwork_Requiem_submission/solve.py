#!/usr/bin/env python3
"""Clockwork Requiem solver (BYPASS_CTF).

Usage:    python solve.py Clockwork_Requiem.cvm
Requires: Python 3.10+, numpy, ortools   (pip install numpy ortools)

Stage 1 learns the VM's export transform from the traces and runs the program
backwards. Stage 2 walks the 61 encrypted records, solving each puzzle by title.
"""
import collections, hashlib, json, struct, sys, zlib

# ===================== container =====================
raw_file = open(sys.argv[1], 'rb').read()
pos, CHUNKS = 4, {}
while pos + 8 <= len(raw_file):
    size = struct.unpack('>I', raw_file[pos+4:pos+8])[0]
    CHUNKS[raw_file[pos:pos+4]] = raw_file[pos+8:pos+8+size]
    pos += 8 + size

# ===================== stage 1: the VM =====================
VM_NAMES = ['SWAP', 'ROL', 'ADD', 'MIX', 'XORMIX', 'MUL', 'XOR']   # by p1 ^ 0x9e

def vm_decode(p):
    return p[1] ^ 0x9e, p[0] ^ 0x75, p[2] ^ 3

def vm_step(s, op, a, b, inverse=False):
    name = VM_NAMES[op]
    if name == 'SWAP':
        s[a], s[b] = s[b], s[a]
    elif name == 'ROL':
        r = (8 - (b & 7)) & 7 if inverse else b & 7
        s[a] = ((s[a] << r) | (s[a] >> (8 - r))) & 255
    elif name == 'ADD':
        s[a] = (s[a] + (-b if inverse else b)) & 255
    elif name == 'MIX':
        s[a] = (s[a] + (-s[b] if inverse else s[b])) & 255
    elif name == 'XORMIX':
        s[a] ^= s[b]
    elif name == 'MUL':
        m = (2 * b + 1) & 255
        s[a] = (s[a] * (pow(m, -1, 256) if inverse else m)) & 255
    else:
        s[a] ^= b

def recover_dispatch():
    t, i, traces = CHUNKS[b'TRCE'], 0, []
    while i < len(t):
        n = t[i]
        before = t[i+1:i+81]
        code = t[i+81:i+81+3*n]
        export = t[i+81+3*n:i+161+3*n]
        i += 161 + 3 * n
        state = list(before)
        for j in range(0, len(code), 3):
            vm_step(state, *vm_decode(code[j:j+3]))
        traces.append((state, list(export)))
    # export[k] = state[perm[k]] ^ const[k]
    perm, const = [], []
    for k in range(80):
        count, j, c = max((cnt, j, c) for j in range(80)
                          for c, cnt in collections.Counter(e[k] ^ s[j] for s, e in traces).most_common(1))
        perm.append(j)
        const.append(c)
    assert all([s[perm[k]] ^ const[k] for k in range(80)] == e for s, e in traces)
    state = [0] * 80
    for k in range(80):
        state[perm[k]] = CHUNKS[b'TERM'][k] ^ const[k]
    prog = CHUNKS[b'PROG']
    for j in range(len(prog) - 3, -1, -3):
        vm_step(state, *vm_decode(prog[j:j+3]), inverse=True)
    frame = bytes(state)
    n = frame[2]
    data = frame[3:3+n]
    assert frame[:2] == b'CV' and zlib.crc32(data).to_bytes(4, 'big') == frame[3+n:7+n]
    return data.decode()

# ===================== shared helpers =====================
def solve(A,b,p):
    """any unique solution of consistent linear system mod prime p, else None"""
    n=len(A[0]);M=[[v%p for v in r]+[y%p] for r,y in zip(A,b)];r=0
    for c in range(n):
        i=next((i for i in range(r,len(M)) if M[i][c]),None)
        if i is None: return None
        M[r],M[i]=M[i],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for k in range(len(M)):
            if k!=r and M[k][c]:
                f=M[k][c];M[k]=[(x-f*y)%p for x,y in zip(M[k],M[r])]
        r+=1
    if any(M[k][n] for k in range(r,len(M))): return None
    return [M[i][n] for i in range(n)]
def peval(c,x,p):
    v=0
    for a in reversed(c):v=(v*x+a)%p
    return v
def ransac_poly(pts,p,ncoef,maxbad,seed=1,tries=100000):
    import random
    rnd=random.Random(seed)
    for _ in range(tries):
        S=rnd.sample(pts,ncoef)
        c=solve([[pow(x,i,p) for i in range(ncoef)] for x,y in S],[y for x,y in S],p)
        if c and sum(peval(c,x,p)!=y for x,y in pts)<=maxbad: return c
    raise Exception('no poly')
def affine_fit(pairs,p,maxbad,seed=1,tries=100000):
    """y = Mx+v ; rows of [M|v]; returns (rows,bad_indices)"""
    import random
    rnd=random.Random(seed);n=len(pairs[0][0]);m=len(pairs[0][1])
    for _ in range(tries):
        S=rnd.sample(pairs,n+1)
        rows=[]
        for i in range(m):
            s=solve([list(x)+[1] for x,y in S],[y[i] for x,y in S],p)
            if s is None: break
            rows.append(s)
        if len(rows)<m: continue
        bad=[k for k,(x,y) in enumerate(pairs) if any((sum(a*b for a,b in zip(r,list(x)+[1]))-y[i])%p for i,r in enumerate(rows))]
        if len(bad)<=maxbad: return rows,bad
    raise Exception('no affine')
def inv_affine(rows,y,p):
    return solve([r[:-1] for r in rows],[(yy-r[-1])%p for r,yy in zip(rows,y)],p)
def gsolve(eqs,n=None):
    """eqs (mask,rhs) GF2; returns x (free vars 0) or None if inconsistent / under-determined when n given"""
    piv={}
    for m,r in eqs:
        while m:
            h=m.bit_length()-1
            if h in piv: m^=piv[h][0];r^=piv[h][1]
            else: piv[h]=(m,r);break
        else:
            if r: return None
    if n is not None and len(piv)<n: return None
    x=0
    for h in sorted(piv):
        m,r=piv[h]
        if r^(bin(m&x).count('1')&1): x|=1<<h
    return x
def other(j,*known):
    k=[x for x in j if x not in known and x!='answer_sha256']
    assert len(k)==1,k
    return j[k[0]]
def nullvec(A,p):
    """returns nullspace basis of A mod p"""
    n=len(A[0]);M=[[v%p for v in r] for r in A];piv=[];r=0
    for c in range(n):
        i=next((i for i in range(r,len(M)) if M[i][c]),None)
        if i is None: continue
        M[r],M[i]=M[i],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for k in range(len(M)):
            if k!=r and M[k][c]:
                f=M[k][c];M[k]=[(x-f*y)%p for x,y in zip(M[k],M[r])]
        piv.append(c);r+=1
    out=[]
    for f in range(n):
        if f in piv: continue
        v=[0]*n;v[f]=1
        for i,c in enumerate(piv): v[c]=-M[i][f]%p
        out.append(v)
    return out
OPN=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def vmstep(s,name,a,b,inv=False):
    if name=='XOR':s[a]^=b
    elif name=='ADD':s[a]=(s[a]+(-b if inv else b))&255
    elif name=='ROL':
        r=b&7
        if inv:r=(8-r)&7
        s[a]=((s[a]<<r)|(s[a]>>(8-r)))&255
    elif name=='SWAP':s[a],s[b]=s[b],s[a]
    elif name=='MIX':s[a]=(s[a]+(-s[b] if inv else s[b]))&255
    elif name=='MUL':
        m=b|1;s[a]=(s[a]*(pow(m,-1,256) if inv else m))&255
    else:s[a]^=s[b]
def solve_vm(T,ops):
    """T: (before,[(op,a,b)],exported). returns list of (opmap,perm: export slot->canonical reg)"""
    import itertools
    n=len(T[0][0]);found=[]
    T=sorted(T,key=lambda t:len(t[1]))
    for names in itertools.permutations(OPN):
        M=dict(zip(ops,names));cand=None
        for bf,ins,ex in T:
            s=list(bf);ok=True
            for o,a,b in ins:
                nm=M[o]
                if nm in('SWAP','MIX','XORMIX') and not(b<n and a!=b): ok=False;break
                vmstep(s,nm,a,b)
            if not ok: cand=None;break
            pos={}
            for c,v in enumerate(s): pos.setdefault(v,set()).add(c)
            cand=[pos.get(ex[k],set()) if cand is None else cand[k]&pos.get(ex[k],set()) for k in range(n)]
            if not all(cand): cand=None;break
        if cand: found.append((M,cand))
    return found
def gf2_robust(rows,n,seed=1,tries=20000,maxbad=None):
    """rows (mask,rhs); best-consensus solution of n unknowns"""
    import random
    rnd=random.Random(seed);best=(10**9,None);seen=0
    for t in range(tries):
        x=gsolve(rnd.sample(rows,min(len(rows),n+2)),n)
        if x is None: continue
        bad=sum((bin(m&x).count('1')&1)!=r for m,r in rows)
        if bad<best[0]: best=(bad,x);seen=0
        elif x==best[1]: seen+=1
        if seen>=3 or best[0]==0 or (maxbad is not None and best[0]<=maxbad): break
    return best[1],best[0]

# ===================== puzzle solvers =====================
SOLVERS = {}

# --- Exponent Ledger, Interaction Ghost ---
import random,itertools
from fractions import Fraction
def ledger(items,spec,data):
    j=items[0]['json'];p=j['p'];es=[]
    for g,v in j['calibration']:
        x=1
        for e in range(65536):
            if x==v: break
            x=x*g%p
        es.append(e)
    return ''.join(chr(pow(t,pow(es[i%8],-1,65536),p)) for i,t in enumerate(j['target']))
def fsolve(A,b,P=2147483647):
    n=len(A[0]);M=[[v%P for v in r]+[y%P] for r,y in zip(A,b)]
    for c in range(n):
        i=next((i for i in range(c,len(M)) if M[i][c]),None)
        if i is None: return None
        M[c],M[i]=M[i],M[c];iv=pow(M[c][c],-1,P);M[c]=[v*iv%P for v in M[c]]
        for r in range(len(M)):
            if r!=c and M[r][c]:
                f=M[r][c];M[r]=[(x-f*y)%P for x,y in zip(M[r],M[c])]
    return [v if v<P//2 else v-P for v in (M[i][n] for i in range(n))]
def ghost(items,spec,data):
    j=items[0]['json'];R=j['rows'];n=j['features'];B=j['bound'];good=len(R)-j['corrupt_rows']
    rnd=random.Random(1);pairs=list(itertools.combinations(range(n),2))
    feats={pq:[[1]+r['features']+[r['features'][pq[0]]*r['features'][pq[1]]] for r in R] for pq in pairs}
    for it in range(20000):
        idx=rnd.sample(range(len(R)),n+2)
        for pq in pairs:
            F=feats[pq];x=fsolve([F[i] for i in idx],[R[i]['output'] for i in idx])
            if x is None or max(map(abs,x))>B or x[-1]==0: continue
            bad=[r['id'] for f,r in zip(F,R) if sum(a*b for a,b in zip(f,x))!=r['output']]
            if len(bad)==j['corrupt_rows']:
                return f'{pq[0]},{pq[1]}|'+','.join(map(str,x))+'|'+','.join(sorted(bad))
SOLVERS.update({'Exponent Ledger':ledger,'Interaction Ghost':ghost})
# --- Rotated Bit Bus, Binary Lattice ---
import json,random
def bus(items,spec,data):
    j=items[0]['json'];P=j['probes']
    src=[];
    for i in range(32):
        best=max((max((sum(((x>>s)&1)^m==((y>>i)&1) for x,y in P),s,m) for m in (0,1)) for s in range(32)))
        src.append(best[1:])
    assert len({s for s,m in src})==32
    out=b''
    for y in j['target']:
        x=0
        for i,(s,m) in enumerate(src): x|=(((y>>i)&1)^m)<<s
        out+=x.to_bytes(4,'little')
    return out.decode()
def gsolve_sample(eqs,n):
    # eqs (mask,rhs) over GF2 -> unique solution or None
    piv={}
    for m,r in eqs:
        while m:
            h=m.bit_length()-1
            if h in piv: m^=piv[h][0];r^=piv[h][1]
            else: piv[h]=(m,r);break
    if len(piv)<n: return None
    x=0
    for h in sorted(piv):
        m,r=piv[h]
        if r^(bin(m&x).count('1')&1): x|=1<<h
    return x
def robust(rows,n,maxf,seed=1,tries=200000):
    rnd=random.Random(seed)
    for _ in range(tries):
        x=gsolve_sample(rnd.sample(rows,n+1),n)
        if x is None: continue
        if sum((bin(m&x).count('1')&1)!=r for m,r in rows)<=maxf: return x
    raise Exception('no fit')
def lattice(items,spec,data):
    j=items[0]['json'];w=j['width'];T=j['traces']
    M=[robust([(a|1<<w,(b>>i)&1) for a,b in T],w+1,j['max_faults_per_output_bit'],i) for i in range(w)]
    out=[]
    for c in j['capture']:
        x=gsolve_sample([(M[i]&((1<<w)-1),((c>>i)&1)^(M[i]>>w)) for i in range(w)],w)
        out.append('%05x'%x)
    return ','.join(out)
SOLVERS.update({'Rotated Bit Bus':bus,'Binary Lattice':lattice})
# --- Split Codeword, Reordered Alphabet ---
import random,base64,zlib,hashlib,json
def msolve(M,p):
    n=len(M);M=[r[:] for r in M]
    for c in range(len(M[0])-1):
        i=next((i for i in range(c,n) if M[i][c]%p),None)
        if i is None: return None
        M[c],M[i]=M[i],M[c];iv=pow(M[c][c],-1,p);M[c]=[v*iv%p for v in M[c]]
        for r in range(n):
            if r!=c and M[r][c]:
                f=M[r][c];M[r]=[(x-f*y)%p for x,y in zip(M[r],M[c])]
    return [M[i][-1] for i in range(len(M[0])-1)]
def split(items,spec,data):
    j=items[0]['json'];p=j['p'];O=j['observations'];rnd=random.Random(1)
    ev=lambda c,x:(pow(x,9,p)+sum(a*pow(x,i,p) for i,a in enumerate(c)))%p
    while True:
        S=rnd.sample(O,9)
        c=msolve([[pow(x,i,p) for i in range(9)]+[(y-pow(x,9,p))%p] for x,y in S],p)
        if c and sum(ev(c,x)!=y for x,y in O)<=5:
            r=[x for x in range(p) if ev(c,x)==0]
            if len(r)==9: return ','.join(map(str,r))
def alphabet(items,spec,data):
    D={i['name']:i for i in items}
    card=D['card.json']['json'];rec=D['records.json']['json']
    m={}
    for e in card['examples']:
        std=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
        for a,b in zip(e['encoded'],std):
            assert m.setdefault(a,b)==b
    recs=rec if isinstance(rec,list) else rec['records']
    k=list(recs[0])
    good={}
    for r in recs:
        num=next(r[x] for x in ('order','number','n','index','seq','id') if x in r)
        body=next(r[x] for x in ('content','body','data','text','encoded') if x in r)
        crc=next(r[x] for x in ('crc32','crc') if x in r)
        c=zlib.crc32(body.encode())
        if (c==crc) or (isinstance(crc,str) and int(crc,16)==c):
            assert good.setdefault(num,body)==body
    s=''.join(m[c] for n in sorted(good,key=lambda v:int(v)) for c in good[n])
    s+='='*(-len(s)%8)
    b=base64.b32decode(s)
    assert hashlib.sha256(b).hexdigest()==card['archive_sha256'],len(b)
    return b[256:304].decode()
SOLVERS.update({'Split Codeword':split,'Reordered Alphabet':alphabet})
# --- Interference Spectrum, Quiet Carrier: Overlapping Frames ---
import json,base64,struct,zlib
def spectrum(items,spec,data):
    j=items[0]['json'];C=j['costs'];n=len(C);adj=[set() for _ in range(n)]
    for a,b in j['edges']:adj[a].add(b);adj[b].add(a)
    best=[10**9,None];col=[None]*n
    def rec(k,cost):
        lb=0;pick=None;pd=None
        for v in range(n):
            if col[v] is None:
                d=[c for c in range(4) if all(col[u]!=c for u in adj[v])]
                if not d:return
                lb+=min(C[v][c] for c in d)
                if pick is None or (len(d),-len(adj[v]))<(len(pd),-len(adj[pick])): pick,pd=v,d
        if cost+lb>best[0]:return
        if pick is None:
            s=''.join(map(str,col))
            if (cost,s)<(best[0],best[1] or '9'):best[:]=[cost,s]
            return
        for c in sorted(pd,key=lambda c:C[pick][c]):
            col[pick]=c;rec(k+1,cost+C[pick][c]);col[pick]=None
    rec(0,0);return f'{best[0]}|{best[1]}'
def load(i):
    b=base64.b64decode(i['base64']);return struct.unpack('<%dh'%(len(b)//2),b)
def carrier(items,spec,data):
    D={i['name']:i for i in items};x=load(D['capture.i16']);R=D['receiver.json']['json']
    N=len(x);pre=[0]
    for v in x: pre.append(pre[-1]+v)
    nb=len(R['sync'])+R['payload_bytes']*14
    out=[]
    cands=[]
    for r in R['base_candidates']:
        for p in R['extra_period_candidates']:
            T=nb*31
            if T*r+T//p>N: continue
            off=[c*r+c//p for c in range(T+1)]
            ns=len(R['sync'])*31
            for ci,code in enumerate(R['chip_candidates']):
                tpl=[(1 if R['sync'][c//31]=='1' else -1)*code[c%31] for c in range(ns)]
                # edge weights so correlation is a short sum over prefix sums
                edges={}
                for c,t in enumerate(tpl):
                    edges[off[c+1]]=edges.get(off[c+1],0)+t;edges[off[c]]=edges.get(off[c],0)-t
                E=[(o,w) for o,w in edges.items() if w]
                for st in range(R['start_interval'][0],R['start_interval'][1]+1):
                    if st+off[T]>N: break
                    v=sum(w*pre[st+o] for o,w in E)
                    cands.append((abs(v)/off[ns]**.5,1 if v>0 else -1,r,p,ci,st))
    cands.sort(reverse=True)
    seen=[]
    for sc,pol,r,p,ci,st in cands:
        if any(ci==c and abs(st-s)<8 for c,s in seen): continue
        seen.append((ci,st))
        code=R['chip_candidates'][ci];off=lambda c:c*r+c//p
        for bitmap in (1,0):
            bits=[]
            for b in range(nb):
                v=sum(code[c]*(pre[st+off(b*31+c+1)]-pre[st+off(b*31+c)]) for c in range(31))*pol
                bits.append(int(v>0)^(0 if bitmap else 1))
            body=bits[len(R['sync']):];ncw=len(body)//7;data_=[]
            for i in range(ncw):
                w=[body[k*ncw+i] for k in range(7)]
                s=0
                for pos in range(1,8):
                    if w[pos-1]:s^=pos
                if s:w[s-1]^=1
                data_+= [w[2],w[4],w[5],w[6]]
            by=bytes(int(''.join(map(str,data_[i:i+8])),2) for i in range(0,len(data_),8))
            if zlib.crc32(by[:32]).to_bytes(4,'big')==by[32:36]: return by[:32].decode()
        if len(seen)>30: break
    raise Exception('nodecode %s'%cands[:5])
SOLVERS.update({'Interference Spectrum':spectrum,'Quiet Carrier: Overlapping Frames':carrier})
# --- Numbered Shares, Circular Multiplication ---
import random
def shares(items,spec,data):
    j=items[0]['json'];p=j['p']
    f={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(f[(u,v)],y) for u,v,y in j['shares']]
    c=ransac_poly(pts,p,12,9)
    return ','.join(map(str,c))
def circ(items,spec,data):
    j=items[0]['json'];p=j['p'];n=17
    A=[];b=[]
    for x,y in j['probes']:
        for i in range(n):A.append([x[(i-k)%n] for k in range(n)]);b.append(y[i])
    k=solve(A,b,p)
    K=[[k[(i-c)%n] for c in range(n)] for i in range(n)]
    key=next(x for x in j if x not in('p','probes','answer_sha256'))
    T=j[key]
    if not isinstance(T[0],list):T=[T]
    out=b''
    for t in T: out+=bytes(solve(K,t,p))
    return out.rstrip(b'\0').decode()
SOLVERS.update({'Numbered Shares':shares,'Circular Multiplication':circ})
# --- Rational Refraction, Affine Transport ---
import random,base64,hashlib
def rational(items,spec,data):
    j=items[0]['json'];p=j['prime'];n=j['numerator_degree'];d=j['denominator_degree'];R=j['rows'];rnd=random.Random(1)
    row=lambda x,y:[pow(x,i,p) for i in range(n+1)]+[-y*pow(x,i,p) for i in range(d)]
    while True:
        S=rnd.sample(R,n+d+1)
        s=solve([row(x,y) for x,y in S],[y*pow(x,d,p) for x,y in S],p)
        if not s: continue
        bad=[x for x,y in R if (sum(a*b for a,b in zip(row(x,y),s))-y*pow(x,d,p))%p]
        if len(bad)<=j['faults']:
            return ','.join(map(str,s[:n+1]))+'|'+','.join(map(str,s[n+1:]+[1]))+'|'+','.join(map(str,sorted(bad)))
def affine(items,spec,data):
    D={i['name']:i for i in items};j=D['card.json']['json'];c=base64.b64decode(D['capture.bin']['base64'])
    a,b=max(((a,b) for a in range(1,256,2) for b in range(256)),key=lambda t:sum((t[0]*x+t[1])&255==y for x,y in j['calibration']))
    ivk=[k for k in j if 'iv' in k.lower() or 'initial' in k.lower() or 'feedback' in k.lower()]
    prev=j['initial_feedback'];out=bytearray()
    ai=pow(a,-1,256)
    for y in c:
        out.append(((y-b)*ai&255)^prev);prev=y
    if hashlib.sha256(out).hexdigest()!=j['archive_sha256']: raise Exception('sha %s %s'%(list(j),len(out)))
    return bytes(out[256:304]).decode()
SOLVERS.update({'Rational Refraction':rational,'Affine Transport':affine})
# --- Composite Register ---
def composite(items,spec,data):
    j=items[0]['json'];p=j['p'];rows,bad=affine_fit(j['probes'],p,5)
    key=next(x for x in j if x not in('p','probes','answer_sha256'))
    T=j[key]
    if not isinstance(T[0],list):T=[T]
    out=[]
    for t in T: out+=inv_affine(rows,t,p)
    return bytes(out).rstrip(b'\0').decode()
SOLVERS.update({'Composite Register':composite})
# --- Triangular Function ---
import itertools
def triangular(items,spec,data):
    j=items[0]['json'];w=j['width'];P=j['probes'];M=[]
    for i in range(w):
        fits=[]
        for pair in ([None] if i<2 else itertools.combinations(range(i),2)):
            eqs=[]
            for x,y in P:
                m=(x&((1<<i)-1))|1<<i
                if pair: m|=((x>>pair[0])&(x>>pair[1])&1)<<(i+1)
                eqs.append((m,((y^x)>>i)&1))
            s=gsolve(eqs)
            if s is not None and (not pair or s>>(i+1)&1): fits.append((pair,s))
        assert len(fits)==1,(i,len(fits))
        M.append(fits[0])
    out=b''
    for y in j['target']:
        x=0
        for i,(pair,s) in enumerate(M):
            m=(x&((1<<i)-1))|1<<i
            if pair: m|=((x>>pair[0])&(x>>pair[1])&1)<<(i+1)
            x|=(((y>>i)&1)^(bin(m&s).count('1')&1))<<i
        out+=x.to_bytes((w+7)//8,'little')
    return out.rstrip(b'\0').decode()
SOLVERS.update({'Triangular Function':triangular})
# --- Resonance Kernel, Packed Oracle ---
import itertools,base64,zlib
def resonance(items,spec,data):
    D={i['name']:i['json'] for i in items};j=D['impulse-calibration.json'];ring=D['shuffled-ring.json']
    p=2147483647;n=j['kernel_length'];T=j['trials'];import random;rnd=random.Random(1)
    cen=lambda v:v if v<p//2 else v-p
    while True:
        S=rnd.sample(T,n+1)
        s=solve([x+[1] for x,y in S],[y for x,y in S],p)
        if not s: continue
        s=[cen(v) for v in s];k,b=s[:n],s[n]
        if k[0]!=1 or any(abs(v)>3 for v in k) or abs(b)>50: continue
        if sum(sum(a*c for a,c in zip(k,x))+b!=y for x,y in T)<=j['faults']: break
    keys={a:v for a,v in ring.items()}
    obs=next(v for a,v in keys.items() if isinstance(v,list) and len(v)>20)
    hist=next(v for a,v in keys.items() if isinstance(v,list) and len(v)==8)
    crc=next(v for a,v in keys.items() if 'crc' in a.lower())
    for r in range(len(obs)):
        seq=obs[r:]+obs[:r]
        h=list(hist)  # chronological
        out=[]
        for y in seq:
            x=y-b-sum(k[i]*h[-i] for i in range(1,n))
            if not 0<=x<128: break
            out.append(x);h.append(x)
        else:
            m=bytes(out)
            c=zlib.crc32(m)
            if c==(int(crc,16) if isinstance(crc,str) else crc): return m.decode()+'|'+','.join(map(str,k+[b]))
    raise Exception('ring %s %s'%(list(ring),{a:str(v)[:80] for a,v in ring.items()}))
def oracle(items,spec,data):
    D={i['name']:i for i in items}
    fx=D['assembler-fixtures.json']['json'];tr=D['compound-traces.json']['json']
    F=[(f['logical'],bytes.fromhex(f['packed'])) for f in fx['fixtures']]
    src=[];mask=[]
    for j in range(3):
        best=max((sum((l[s]^m)==q[j] for l,q in F),s,m) for s in range(3) for m in range(256))
        src.append(best[1]);mask.append(best[2])
    assert sorted(src)==[0,1,2]
    def dec(q):
        l=[0]*3
        for j in range(3):l[src[j]]=q[j]^mask[j]
        return l
    ops=sorted({l[0] for l,q in F if bytes(l[src[j]]^mask[j] for j in range(3))==q})
    assert len(ops)==7,ops
    def step(s,name,a,b,inv=False):
        if name=='XOR':s[a]^=b
        elif name=='ADD':s[a]=(s[a]+(-b if inv else b))&255
        elif name=='ROL':
            r=b&7
            if inv:r=(8-r)&7
            s[a]=((s[a]<<r)|(s[a]>>(8-r)))&255
        elif name=='SWAP':s[a],s[b]=s[b],s[a]
        elif name=='MIX':
            if a==b: assert not inv
            s[a]=(s[a]+(-s[b] if inv else s[b]))&255
        elif name=='MUL':
            m=b|1;s[a]=(s[a]*(pow(m,-1,256) if inv else m))&255
        else:s[a]^=s[b]
    T=[]
    for t in tr['traces']:
        q=bytes.fromhex(t['packed_stream'])
        T.append((bytes.fromhex(t['before']),[dec(q[i:i+3]) for i in range(0,len(q),3)],bytes.fromhex(t['exported_after'])))
    n=len(T[0][0]);found=[]
    for names in itertools.permutations(['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']):
        M=dict(zip(ops,names));cand=[set(range(n)) for _ in range(n)]
        for bf,ins,ex in T:
            s=list(bf)
            for o,a,b in ins:step(s,M[o],a,b)
            for k in range(n):cand[k]={c for c in cand[k] if s[c]==ex[k]}
            if not all(cand):break
        else:found.append((M,cand))
    assert len(found)==1,len(found)
    M,cand=found[0];assert all(len(c)==1 for c in cand);perm=[c.pop() for c in cand]
    pr=base64.b64decode(D['program.bin']['base64'])
    ex=bytes.fromhex(D['terminal.json']['json']['exported']);s=[0]*n
    for k in range(n):s[perm[k]]=ex[k]
    for i in range(len(pr)-3,-1,-3):
        o,a,b=dec(pr[i:i+3]);step(s,M[o],a,b,True)
    return '|'.join([bytes(s).hex(),','.join(map(str,src)),','.join(map(str,mask)),','.join(map(str,perm)),','.join(f'{o}:{M[o]}' for o in ops)])
SOLVERS.update({'Resonance Kernel':resonance,'Packed Oracle':oracle})
# --- Sheared Codebook, Locked Circuit: Clockwork Labyrinth ---
import zlib,heapq
def cw(n):
    w=[0]*7;d=[(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1]
    for pos,v in zip((3,5,6,7),d):w[pos-1]=v
    for p in (1,2,4):
        w[p-1]=sum(w[i-1] for i in range(1,8) if i&p and i!=p)&1
    return w
def codebook(items,spec,data):
    D={i['name']:i['json'] for i in items};cap=D['capture.json'];cal=D['codebook-calibration.json']
    tr=cal['training'];tags={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
    perm=[];pol=[]
    for e in range(7):
        _,c,m=max((sum(cw(n)[c]^m==o[e] for n,o in tr),c,m) for c in range(7) for m in (0,1))
        perm.append(c);pol.append(m)
    assert len(set(perm))==7
    W=cap['word_count'];bits=cap['bits'];assert len(bits)==7*W
    planes={tags[t]:bits[i*W:(i+1)*W] for i,t in enumerate(cap['planes'])}
    nibs=[]
    for k in range(W):
        w=[0]*7
        for e in range(7):w[perm[e]]=int(planes[e][k])^pol[e]
        s=0
        for i in range(7):
            if w[i]:s^=i+1
        if s:w[s-1]^=1
        nibs.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    b=bytes(nibs[i]*16+nibs[i+1] for i in range(0,W,2))
    assert zlib.crc32(b[:-4]).to_bytes(4,'big')==b[-4:],b
    return b[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))
def labyrinth(items,spec,data):
    j=items[0]['json'];G=j['rows'];limit=j['time_limit']
    pos={c:(r,i) for r,row in enumerate(G) for i,c in enumerate(row) if c in 'SX'}
    q=[(0,'',pos['S'],(0,0,0),0)];seen=set()
    mv={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
    while q:
        t,path,p,keys,bits=heapq.heappop(q)
        if G[p[0]][p[1]]=='X' and path: return f'{t}|{path}'
        k=(p,keys,bits,t%5)
        if k in seen: continue
        seen.add(k)
        for m,(dr,dc) in mv.items():
            r,c=p[0]+dr,p[1]+dc;ch=G[r][c]
            if ch=='#': continue
            nt=t+(3 if ch=='~' and m!='W' else 1);nk=list(keys);nb=bits
            if nt>limit: continue
            if m!='W':
                if ch in 'abc':
                    i='abc'.index(ch)
                    if nk[i]==0:nk[i]=1
                elif ch in 'ABC':
                    i='ABC'.index(ch)
                    if nk[i]==0: continue
                    nk[i]=2
                elif ch in '1234': nb^=1<<(int(ch)-1)
                if ch=='!' and nb!=15: continue
                if ch=='%' and nb&5!=5: continue
                if ch=='?' and nt%5 not in (0,1): continue
                if ch=='X' and not (tuple(nk)==(2,2,2) and nb==15): continue
            else:
                pass
            heapq.heappush(q,(nt,path+m,(r,c),tuple(nk),nb))
    raise Exception('noroute')
SOLVERS.update({'Sheared Codebook':codebook,'Locked Circuit: Clockwork Labyrinth':labyrinth})
# --- Textile Codec, Projective Alphabet ---
import zlib,hashlib,base64,random
def textile(items,spec,data):
    D={i['name']:i for i in items};card=D['archive-card.json']['json'];cal=D['codec-calibration.json']['json']
    tab=[None]*95
    for w in cal['witnesses']: tab[w['index']]=max(set(w['observations']),key=w['observations'].count)
    assert sorted(tab)==list(range(32,127))
    found={}
    for n,i in D.items():
        if not n.startswith('weaves'): continue
        b=base64.b64decode(i['base64']);crc=int.from_bytes(b[:4],'big');sz=int.from_bytes(b[4:6],'big');par=b[6]
        t=list(tab);L=[];ok=True
        for k in range(7,len(b)-1,2):
            c,ix=b[k],b[k+1]
            if c==0 or ix>=95: ok=False;break
            for _ in range(c):
                v=t.pop(ix);t.insert(0,v);L.append(v)
        if not ok or len(L)!=sz or (len(b)-7)%2: continue
        order=sorted(range(sz),key=lambda k:(L[k],k))
        for r in range(sz):
            out=[];j=r
            for _ in range(sz):
                j=order[j];out.append(L[j])
            out=bytes(out)
            if zlib.crc32(out)==crc and out[2:3]==b'|' and out[:2].isdigit():
                found[out]=par;break
    by={}
    for o,par in found.items(): by.setdefault(int(o[:2]),[]).append((o,par))
    n=card['parts'];sols=[]
    def back(i,seq,need):
        for o,par in by.get(i,[]):
            c=zlib.crc32(o)
            if (need is None and c!=card['terminal_crc32']) or (need is not None and c&255!=need): continue
            s=[o]+seq
            if i==min(by):
                for cand in (b''.join(x[3:] for x in s),b''.join(s)):
                    if hashlib.sha256(cand).hexdigest()==card['archive_sha256']: sols.append(b''.join(x[3:] for x in s).decode())
            else: back(i-1,s,par)
    back(max(by),[],None)
    assert sols,(sorted(by),{k:len(v) for k,v in by.items()})
    return sols[0]
def projective(items,spec,data):
    j=items[0]['json'];p=j['p'];P=j['probes'];rnd=random.Random(1)
    def eq(x,y):
        if x==p and y==p: return [0,0,1,0]
        if x==p: return [1,0,-y,0]
        if y==p: return [0,0,x,1]
        return [x,1,-x*y,-y]
    def f(m,x):
        a,b,c,d=m
        num,den=(a,c) if x==p else ((a*x+b)%p,(c*x+d)%p)
        return num*pow(den,-1,p)%p if den%p else p
    while True:
        ns=nullvec([eq(x,y) for x,y in rnd.sample(P,3)],p)
        if len(ns)!=1: continue
        m=ns[0]
        if (m[0]*m[3]-m[1]*m[2])%p and sum(f(m,x)!=y for x,y in P)<=9:
            a,b,c,d=m;inv=[d,-b%p,-c%p,a]
            return bytes(f(inv,y) for y in j['target']).decode()
SOLVERS.update({'Textile Codec':textile,'Projective Alphabet':projective})
# --- Serpentine Film, Black Pendulum: Phantom Clock ---
import hashlib,collections
def film(items,spec,data):
    j=items[0]['json'];w=j['width']
    rows={y:(px,m) for y,px,m in j['rows']}
    img=[]
    for y in range(len(rows)):
        px,m=rows[y]
        if y&1: px=px[::-1]
        img+=[v^(m^17) for v in px]
    s=''.join(j['alphabet'][img[i]] for i in j['indices'])
    if hashlib.sha256(s.encode()).hexdigest()!=j['answer_sha256']:
        # mask applied before the row reversal was undone / other order
        for alt in range(1,6):
            img=[]
            for y in range(len(rows)):
                px,m=rows[y];mm=m^17;p=list(px)
                if alt==1: p=[v^mm for v in p]; p=p[::-1] if y&1 else p
                elif alt==2: p=[v^mm^(i) for i,v in enumerate(p[::-1] if y&1 else p)]
                elif alt==3: p=[v^m for v in (p[::-1] if y&1 else p)]
                elif alt==4: p=[(v-mm)%32 for v in (p[::-1] if y&1 else p)]
                else: p=p[::-1] if y&1 else p; p=[v^((mm>>0)&31) for v in p]
                img+=p
            s=''.join(j['alphabet'][img[i]&31] for i in j['indices'])
            if hashlib.sha256(s.encode()).hexdigest()==j['answer_sha256']: break
    return s
def pendulum(items,spec,data):
    j=items[0]['json'];I=j['impulses'];N=len(I);R=j['readings'];sols=[]
    xb=j['initial_x_bounds'];vb=j['initial_v_bounds'];nb=len(R)-j['corrupt_count']
    for d in range(j['divisors'][0],j['divisors'][1]+1):
        for vf in range(j['final_velocity_bounds'][0],j['final_velocity_bounds'][1]+1):
            x,v=j['final_position'],vf;pos=[x]
            for t in range(N-1,-1,-1):
                x-=v;v=v-I[t]+x//d;pos.append(x)
            if not(xb[0]<=x<=xb[1] and vb[0]<=v<=vb[1]):continue
            pos=pos[::-1]
            for k in range(j['clock_shifts'][0],j['clock_shifts'][1]+1):
                if any(not 0<=r['tick']+k+1<=N for r in R):continue
                for g in j['gain_options']:
                    b,c=collections.Counter(r['sensor']-g*pos[r['tick']+k+1] for r in R).most_common(1)[0]
                    if c>=nb and j['bias_bounds'][0]<=b<=j['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r in R if r['sensor']!=g*pos[r['tick']+k+1]+b)
                        sols.append(f'{x},{v},{d},{vf},{k},{g},{b}|'+','.join(map(str,bad)))
    assert len(sols)==1,sols[:5]
    return sols[0]
SOLVERS.update({'Serpentine Film':film,'Black Pendulum: Phantom Clock':pendulum})
# --- Residue Chronicle, Factory Interlock ---
import itertools,hashlib,collections
def residue(items,spec,data):
    D={i['name']:i['json'] for i in items};cap=D['captures.json'];cal=D['channel-calibration.json']
    C={c['channel']:c for c in cal['channels']};res=[]
    for r in cap['records']:
        c=C[r['channel']];p=c['modulus'];T=c['test_vectors'];best=None
        for (x1,y1),(x2,y2) in itertools.combinations(T,2):
            if (x1-x2)%p==0: continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
            if g and sum((g*x+b)%p==y for x,y in T)>=len(T)-cal['faults_per_channel']: best=(g,b);break
        g,b=best;res.append((r['channel'],p,(r['captured']-b)*pow(g,-1,p)%p))
    for bad in itertools.combinations(range(len(res)),cap['faults']):
        x,M=0,1
        for i,(n,p,v) in enumerate(res):
            if i in bad: continue
            x+=M*((v-x)*pow(M,-1,p)%p);M*=p
            if x>=1<<cap['bit_limit']: break
        else:
            if hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']:
                return f'{x}|'+','.join(sorted(res[i][0] for i in bad if x%res[i][1]!=res[i][2]))
    raise Exception('no')
def jobshop(items,spec,data):
    j=items[0]['json'];J=j['jobs'];n=len(J);best=[10**9,None];memo={}
    def rec(idx,jr,mr,seq):
        cur=max(jr)
        lb=max(max(jr[i]+sum(d for _,d in J[i][idx[i]:]) for i in range(n)),
               max(mr[m]+sum(d for i in range(n) for mm,d in J[i][idx[i]:] if mm==m) for m in range(j['machines'])))
        if lb>=best[0]: return
        if len(seq)==sum(map(len,J)): best[:]=[cur,list(seq)];return
        k=(idx,jr,mr)
        if k in memo: return
        memo[k]=1
        for i in range(n):
            if idx[i]<len(J[i]):
                m,d=J[i][idx[i]];e=max(jr[i],mr[m])+d
                seq.append(i)
                rec(idx[:i]+(idx[i]+1,)+idx[i+1:],jr[:i]+(e,)+jr[i+1:],mr[:m]+(e,)+mr[m+1:],seq)
                seq.pop()
    rec((0,)*n,(0,)*n,(0,)*j['machines'],[])
    return f'{best[0]}|'+','.join(map(str,best[1]))
SOLVERS.update({'Residue Chronicle':residue,'Factory Interlock':jobshop})
# --- Feedback Alphabet, Single-Pass Itinerary ---
import collections,functools
def feedback(items,spec,data):
    j=items[0]['json'];p=251;P=j['probes']
    best=None
    for per in range(5,11):
        for a in range(p):
            cnt=[collections.Counter() for _ in range(per)]
            for m,c in P:
                for i in range(1,len(m)): cnt[i%per][(c[i]-m[i]-a*c[i-1])%p]+=1
            score=sum(sum(x.values())-x.most_common(1)[0][1] for x in cnt)
            if best is None or score<best[0]: best=(score,per,a,[x.most_common(1)[0][0] for x in cnt])
    score,per,a,k=best
    assert score<=3,score
    ivs=collections.Counter((c[0]-m[0]-k[0])*pow(a,-1,p)%p for m,c in P)
    iv=ivs.most_common(1)[0][0]
    key=next(x for x in j if x not in ('probes','answer_sha256','p'))
    T=j[key]
    if not isinstance(T[0],list): T=[T]
    out=[]
    for c in T:
        prev=iv
        for i,v in enumerate(c):
            out.append((v-k[i%per]-a*prev)%p);prev=v
    return bytes(out).rstrip(b'\0').decode()
def itinerary(items,spec,data):
    j=items[0]['json'];C=j['costs'];n=len(C)
    pre=next(v for k,v in j.items() if 'preced' in k)
    need=[0]*n
    for a,b in pre: need[b]|=1<<a
    full=(1<<n)-1
    @functools.lru_cache(None)
    def f(mask,last):
        if mask==full: return (0,()) if last==14 else (10**9,())
        best=(10**9,())
        for v in range(n):
            if not mask>>v&1 and C[last][v] is not None and need[v]&mask==need[v] and (v!=14 or mask|1<<v==full):
                c,t=f(mask|1<<v,v);r=(c+C[last][v],(v,)+t)
                if r<best: best=r
        return best
    c,t=f(1,0)
    return f'{c}|'+','.join(map(str,(0,)+t))
SOLVERS.update({'Feedback Alphabet':feedback,'Single-Pass Itinerary':itinerary})
# --- Clockwork Oracle: Scrambled Register Bus, Mixed Radix ---
def scrambled(items,spec,data):
    D={i['name']:i['json'] for i in items};cal=D['calibration.json'];pr=D['program.json']
    T=[(bytes.fromhex(t['before']),t['instructions'],bytes.fromhex(t['exported_after'])) for t in cal['compound_traces']]
    ops=sorted({i[0] for t in T for i in t[1]});assert len(ops)==7,ops
    found=solve_vm(T,ops);assert len(found)==1,len(found)
    M,c=found[0];assert all(len(x)==1 for x in c);perm=[min(x) for x in c]
    ex=next(v for k,v in pr.items() if 'export' in k or 'terminal' in k);ex=bytes.fromhex(ex)
    ins=next(v for k,v in pr.items() if isinstance(v,list) or ('program' in k or 'instr' in k))
    s=[0]*len(ex)
    for k,v in enumerate(ex): s[perm[k]]=v
    for o,a,b in ins[::-1]: vmstep(s,M[o],a,b,True)
    return bytes(s).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{M[o]}' for o in ops)
def mixed(items,spec,data):
    j=items[0]['json'];B=j['bases'];n=len(B)
    def dig(v):
        d=[]
        for b in B: d.append(v%b);v//=b
        return d
    perm=[]
    D=[(dig(v),e) for v,e in j['probes']]
    bad=next((j[k] for k in j if 'fault' in k or 'corrupt' in k),0)
    for k in range(n):
        sc=max((sum(d[i]==e[k] for d,e in D),i) for i in range(n))
        assert sc[0]>=len(D)-max(bad,len(D)//5),sc
        perm.append(sc[1])
    assert len(set(perm))==n
    t=other_key(j)
    def val(e):
        d=[0]*n
        for k in range(n):d[perm[k]]=e[k]
        v=0;m=1
        for x,b in zip(d,B): v+=x*m;m*=b
        return v
    if isinstance(t[0],list):
        assert len(t)==1;t=t[0]
    return str(val(t))
def other_key(j): return next(v for k,v in j.items() if k not in('bases','probes','answer_sha256'))
SOLVERS.update({'Clockwork Oracle: Scrambled Register Bus':scrambled,'Mixed Radix':mixed})
# --- Erased Stripes, Weighted Syntax ---
import base64,hashlib,zlib
def stripes(items,spec,data):
    D={i['name']:i for i in items};card=D['card.json']['json'];n=card['data_lanes'];bs=card['block_bytes'];S={}
    for k,i in D.items():
        if k.startswith('shards'):
            b=base64.b64decode(i['base64'])
            if zlib.crc32(b[:-4]).to_bytes(4,'big')!=b[-4:]: continue
            S.setdefault(int.from_bytes(b[:2],'big'),{})[b[2]]=b[3:-4]
    out=b''
    for s in sorted(S):
        L=S[s]
        miss=[l for l in range(n) if l not in L]
        if miss:
            assert len(miss)==1
            x=bytearray(bs)
            for v in L.values(): x=bytearray(a^b for a,b in zip(x,v))
            L[miss[0]]=bytes(x)
        out+=b''.join(L[l] for l in range(n))
    for o in (out[:card['size']],out.rstrip(b'\0')):
        if hashlib.sha256(o).hexdigest()==card['archive_sha256']: return o[256:304].decode()
    raise Exception('sha')
def parse(items,spec,data):
    j=items[0]['json'];T=j['terminals'];n=len(T);N=j['symbols'];best={}
    for i,t in enumerate(T):
        for A in N: best[i,i+1,A]=(j['leaf_costs'][A][t],f'{A}({t})')
    for l in range(2,n+1):
        for i in range(n-l+1):
            for m in range(i+1,i+l):
                for P,L,R,c in j['rules']:
                    a=best.get((i,m,L));b=best.get((m,i+l,R))
                    if a and b:
                        v=(a[0]+b[0]+c,f'{P}({a[1]},{b[1]})')
                        if (i,i+l,P) not in best or v<best[i,i+l,P]: best[i,i+l,P]=v
    c,s=best[0,n,j['root']]
    return f'{c}|{s}'
SOLVERS.update({'Erased Stripes':stripes,'Weighted Syntax':parse})
# --- Lane Permutation, Archive of Echoes: Broken Directory ---
import base64,hashlib,zlib,struct
def lanes(items,spec,data):
    D={i['name']:i for i in items};j=D['card.json']['json'];w=j['width']
    C=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in j['calibration']]
    cols=[base64.b64decode(D[f'lanes/{k}.bin']['base64']) for k in range(w)]
    out=[bytearray(len(cols[0])) for _ in range(w)]
    srcs=[]
    for k in range(w):
        sc,s,m=max((sum(o[s]^m==e[k] for o,e in C),s,m) for s in range(w) for m in range(256))
        assert sc>=len(C)-j['faults'];srcs.append(s)
        out[s]=bytes(c^m for c in cols[k])
    assert len(set(srcs))==w
    b=bytes(out[s][i] for i in range(len(cols[0])) for s in range(w))[:j['size']]
    assert hashlib.sha256(b).hexdigest()==j['archive_sha256']
    return b[256:304].decode()
def echoes(items,spec,data):
    D={i['name']:i for i in items};card=D['directory-card.json']['json'];found={}
    for k,i in D.items():
        if not k.startswith('frag'): continue
        b=base64.b64decode(i['base64'])
        for rev in 'AB':
            if rev=='A': par,o,n,crc=struct.unpack('<BBHI',b[:8])
            else: crc,o,par,n=struct.unpack('>IBBH',b[:8])
            pl=b[8:]
            if n!=len(pl) or n%2: continue
            wh=(par^(o*29))&255;pl=bytes(c^wh for c in pl)
            out=bytearray();ok=True
            for q in range(0,n,2):
                c,v=(pl[q],pl[q+1]) if rev=='A' else (pl[q+1],pl[q])
                if not c: ok=False;break
                out+=bytes([v])*c
            if not ok: continue
            prev=0
            for q in range(len(out)):
                prev^=out[q];out[q]=prev
            if zlib.crc32(out)==crc: found[o,par,bytes(out)]=crc
    N=card['blocks'];sols=[]
    def back(pos,seq,need):
        for (o,par,pl),crc in found.items():
            if o!=pos%8: continue
            if (need is None and crc!=card['terminal_crc32']) or (need is not None and crc&255!=need): continue
            s=[pl]+seq
            if pos==0:
                if par==0:
                    b=b''.join(s)
                    if hashlib.sha256(b).hexdigest()==card['archive_sha256']: sols.append(b.decode())
            else: back(pos-1,s,par)
    back(N-1,[],None)
    assert sols,len(found)
    return sols[0]
SOLVERS.update({'Lane Permutation':lanes,'Archive of Echoes: Broken Directory':echoes})
# --- Serial Operators, Adjacent Powers ---
import itertools,collections
def serial(items,spec,data):
    j=items[0]['json'];p=j['p'];G=collections.defaultdict(list)
    for l,x,y in j['probes']: G[l].append((x,y))
    F={}
    for l,P in G.items():
        best=(0,0)
        for (x1,y1),(x2,y2) in itertools.combinations(P,2):
            if x1==x2: continue
            a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p
            c=sum((a*x+b)%p==y for x,y in P)
            if c>best[0]: best=(c,(a,b))
            if c>len(P)//2+1: break
        F[l]=best[1]
    seqk=next(k for k,v in j.items() if ('seq' in k or 'oper' in k or 'program' in k or 'word' in k) and k!='probes')
    out=next(v for k,v in j.items() if k not in ('p','probes','answer_sha256',seqk))
    if isinstance(out,list): out=out[0]
    x=out
    for l in list(j[seqk])[::-1]:
        a,b=F[l];x=(x-b)*pow(a,-1,p)%p
    return str(x)
def adjacent(items,spec,data):
    j=items[0]['json'];inv={c:b for a,b,c in j['probes']}
    return ','.join(str(inv[t]) for t in j['target'])
SOLVERS.update({'Serial Operators':serial,'Adjacent Powers':adjacent})
# --- Broken Telegraph: Lost Codebook, Nonlinear Parity ---
import itertools,zlib
def telegraph(items,spec,data):
    j=items[0]['json'];base=j['partial_lengths'];miss=sorted(k for k,v in base.items() if v is None)
    bits=list(map(int,j['transmitted_bits']));N=len(bits);L=j['lanes']
    order=[i for l in range(L) for i in range(l,N,L)]
    crc=next(v for k,v in j.items() if 'crc' in k.lower());crc=int(crc,16) if isinstance(crc,str) else crc
    W=j['burst_windows'];n=j['plaintext_length'];sols=set()
    books=[]
    for pm in set(itertools.permutations(j['erased_length_multiset'])):
        ln=dict(base);ln.update(zip(miss,pm))
        if sum(2**-v for v in ln.values())>1: continue
        code=0;prev=0;tab={}
        for c,l in sorted(ln.items(),key=lambda t:(t[1],t[0])):
            code<<=l-prev;tab[l,code]=c;code+=1;prev=l
        books.append((pm,tab,max(ln.values())))
    bursts=[[(s,l) for l in j['burst_lengths'] for s in range(a,b-l+1)] for a,b in W]
    for combo in itertools.product(*bursts):
        t=bits[:]
        for s,l in combo:
            for i in range(s,s+l): t[i]^=1
        raw=[0]*N
        for i,o in enumerate(order): raw[o]=t[i]
        for pm,tab,mx in books:
            out=[];c=0;l=0
            for b in raw:
                c=c*2+b;l+=1
                ch=tab.get((l,c))
                if ch: out.append(ch);c=0;l=0
                elif l>mx: break
                if len(out)>n: break
            if l==0 and len(out)==n:
                m=''.join(out)
                if zlib.crc32(m.encode())==crc:
                    sols.add(m+'|'+','.join(f'{s}:{q}' for s,q in combo)+'|'+','.join(f'{k}:{v}' for k,v in zip(miss,pm)))
    assert len(sols)==1,sols
    return sols.pop()
def parity(items,spec,data):
    j=items[0]['json'];mon=[0]+[1<<i for i in range(8)]+[1<<a|1<<b for a,b in itertools.combinations(range(8),2)]
    feat=lambda x:sum(1<<k for k,m in enumerate(mon) if x&m==m)
    coef=[]
    for bit in range(8):
        c,bad=gf2_robust([(feat(x),(y>>bit)&1) for x,y in j['examples']],len(mon),seed=bit)
        coef.append(c)
    perm=[sum((bin(feat(x)&coef[b]).count('1')&1)<<b for b in range(8)) for x in range(256)]
    assert len(set(perm))==256
    inv={v:k for k,v in enumerate(perm)}
    t=next(v for k,v in j.items() if k not in('width','algebraic_degree_bound','examples','answer_sha256'))
    t=bytes.fromhex(t) if isinstance(t,str) else t
    return bytes(inv[v] for v in t).rstrip(b'\0').decode()+'|'+bytes(perm).hex()
SOLVERS.update({'Broken Telegraph: Lost Codebook':telegraph,'Nonlinear Parity':parity})
# --- Polyform Foundry, Integer Lifts ---
def foundry(items,spec,data):
    j=items[0]['json'];W,H=j['width'],j['height'];holes={tuple(h) for h in j['holes']}
    cells={(x,y) for x in range(W) for y in range(H)}-holes
    anch={k:tuple(v) for k,v in j['anchors'].items()};place={}
    for n,sh in j['pieces'].items():
        vs=set()
        for t in range(8):
            q=[]
            for x,y in sh:
                if t&1:x=-x
                if t&2:y=-y
                if t&4:x,y=y,x
                q.append((x,y))
            mx=min(x for x,y in q);my=min(y for x,y in q)
            vs.add(frozenset((x-mx,y-my) for x,y in q))
        place[n]=[]
        for v in vs:
            for dx in range(W):
                for dy in range(H):
                    c=frozenset((x+dx,y+dy) for x,y in v)
                    others={a for k,a in anch.items() if k!=n}
                    if c<=cells and anch[n] in c and not c&others: place[n].append(c)
    sols=[]
    def rec(free,left,sol):
        if len(sols)>1: return
        if not left:
            if not free: sols.append(dict(sol))
            return
        opts=None
        av={n:[c for c in place[n] if c<=free] for n in left}
        for n in left:
            if opts is None or len(av[n])<len(opts): opts=[(n,c) for c in av[n]]
        for cell in free:
            o=[(n,c) for n in left for c in av[n] if cell in c]
            if len(o)<len(opts): opts=o
            if not o: return
        for n,c in opts:
            sol[n]=c;rec(free-c,left-{n},sol);del sol[n]
    rec(frozenset(cells),frozenset(place),{})
    assert len(sols)==1,len(sols)
    s=sols[0]
    return '|'.join(n+':'+','.join(f'{x}.{y}' for x,y in sorted(s[n],key=lambda c:(c[1],c[0]))) for n in sorted(s))
def lifts(items,spec,data):
    j=items[0]['json'];v=list(map(int,j['terminal']))
    for i,k,c in j['operations'][::-1]: assert i!=k; v[i]-=c*v[k]**2
    return ','.join(map(str,v))
SOLVERS.update({'Polyform Foundry':foundry,'Integer Lifts':lifts})
# --- Transposed Bitplanes, Root Register ---
import base64,hashlib,struct
def bitplanes(items,spec,data):
    D={i['name']:i for i in items};j=D['card.json']['json'];S=j['samples']
    src=[];
    for e in range(8):
        sc,s,m=max((sum(((a>>s)&1)^m==((b>>e)&1) for a,b in S),s,m) for s in range(8) for m in (0,1))
        src.append((s,m))
    assert len({s for s,m in src})==8
    out=None
    for e,(s,m) in enumerate(src):
        b=base64.b64decode(D[f'planes/{e}.rle']['base64']);bits=[]
        for q in range(0,len(b),5):
            v,c=struct.unpack('<BI',b[q:q+5]);bits+=[v]*c
        if out is None: out=[0]*len(bits)
        for i,v in enumerate(bits[:len(out)]): out[i]|=(v^m)<<s
    o=bytes(out[:j['size']])
    assert hashlib.sha256(o).hexdigest()==j['archive_sha256'],(len(out),j['size'])
    return o[256:304].decode()
def roots(items,spec,data):
    j=items[0]['json'];p=j['p'];c=j['coefficients'][::-1];r=[]
    for x in range(p):
        v=0
        for a in c: v=(v*x+a)%p
        if not v: r.append(x)
    return ','.join(map(str,r))
SOLVERS.update({'Transposed Bitplanes':bitplanes,'Root Register':roots})
# --- Calibration Film, Blackout Timetable ---
import base64,hashlib,heapq
def filmcal(items,spec,data):
    D={i['name']:i for i in items};j=D['card.json']['json'];b=base64.b64decode(D['film.ppm']['base64'])
    parts=b.split(b'\n',3);assert parts[0]==b'P6'
    w,h=map(int,parts[1].split());px=parts[3]
    proto={s:c['nibble'] for c in j['calibration'] for s in c['samples']}
    sym=[]
    for y in range(h):
        row=[min(proto.items(),key=lambda t:abs(t[0]-px[(y*w+x)*3]))[1] for x in range(w)]
        s=j['row_left_shifts'][y]%w
        row=row[-s:]+row[:-s] if s else row
        sym+=row
    o=bytes(sym[i]*16+sym[i+1] for i in range(0,len(sym)-1,2))[:j['size']]
    assert hashlib.sha256(o).hexdigest()==j['archive_sha256']
    return o[256:304].decode()
def timetable(items,spec,data):
    D={i['name']:i['json'] for i in items};g=D['gate-experiments.json'];n=D['network.json']
    lo,hi=g['period_range'];G={}
    for gt in g['gates']:
        f=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p) if sum(int((t-a)%p<s)!=o for t,o in gt['observations'])==gt['faults']]
        assert len(f)==1,(gt['gate'],f);G[gt['gate']]=f[0]
    nodes=n['nodes'];start,end=nodes[0],nodes[-1];c0,c1=n['checkpoints'];adj={}
    for e in n['edges']: adj.setdefault(e[1],[]).append(e)
    q=[(0,0,(start,),'',start,0,0,None,0,0,0)];done={}
    while q:
        cost,t,path,vid,u,cp,cols,last,_,en,rk=heapq.heappop(q)
        if u==end and cp==3 and cols==15 and vid: 
            return ';'.join(f'{k}:{p},{a},{s}' for k,(p,a,s) in sorted(G.items()))+'|'+'>'.join(path)+f'|{vid}|{cost}|{t}'
        key=(u,cp,cols,last,bool(vid));L=done.setdefault(key,[])
        if any(a<=t and b<=en and c<=rk and (d<cost or (pa,va)<=(path,vid)) for a,b,c,d,pa,va in L): continue
        L.append((t,en,rk,cost,path,vid))
        for eid,o,v,toll,dur,e,r,col,gate in adj.get(u,[]):
            p,a,s=G[gate];d=t
            while (d-a)%p>=s: d+=1
            nt=d+dur;ne=en+e;nr=rk+r
            if nt>n['deadline'] or ne>n['energy'] or nr>n['risk']: continue
            nc=cp|(v==c0)|((v==c1)<<1)
            fee=n['change_fee'] if last is not None and col!=last else 0
            opts=[(toll,vid)]
            if cp&1 and not vid and col==n['permit_color']: opts.append((max(0,toll-n['permit_discount']),eid))
            for tl,nv in opts:
                heapq.heappush(q,(cost+tl+fee,nt,path+(v,),nv,v,nc,cols|1<<col,col,0,ne,nr))
    raise Exception('noroute')
SOLVERS.update({'Calibration Film':filmcal,'Blackout Timetable':timetable})
# --- Parity Cathedral: Twin Choirs, Scarred Inscription ---
import random,zlib
def choirs(items,spec,data):
    j=items[0]['json'];p=j['modulus'];d=j['degree_each']
    R=[(r['x'],r['unordered_pair']) for r in j['rows'] if r['unordered_pair']]
    S=ransac_poly([(x,(a+b)%p) for x,(a,b) in R],p,d+1,j['bad_pairs'])
    good=[(x,a,b) for x,(a,b) in R if peval(S,x,p)==(a+b)%p];bad=sorted(x for x,(a,b) in R if peval(S,x,p)!=(a+b)%p)
    P=solve([[pow(x,i,p) for i in range(2*d+1)] for x,a,b in good],[a*b%p for x,a,b in good],p);assert P
    D=[0]*(2*d+1)
    for i,a in enumerate(S):
        for k,b in enumerate(S): D[i+k]+=a*b
    D=[(u-4*v)%p for u,v in zip(D,P)]
    lead=next(r for r in range(p) if r*r%p==D[2*d])
    h=[0]*(d+1);h[d]=lead
    for k in range(d-1,-1,-1):
        rest=sum(h[i]*h[d+k-i] for i in range(k+1,d))%p
        h[k]=(D[d+k]-rest)*pow(2*lead,-1,p)%p
    half=(p+1)//2
    f=[(s+x)*half%p for s,x in zip(S,h)];g=[(s-x)*half%p for s,x in zip(S,h)]
    assert all({peval(f,x,p),peval(g,x,p)}=={a,b} for x,a,b in good)
    a,b=sorted([f,g])
    return '|'.join(','.join(map(str,v)) for v in (a,b,bad))
def ed(a,b):
    prev=list(range(len(b)+1))
    for i,c in enumerate(a,1):
        cur=[i]
        for k,e in enumerate(b,1): cur.append(min(cur[-1]+1,prev[k]+1,prev[k-1]+(c!=e)))
        prev=cur
    return prev[-1]
def scar(items,spec,data):
    j=items[0]['json'];A=j['alphabet'];n=j['original_length'];out=[]
    for r in sorted(j['records'],key=lambda r:r['index']):
        C=r['copies'];found=set()
        for c in sorted(C,key=lambda c:len(c)<n):
            if len(c)>n: base={c[:i]+c[i+1:] for i in range(len(c))}
            else: base={c[:i]+a+c[i:] for i in range(len(c)+1) for a in A}
            for s in base:
                for i in range(n):
                    for a in A:
                        t=s[:i]+a+s[i+1:]
                        if zlib.crc32(t.encode())==r['crc32'] and all(ed(t,x)<=2 for x in C): found.add(t)
            if found: break
        assert len(found)==1,found
        out.append(found.pop())
    return ''.join(out)
SOLVERS.update({'Parity Cathedral: Twin Choirs':choirs,'Scarred Inscription':scar})
# --- Frozen Recurrence, Cipher Cages ---
import random
def frozen(items,spec,data):
    j=items[0]['json'];p=j['modulus'];n=j['order'];T=j['traces'];rnd=random.Random(1)
    while True:
        S=rnd.sample(T,n)
        c=solve([t[n-1::-1] for t in S],[t[n] for t in S],p)
        if not c: continue
        ok=0
        for t in T[:40]:
            s=t[:n]
            for k in range(n,len(t)): s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
            ok+=sum(a!=b for a,b in zip(s,t))==1
        if ok>=38: break
    s=list(j['terminal_seed'])
    for _ in range(j['forecast_count']): s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
    return ','.join(map(str,c))+'|'+','.join(map(str,s[n:]))
def cages(items,spec,data):
    j=items[0]['json'];N=j['size'];g=[0]*(N*N);dom=[set(range(1,N+1)) for _ in g]
    units=[set(range(r*N,r*N+N)) for r in range(N)]+[set(range(c,N*N,N)) for c in range(N)]
    peers=[set().union(*[u for u in units if i in u])-{i} for i in range(N*N)]
    cg={c:k for k in j['cages'] for c in k['cells']}
    sols=[]
    def cand(i):
        used={g[p] for p in peers[i]};k=cg.get(i);out=[]
        for v in range(1,N+1):
            if v in used: continue
            if k:
                rem=k['sum']-sum(g[c] for c in k['cells'])-v;e=sum(not g[c] for c in k['cells'])-1
                if not(e<=rem<=e*N) or (e==0 and rem): continue
            out.append(v)
        return out
    def rec():
        if len(sols)>1: return
        best=None
        for i in range(N*N):
            if not g[i]:
                c=cand(i)
                if best is None or len(c)<len(best[1]):
                    best=(i,c)
                    if len(c)<2: break
        if best is None: sols.append(''.join(map(str,g)));return
        i,c=best
        for v in c:
            g[i]=v;rec();g[i]=0
    for i,v in j['givens']: g[i]=v
    rec();assert len(sols)==1,len(sols)
    return sols[0]
SOLVERS.update({'Frozen Recurrence':frozen,'Cipher Cages':cages})
# --- Two Half-Rounds, Phase Mesh ---
import collections
def halves(items,spec,data):
    j=items[0]['json'];F=collections.defaultdict(collections.Counter);G=collections.defaultdict(collections.Counter)
    for x,y in j['probes']:
        L,R=x>>4,x&15;L2,R2=y>>4,y&15;F[R][L^L2]+=1;G[L2][R^R2]+=1
    f={k:v.most_common(1)[0][0] for k,v in F.items()};g={k:v.most_common(1)[0][0] for k,v in G.items()}
    t=next(v for k,v in j.items() if k not in('probes','answer_sha256'))
    t=bytes.fromhex(t) if isinstance(t,str) else t
    out=[]
    for y in t:
        L2,R2=y>>4,y&15;R=R2^g[L2];out.append((L2^f[R])<<4|R)
    return bytes(out).rstrip(b'\0').decode()
def mesh(items,spec,data):
    j=items[0]['json'];p=j['modulus'];N=j['nodes'];a,av=j['anchor'];R=j['readings']
    D={}
    for r in R: D[r['a'],r['b']]=r['delta']%p;D[r['b'],r['a']]=-r['delta']%p
    ph={a:av}
    for n in N:
        if n!=a:
            c=collections.Counter((av+D[a,k]+D[k,n])%p for k in N if k not in(a,n));ph[n]=c.most_common(1)[0][0]
    for _ in range(20):
        for n in N:
            if n!=a: ph[n]=collections.Counter((ph[k]+D[k,n])%p for k in N if k!=n).most_common(1)[0][0]
    bad=sorted(r['id'] for r in R if (ph[r['b']]-ph[r['a']]-r['delta'])%p)
    assert len(bad)<len(R)*.45,len(bad)
    return ','.join(str(ph[n]) for n in N)+'|'+','.join(bad)
SOLVERS.update({'Two Half-Rounds':halves,'Phase Mesh':mesh})
# --- Matching Vault, Trellis Echo ---
import collections,zlib
def matching(items,spec,data):
    D={i['name']:i['json'] for i in items};L=D['left-register.json']['records'];rj=D['right-register.json'];R=rj['records'];C=rj['calibration']
    T=[]
    for k in range(5):
        sc,i,s,o=max((c,i,s,o) for i in range(5) for s in (1,-1) for o,c in collections.Counter(b[k]-s*a[i] for a,b in C).most_common(1))
        assert sc>=len(C)-2*rj['calibration_faults'];T.append((i,s,o))
    assert len({t[0] for t in T})==5
    cand={l['id']:[r['id'] for r in R if sum(s*l['signature'][i]+o==r['signature'][k] for k,(i,s,o) in enumerate(T))>=4] for l in L}
    assert all(len(v)==1 for v in cand.values()) and len({v[0] for v in cand.values()})==len(L)
    return ','.join(f'{k}:{v[0]}' for k,v in sorted(cand.items()))
def trellis(items,spec,data):
    D={i['name']:i['json'] for i in items};T=D['known-experiments.json']['training'];cap=D['capture.json']
    par=lambda v:bin(v).count('1')&1
    seqs=[]
    for t in T:
        h=0
        for n,b in enumerate(t['input']):
            x=(h<<1)|int(b);seqs.append((x,t['output'][3*n:3*n+3]));h=x&15
    masks=[];pols=[]
    for c in range(3):
        sc,m,q=max((sum(par(x&m)^q==int(o[c]) for x,o in seqs),m,q) for m in range(1,32) for q in (0,1))
        masks.append(m);pols.append(q)
    enc=[int(c) for c in cap['encoded']];n=len(enc)//3
    INF=10**9;cost=[0]+[INF]*15;back=[]
    for t in range(n):
        nc=[INF]*16;bp=[None]*16
        for h in range(16):
            if cost[h]>=INF: continue
            for b in ((0,) if t>=n-cap['tail_bits'] else (0,1)):
                x=(h<<1)|b;v=cost[h]+sum((par(x&masks[c])^pols[c])!=enc[3*t+c] for c in range(3));s=x&15
                if v<nc[s]: nc[s]=v;bp[s]=(h,b)
        cost=nc;back.append(bp)
    s=0;bits=[]
    for bp in back[::-1]:
        s,b=bp[s];bits.append(b)
    bits=bits[::-1][:-cap['tail_bits']]
    by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
    assert zlib.crc32(by[:-4]).to_bytes(4,'big')==by[-4:],by
    return by[:-4].decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pols))
SOLVERS.update({'Matching Vault':matching,'Trellis Echo':trellis})
# --- Projection Calc, State Echo ---
import collections,zlib,hashlib
def projection(items,spec,data):
    from ortools.sat.python import cp_model
    j=items[0]['json'];w,h=j['width'],j['height'];M=j['measurements'];k=j['faults']
    def solve(forbid=None):
        m=cp_model.CpModel();g=[m.NewIntVar(0,j['max_cell'],f'g{i}') for i in range(w*h)]
        for r in range(h): m.Add(sum(g[r*w:(r+1)*w])==j['row_totals'][r])
        for c in range(w): m.Add(sum(g[c::w])==j['column_totals'][c])
        ok=[]
        for q in M:
            b=m.NewBoolVar(q['id']);m.Add(sum(a*v for a,v in zip(q['mask'],g))==q['reading']).OnlyEnforceIf(b);ok.append(b)
        m.Add(sum(ok)>=len(M)-k)
        if forbid:
            ds=[]
            for i,v in enumerate(forbid):
                d=m.NewBoolVar(f'd{i}');m.Add(g[i]!=v).OnlyEnforceIf(d);ds.append(d)
            m.AddBoolOr(ds)
        s=cp_model.CpSolver();s.parameters.max_time_in_seconds=120
        r=s.Solve(m)
        if r in(cp_model.OPTIMAL,cp_model.FEASIBLE): return [s.Value(v) for v in g]
        assert r==cp_model.INFEASIBLE,'timeout'
    x=solve();assert x
    if solve(x): print('WARNING not unique')
    bad=sorted(q['id'] for q in M if sum(a*v for a,v in zip(q['mask'],x))!=q['reading'])
    return ''.join(map(str,x))+'|'+','.join(bad)
def echo(items,spec,data):
    D={i['name']:i['json'] for i in items};C=D['compound-traces.json'];R=D['recording.json']
    S=C['states'];A=C['input_symbols'];T=C['traces'];out={}
    for t in T:
        k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
    assert len(out)==len(S)*len(A)
    by=collections.defaultdict(list)
    for t in T: by[t['start'],t['inputs'][0]].append(t)
    nx={k:{s for s in S if sum(out[s,t['inputs'][1]]==t['outputs'][1] for t in v)==max(sum(out[u,t['inputs'][1]]==t['outputs'][1] for t in v) for u in S)} for k,v in by.items()}
    # prune with trusted end states / later emissions
    def ends(s,inp):
        cur={s}
        for c in inp: cur=set().union(*[nx[x,c] for x in cur])
        return cur
    changed=True
    while changed:
        changed=False
        for t in T:
            path=[{t['start']}]
            for c in t['inputs']: path.append(set().union(*[nx[x,c] for x in path[-1]]))
            path[-1]&={t['end']}
            for i in range(len(t['inputs'])-1,-1,-1):
                c=t['inputs'][i];path[i]={x for x in path[i] if nx[x,c]&path[i+1]}
            for i,c in enumerate(t['inputs']):
                if len(path[i])==1:
                    x=next(iter(path[i]));new=nx[x,c]&path[i+1]
                    if new and new!=nx[x,c]: nx[x,c]=new;changed=True
    assert all(len(v)==1 for v in nx.values()),{k:v for k,v in nx.items() if len(v)!=1}
    nx={k:next(iter(v)) for k,v in nx.items()}
    s=R['initial'];res=''
    for o in R['encoded']:
        c=[a for a in A if out[s,a]==o];assert len(c)==1;res+=c[0];s=nx[s,c[0]]
    assert s==R['terminal']
    assert zlib.crc32(res.encode())==int(R['crc32']),'crc'
    tab='\n'.join(f'{s},{a},{out[s,a]},{nx[s,a]}' for s in sorted(S) for a in A)
    return res+'|'+hashlib.sha256(tab.encode()).hexdigest()
SOLVERS.update({'Projection Calc':projection,'State Echo':echo})
# --- Threefold Budget, Ghost Instrument: Coupled Sensors ---
import collections,random,itertools
def budget(items,spec,data):
    from ortools.sat.python import cp_model
    j=items[0]['json'];I=sorted(j['items'],key=lambda x:x['id'])
    B=next(v for k,v in j.items() if 'budget' in k or 'limit' in k or 'capac' in k)
    def solve(fix):
        m=cp_model.CpModel();x=[m.NewBoolVar(str(i)) for i in range(len(I))]
        for d in range(3): m.Add(sum(it['costs'][d]*v for it,v in zip(I,x))<=B[d])
        for i,v in fix.items(): m.Add(x[i]==v)
        m.Maximize(sum(it['value']*v for it,v in zip(I,x)))
        s=cp_model.CpSolver();r=s.Solve(m)
        if r==cp_model.INFEASIBLE: return -1
        assert r==cp_model.OPTIMAL;return int(s.ObjectiveValue())
    best=solve({});fix={}
    for i in range(len(I)):
        fix[i]=1
        if solve(fix)!=best: fix[i]=0
    return f'{best}|'+','.join(I[i]['id'] for i in range(len(I)) if fix[i])
def coupled(items,spec,data):
    D={i['name']:i['json'] for i in items};C=D['calibration.json'];A=D['instrument-a.json'];Bj=D['instrument-b.json']
    perm=[]
    for k in range(8):
        sc,c=max((sum(r['sensor_b'][k]==r['canonical'][c] for r in C['feature_pairs']),c) for c in range(8));assert sc>=len(C['feature_pairs'])-C['feature_pair_faults'];perm.append(c)
    assert len(set(perm))==8
    q=C['quantum'];G=[(g,b) for g in C['gain_options'] for b in range(C['bias_bounds'][0],C['bias_bounds'][1]+1) if sum((g*r['level']+b)//q*q!=r['reading'] for r in C['gain_calibration'])<=C['gain_faults']]
    BR=[]
    for r in Bj['rows']:
        x=[0]*8
        for k in range(8): x[perm[k]]=r['features'][k]
        BR.append((r['id'],x,r['reading']))
    AR=[(r['id'],r['features'],r['reading']) for r in A['rows']]
    p=2147483647;rnd=random.Random(1);seen=set();sols=set()
    cen=lambda v:v if v<p//2 else v-p
    ev=lambda m,x:m[0]+sum(a*b for a,b in zip(m[1:],x))
    for _ in range(60000):
        S=rnd.sample(AR,9)
        s=solve([[1]+x for i,x,y in S],[y for i,x,y in S],p)
        if not s: continue
        m=tuple(cen(v) for v in s)
        if m in seen or max(map(abs,m))>27: continue
        seen.add(m)
        ra=[i for i,x,y in AR if ev(m,x)!=y]
        if len(ra)!=A['bad_count']: continue
        for g,b in G:
            rb=[i for i,x,y in BR if (g*ev(m,x)+b)//q*q!=y]
            if len(rb)==Bj['bad_count']: sols.add(','.join(map(str,m))+'|'+','.join(map(str,perm))+f'|{g},{b}|'+','.join(sorted(ra+rb)))
    assert len(sols)==1,(len(sols),G,len(seen))
    return sols.pop()
SOLVERS.update({'Threefold Budget':budget,'Ghost Instrument: Coupled Sensors':coupled})
# --- State Bus, Unglossed Register ---
import zlib
def statebus(items,spec,data):
    j=items[0]['json'];T={(s,o):(i,n) for s,i,o,n in j['probes']};s=0;out=''
    for o in j['target']:
        i,s=T[s,o];out+=str(i)
    return out
def unglossed(items,spec,data):
    D={i['name']:i['json'] for i in items};C=D['compound-lexicon.json'];R=D['long-inscription.json']
    lo,hi=C['minimum_lexeme_length'],C['maximum_lexeme_length'];ex=[(e['gloss'],e['encoded']) for e in C['examples']]
    sols=[]
    def fits(g,e,lex):
        out=[]
        def rec(k,pos,new):
            if len(out)>40: return
            if k==len(g):
                if pos==len(e): out.append(dict(new))
                return
            s=g[k];cur=lex.get(s) or new.get(s)
            if cur:
                if e.startswith(cur,pos): rec(k+1,pos+len(cur),new)
                return
            for l in range(lo,hi+1):
                w=e[pos:pos+l]
                if len(w)<l: break
                if any(w.startswith(v) or v.startswith(w) for v in list(lex.values())+list(new.values())): continue
                new[s]=w;rec(k+1,pos+l,new);del new[s]
        rec(0,0,{})
        return out
    def rec(lex,left):
        if len(sols)>1: return
        best=None
        for q in left:
            f=fits(*q,lex)
            if not f: return
            if best is None or len(f)<len(best[1]): best=(q,f)
            if len(f)==1: break
        if best is None: sols.append(dict(lex));return
        q,f=best
        rest=[x for x in left if x!=q]
        for new in f:
            lex.update(new);rec(lex,rest)
            for k in new: del lex[k]
    rec({},ex)
    assert len(sols)==1,len(sols)
    lex=sols[0];inv={v:k for k,v in lex.items()};e=R['encoded'];msg='';p=0
    while p<len(e):
        w=next(e[p:p+l] for l in range(lo,hi+1) if e[p:p+l] in inv);msg+=inv[w];p+=len(w)
    assert len(msg)==int(R['symbol_count']) and zlib.crc32(msg.encode())==int(R['crc32'])
    return msg+'|'+','.join(lex[s] for s in C['symbols'])
SOLVERS.update({'State Bus':statebus,'Unglossed Register':unglossed})
# --- Overlapping Export, Unwritten Parities ---
import zlib
def overlap(items,spec,data):
    j=items[0]['json'];S={}
    for start,rot,f in j['records']:
        r=rot%16;o=f[-r:]+f[:-r] if r else f
        for i,v in enumerate(o): assert S.setdefault((start+i)%101,v)==v
    t=next(v for k,v in j.items() if k not in('records','answer_sha256'))
    return ','.join(str(S[i%101]) for i in t)
def parities(items,spec,data):
    j=items[0]['json'];n=j['width']**2
    eqs=[(1<<int(k),v) for k,v in j['known'].items()]
    for q in j['parities']:
        m=0
        for c in q['cells']: m^=1<<c
        eqs.append((m,q['parity']))
    x=gsolve(eqs,n);assert x is not None
    s=''.join(str(x>>i&1) for i in range(n))
    crc=j['checksum']
    assert zlib.crc32(s.encode())==int(crc)
    return s
SOLVERS.update({'Overlapping Export':overlap,'Unwritten Parities':parities})
# --- Coupled Placement, Differential Stream ---
import zlib,hashlib,base64,struct
def placement(items,spec,data):
    j=items[0]['json'];P=j['placement'];D=j['distance'];n=len(P)
    W=next(v for k,v in j.items() if k not in('sites','distance','placement','answer_sha256') and isinstance(v,list))
    order=sorted(range(n),key=lambda i:-sum(W[i]))
    mp=min(P[i][s] for i in range(n) for s in range(n) if P[i][s] is not None)
    best=[10**12,None,0];pos={}
    def rec(k,cost):
        if k==n:
            r=[pos[i] for i in range(n)]
            if cost<best[0]: best[:]=[cost,r,1]
            elif cost==best[0]: best[2]+=1
            return
        used=set(pos.values());lb=0
        for i in order[k:]:
            m=min((P[i][s]+sum(W[i][a]*D[s][b] for a,b in pos.items()) for s in range(n) if s not in used and P[i][s] is not None),default=None)
            if m is None: return
            lb+=m
        if cost+lb>best[0]: return
        i=order[k]
        opts=sorted((P[i][s]+sum(W[i][a]*D[s][b] for a,b in pos.items()),s) for s in range(n) if s not in used and P[i][s] is not None)
        for c,s in opts:
            pos[i]=s;rec(k+1,cost+c);del pos[i]
    assert all(w>=0 for r in W for w in r)
    rec(0,0);assert best[2]==1,best
    return ','.join(map(str,best[1]))+f'|{best[0]}'
def differential(items,spec,data):
    D={i['name']:i for i in items};card=D['card.json']['json'];F={}
    for k,i in D.items():
        if not k.startswith('blocks'): continue
        b=base64.b64decode(i['base64']);q=0
        while q+12<=len(b):
            seq,par,ln,crc=struct.unpack('>HIHI',b[q:q+12]);pl=b[q+12:q+12+ln];q+=12+ln
            if len(pl)!=ln: break
            out=bytearray();prev=0
            for c in pl:
                prev=c^prev^((par^seq*41)&255);out.append(prev)
            if zlib.crc32(out)==crc: F.setdefault((seq,par),set()).add(bytes(out))
    sols=[]
    def walk(seq,par,acc):
        o=b''.join(acc)
        term=next((v for k,v in card.items() if 'terminal' in k),None)
        if o and (term is None or par==int(term)) and hashlib.sha256(o).hexdigest()==card['archive_sha256']: sols.append(o);return
        for pl in F.get((seq,par),()): walk(seq+1,zlib.crc32(pl),acc+[pl])
    for s in (0,1):
        walk(s,0,[])
        if sols: break
    assert sols,(list(card),list(F)[:10])
    return sols[0][256:304].decode()
SOLVERS.update({'Coupled Placement':placement,'Differential Stream':differential})
# --- Feedback Cell, Sequence Alignment ---
import itertools,functools
def feedbackcell(items,spec,data):
    j=items[0]['json'];p=j['p'];P=j['probes']
    for (s1,u1,t1),(s2,u2,t2) in itertools.combinations(P,2):
        det=(s1*u2-s2*u1)%p
        if not det: continue
        i=pow(det,-1,p);a=(t1*u2-t2*u1)*i%p;b=(s1*t2-s2*t1)*i%p
        if sum((a*s+b*u)%p==t for s,u,t in P)>len(P)*.7: break
    s=j['terminal']
    for u in j['inputs'][::-1]: s=(s-b*u)*pow(a,-1,p)%p
    return str(s)
def align(items,spec,data):
    j=items[0]['json'];A=j['first'];B=j['second'];n,m=len(A),len(B)
    D=[[None]*(m+1) for _ in range(n+1)];D[n][m]=(0,'')
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            if i==n and k==m: continue
            o=[]
            if i<n and k<m: o.append((j['substitution'][A[i]][B[k]]+D[i+1][k+1][0],'M'+D[i+1][k+1][1]))
            if i<n: o.append((j['deletion'][A[i]]+D[i+1][k][0],'D'+D[i+1][k][1]))
            if k<m: o.append((j['insertion'][B[k]]+D[i][k+1][0],'I'+D[i][k+1][1]))
            D[i][k]=min(o)
    return f'{D[0][0][0]}|{D[0][0][1]}'
SOLVERS.update({'Feedback Cell':feedbackcell,'Sequence Alignment':align})
# --- Network Projection, Reservoir Relay ---
import random
def netproj(items,spec,data):
    j=items[0]['json'];N=j['nodes'];n=len(N);T=j['probe_tests'];C=j['label_calibration'];rnd=random.Random(1)
    perm=[]
    for k in range(n):
        sc,c=max((sum(e[k]==a[c] for a,e in C),c) for c in range(n));assert sc>=len(C)-2;perm.append(c)
    assert len(set(perm))==n
    p=2147483647;rows={}
    for k in range(n):
        while True:
            S=rnd.sample(T,n)
            s=solve([t['probe'] for t in S],[t['measured'][k] for t in S],p)
            if not s or any(v not in(0,1) for v in s): continue
            if sum(sum(a*b for a,b in zip(s,t['probe']))!=t['measured'][k] for t in T)<=j['max_corrupt_per_channel']: break
        rows[perm[k]]=s
    assert all(rows[a][b]==rows[b][a] and not rows[a][a] for a in range(n) for b in range(n))
    E=sorted(f'{N[a]}>{N[b]}' for a in range(n) for b in range(a+1,n) if rows[a][b])
    return ','.join(E)+'|'+','.join(map(str,perm))
def reservoir(items,spec,data):
    j=items[0]['json'];n=j['nodes'];G=[[] for _ in range(n)];E=[]
    for eid,a,b,cap,c in j['edges']:
        f=[b,cap,c,None];r=[a,0,-c,f];f[3]=r;G[a].append(f);G[b].append(r);E.append((eid,f,cap))
    need=j['demand'];total=0
    while need:
        d=[10**18]*n;d[0]=0;pre=[None]*n
        for _ in range(n):
            for u in range(n):
                for e in G[u]:
                    if e[1] and d[u]+e[2]<d[e[0]]: d[e[0]]=d[u]+e[2];pre[e[0]]=(u,e)
        path=[];v=n-1
        while v: u,e=pre[v];path.append(e);v=u
        f=min(need,min(e[1] for e in path))
        for e in path: e[1]-=f;e[3][1]+=f
        need-=f;total+=f*d[n-1]
    return f'{total}|'+','.join(f'{i}:{cap-f[1]}' for i,f,cap in sorted(E,key=lambda t:t[0]) if cap-f[1])
SOLVERS.update({'Network Projection':netproj,'Reservoir Relay':reservoir})
# --- Sable Grammar: Fractured Dialects ---
import collections
def sable(items,spec,data):
    j=items[0]['json'];N=collections.defaultdict(collections.Counter);V=collections.defaultdict(collections.Counter);T=collections.defaultdict(collections.Counter)
    def roles(u):
        w=u.split();verb=[x for x in w if x[:2] not in('qu','za') or x[-2:] in('um','es','ak')]
        v=[x for x in w if x[-2:] in('um','es','ak')]
        s=[x for x in w if x.startswith('qu') and x not in v];o=[x for x in w if x.startswith('za') and x not in v]
        assert len(v)==len(s)==len(o)==1,(u,v,s,o)
        return s[0],v[0],o[0]
    for e in j['examples']:
        s,v,o=roles(e['utterance']);g=e['gloss']
        for w,a,b in ((s,g[0],g[1]),(o,g[3],g[4])):
            if a!='?': N[w[2:]][a,b]+=1
        if g[2]!='?': V[v[:-2]][g[2]]+=1
        T[v[-2:]][g[5]]+=1
    assert all(len(c)==1 for d in (N,V,T) for c in d.values()),[(k,c) for d in (N,V,T) for k,c in d.items() if len(c)>1][:8]
    one=lambda c:next(iter(c))
    out=[]
    for q in j['queries']:
        u=q if isinstance(q,str) else q['utterance']
        s,v,o=roles(u)
        out.append('-'.join([*one(N[s[2:]]),one(V[v[:-2]]),*one(N[o[2:]]),one(T[v[-2:]])]).lower())
    return '|'.join(out)
SOLVERS.update({'Sable Grammar: Fractured Dialects':sable})
# --- Stripe Morgue ---
import base64,itertools,collections,zlib
def stripe(items,spec,data):
    D={i['name']:i for i in items};card=D['rack-card.json']['json'];p=card['field'];k=card['degree']+1;w=card['value_columns']
    G=collections.defaultdict(list)
    for n,i in D.items():
        if not n.startswith('shards'): continue
        b=base64.b64decode(i['base64']);sid=n.split('/')[1].split('.')[0]
        G[b[:10]].append((sid,b[10],[int.from_bytes(b[11+2*c:13+2*c],'big') for c in range(w)]))
    chunks={};bad=[]
    for tag,S in G.items():
        found=None
        for sub in itertools.combinations(S,k):
            A=[[pow(x,e,p) for e in range(k)] for _,x,_ in sub]
            c0=solve(A,[s[2][0] for s in sub],p)
            if c0 is None: continue
            if sum(peval(c0,x,p)!=v[0] for _,x,v in S)!=card['corrupt_per_group']: continue
            cols=[solve(A,[s[2][c] for s in sub],p) for c in range(w)]
            wrong=[sid for sid,x,v in S if any(peval(cols[c],x,p)!=v[c] for c in range(w))]
            if len(wrong)==card['corrupt_per_group']: found=(cols,wrong);break
        cols,wrong=found;bad+=wrong
        fr=bytes(cols[c][e] for e in range(k) for c in range(w))
        idx,ln=fr[0],fr[1];body=fr[2:2+ln]
        assert zlib.crc32(fr[:2+ln]).to_bytes(4,'big')==fr[2+ln:6+ln]
        chunks[idx]=body.decode()
    assert sorted(chunks)==list(range(len(chunks)))
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
SOLVERS.update({'Stripe Morgue':stripe})
# --- Fractional Press, Prism Matrix ---
import zlib
from fractions import Fraction
def press(items,spec,data):
    j=items[0]['json'];A=j['alphabet'];W=j['weights'];tot=sum(W);num=int(j['tag_hex'],16);den=1<<j['denominator_power']
    out=''
    for _ in range(j['length']):
        t=num*tot;c=0
        for i,w in enumerate(W):
            if t<(c+w)*den: break
            c+=w
        out+=A[i];num=t-c*den;den*=w
    assert zlib.crc32(out.encode())==j['crc32']
    return out
def prism(items,spec,data):
    D={i['name']:i['json'] for i in items};C=D['calibration.json'];K=D['capture.json'];p=C['modulus']
    L=C['channel_labels'];perm=[]
    for k in range(6):
        sc,c=max((sum(e['exported'][k]==e['canonical'][c] for e in L),c) for c in range(6));assert sc>=len(L)-C['label_faults'];perm.append(c)
    assert len(set(perm))==6
    def un(e):
        x=[0]*6
        for k in range(6): x[perm[k]]=e[k]
        return x
    S=C['samples'];rows,bad=affine_fit([(s['stimulus'],un(s['exported'])) for s in S],p,C['sample_faults'])
    prev=K['initial_feedback'];out=[]
    for b in K['blocks']:
        y=un(b);x=inv_affine(rows,y,p);out+=[(a-q)%p for a,q in zip(x,prev)];prev=y
    A=K['alphabet'];s=''.join(A[v] for v in out)
    for t in (s,s.rstrip(A[0])):
        for n in range(len(s),0,-1):
            if zlib.crc32(s[:n].encode())==K['crc32']: return s[:n]+'|'+','.join(sorted(S[i]['id'] for i in bad))
    raise Exception('crc '+s)
SOLVERS.update({'Fractional Press':press,'Prism Matrix':prism})
# --- Postfix Scriptorium ---
import itertools
def postfix(items,spec,data):
    j=items[0]['json'];ops=j['operators']
    F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,
       'ROL':lambda a,b:((a<<(b&7))|(a>>(8-(b&7))))&255,'MIX':lambda a,b:(3*a+5*b)&255}
    def ev(e,M):
        s=[]
        for t in e:
            if isinstance(t,str): b=s.pop();a=s.pop();s.append(F[M[t]](a,b))
            else: s.append(t)
        assert len(s)==1
        return s[0]
    sols=[M for M in (dict(zip(ops,q)) for q in itertools.permutations(F)) if sum(ev(c['expression'],M)!=c['result'] for c in j['calibration'])==j['faults']]
    assert len(sols)==1;M=sols[0]
    E=next(v for k,v in j.items() if k not in('operators','faults','calibration','answer_sha256'))
    return bytes(ev(e['expression'] if isinstance(e,dict) else e,M) for e in E).decode()+'|'+','.join(f'{k}:{M[k]}' for k in sorted(M))
SOLVERS.update({'Postfix Scriptorium':postfix})
# --- Spectrum Card ---
import base64,io,wave,zlib
import numpy as np
def spectrum_card(items,spec,data):
    D={i['name']:i for i in items};j=D['terminal-card.json']['json']
    def load(n):
        w=wave.open(io.BytesIO(base64.b64decode(D[n]['base64'])));return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
    tr=load('training.wav');x=load('recording.wav');S=j['training_symbols'];L=len(tr)//len(S)
    fac=L/j['nominal_training_samples'];F=j['nominal_frequency_candidates'];fs=8000
    E=np.array([np.exp(-2j*np.pi*f/fac*np.arange(1200)/fs) for f in F])
    def power(seg): return np.abs(E[:,:len(seg)]@seg)/len(seg)
    book={}
    for k,s in enumerate(S):
        pw=power(tr[k*L:(k+1)*L]);a,b=np.argsort(pw)[-2:];book[s]=tuple(sorted((int(a),int(b))))
    assert len(set(book.values()))==32
    syms=list(book);idx=np.array([book[s] for s in syms])
    sync=j['sync'];N=len(sync)+j['payload_symbols']+7;best=None
    for d in j['actual_duration_delta_candidates']:
        for short,long in ((L,L+d),(L-d//2,L-d//2+d),(L-d,L)):
            for order in ((short,long),(long,short)):
                lens=[order[i%2] for i in range(N)];off=np.cumsum([0]+lens)
                for st in range(j['start_interval'][0],j['start_interval'][1]+1,4):
                    if st+off[-1]>len(x): break
                    sc=0
                    for i,c in enumerate(sync):
                        pw=power(x[st+off[i]:st+off[i+1]]);a,b=book[c];sc+=pw[a]+pw[b]
                    if best is None or sc>best[0]+1e-9: best=(sc,d,order,st,off)
    cands=[best]
    sc,d,order,st0,off=best
    A=j['alphabet']
    for st in sorted(range(max(0,st0-60),st0+61),key=lambda s:abs(s-st0)):
        if st+off[-1]>len(x): continue
        out=''
        for i in range(N):
            pw=power(x[st+off[i]:st+off[i+1]]);sc2=pw[idx[:,0]]+pw[idx[:,1]];out+=syms[int(np.argmax(sc2))]
        if not out.startswith(sync): continue
        msg=out[6:70];crc=0
        for c in out[70:]: crc=crc*32+A.index(c)
        if crc==zlib.crc32(msg.encode()):
            return msg+'|'+','.join('%d/%d'%(F[book[c][0]],F[book[c][1]]) for c in A)
    raise Exception('nodecode %s %s %s %s %s'%(sc,d,order,st0,out))
SOLVERS.update({'Spectrum Card':spectrum_card})
# --- Field of Mirrors, Balanced Severance ---
import itertools,random,collections
def mirrors(items,spec,data):
    D={i['name']:i['json'] for i in items};B=D['bench.json'];M=D['mirrors.json']
    lo,hi=B['prime_interval']
    primes=[p for p in range(lo,hi+1) if all(p%d for d in range(2,256))]
    ps=[p for p in primes if sum((a*b+c)%p!=r for a,b,c,r in B['register_tests'])==B['register_faults']];assert len(ps)==1;p=ps[0]
    C=B['tag_calibration'];sols=set()
    for (x1,t1),(x2,t2) in itertools.combinations(C,2):
        g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p
        if sum((g*x+b)%p!=t for x,t in C)==B['tag_faults']: sols.add((g,b))
    assert len(sols)==1;g,b=sols.pop()
    d=M['degree'];R=[((r['tag']-b)*pow(g,-1,p)%p,r['pair']) for r in M['rows'] if r['pair']]
    S=ransac_poly([(x,(u+v)%p) for x,(u,v) in R],p,d+1,M['corrupted_pairs'])
    good=[(x,u,v) for x,(u,v) in R if peval(S,x,p)==(u+v)%p];bad=sorted(x for x,(u,v) in R if peval(S,x,p)!=(u+v)%p)
    P=solve([[pow(x,i,p) for i in range(2*d+1)] for x,u,v in good],[u*v%p for x,u,v in good],p);assert P
    Q=[0]*(2*d+1)
    for i,a in enumerate(S):
        for k,c in enumerate(S): Q[i+k]+=a*c
    Q=[(u-4*v)%p for u,v in zip(Q,P)]
    lead=next(r for r in range(p) if r*r%p==Q[2*d]);h=[0]*(d+1);h[d]=lead
    for k in range(d-1,-1,-1):
        h[k]=(Q[d+k]-sum(h[i]*h[d+k-i] for i in range(k+1,d)))*pow(2*lead,-1,p)%p
    half=(p+1)//2
    f=[(s+x)*half%p for s,x in zip(S,h)];q=[(s-x)*half%p for s,x in zip(S,h)]
    assert all({peval(f,x,p),peval(q,x,p)}=={u,v} for x,u,v in good)
    a,c=sorted([f,q])
    return f'{p},{g},{b}|'+'|'.join(','.join(map(str,v)) for v in (a,c,bad))
def severance(items,spec,data):
    j=items[0]['json'];n=j['vertices'];best=None
    Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in j['quotas']]
    for c in itertools.combinations(range(1,n),j['left_size']-1):
        m=1|sum(1<<v for v in c)
        if any(bin(m&q).count('1')!=k for q,k in Q): continue
        cost=sum(w for a,b,w in j['edges'] if (m>>a^m>>b)&1)
        r=(cost,(0,)+c)
        if best is None or r<best: best=r
    return f'{best[0]}|'+','.join(map(str,best[1]))
SOLVERS.update({'Field of Mirrors':mirrors,'Balanced Severance':severance})
# --- Subset Transcript, Reversible Loom ---
import itertools,collections
def subset(items,spec,data):
    j=items[0]['json'];W=j['weights'];n=len(W);h=n//2
    T=collections.defaultdict(list)
    def half(lo,hi):
        acc=[(0,0,0,0)]
        for i in range(lo,hi): acc+=[(s+W[i],c+(i+1)**3,k+1,m|1<<i) for s,c,k,m in acc]
        return acc
    for s,c,k,m in half(0,h): T[s,c,k].append(m)
    sols=[m|m2 for s,c,k,m2 in half(h,n) for m in T.get((j['sum']-s,j['check']-c,15-k),())]
    assert len(sols)==1
    return ','.join(str(i) for i in range(n) if sols[0]>>i&1)
def loom(items,spec,data):
    j=items[0]['json'];w=j['width'];M=(1<<w)-1
    rl=lambda v,r:((v<<r)|(v>>(w-r)))&M
    rr=lambda v,r:rl(v,(w-r)%w)
    def F(b,T):
        L=rl(b,1);R=rr(b,1);o=0
        for i in range(8):
            if T>>i&1: o|=(L if i&4 else ~L)&(b if i&2 else ~b)&(R if i&1 else ~R)
        return o&M
    sols=[]
    for rule in range(256):
        A,B=j['calibration'][0]['initial']
        for _ in range(j['calibration'][0]['steps']): A,B=B,A^F(B,rule)
        for r in range(w):
            if [rl(A,r),rl(B,r)]!=j['calibration'][0]['exported']: continue
            ok=True
            for c in j['calibration']:
                a,b=c['initial']
                for _ in range(c['steps']): a,b=b,a^F(b,rule)
                if [rl(a,r),rl(b,r)]!=c['exported']: ok=False;break
            if ok: sols.append((rule,r))
    assert len(sols)==1,sols
    rule,r=sols[0]
    main={'exported':j['exported_terminal'],'steps':j['main_steps']}
    A,B=[rr(v,r) for v in main['exported']]
    for _ in range(main['steps']): A,B=B^F(A,rule),A
    return f'{rule},{r},{A},{B}'
SOLVERS.update({'Subset Transcript':subset,'Reversible Loom':loom})
# --- Carry Cipher, Fragmented Seating ---
import itertools
def carry(items,spec,data):
    j=items[0]['json'];p=j['p'];P=j['probes'];sols=[]
    def run(x,a,b,S):
        out=[]
        for v in x:
            y=(a*v+b+S)%p;out.append(y);S=(3*S+5*v+y)%p
        return out
    x,y=P[0]
    for a in range(1,p):
        b=(y[1]-a*x[1]-4*y[0]+3*a*x[0]-5*x[0])*pow(-2,-1,p)%p
        S=(y[0]-a*x[0]-b)%p
        if all(run(u,a,b,S)==v for u,v in P): sols.append((a,b,S))
    assert len(sols)==1,sols
    a,b,S=sols[0]
    T=next(v for k,v in j.items() if k not in('p','probes','answer_sha256'))
    if not isinstance(T[0],list): T=[T]
    out=[]
    for t in T:
        s=S
        for c in t:
            v=(c-b-s)*pow(a,-1,p)%p;out.append(v);s=(3*s+5*v+c)%p
    return bytes(out).rstrip(b'\0').decode()
def seating(items,spec,data):
    j=items[0]['json'];N=j['names'];n=len(N);sols=[]
    C=[(N.index(c['a']),N.index(c['b']),c['kind'],c['value']) for c in j['constraints']]
    pos=[None]*n
    ok={'distance':lambda a,b,v:abs(a-b)==v,'before':lambda a,b,v:a<b,'parity':lambda a,b,v:abs(a-b)%2==v,'gap':lambda a,b,v:abs(a-b)>=v}
    by=[[c for c in C if max(c[0],c[1])==i] for i in range(n)]
    def rec(i,used):
        if i==n: sols.append(pos[:]);return
        for s in range(n):
            if not used>>s&1:
                pos[i]=s
                if all(ok[k](pos[a],pos[b],v) for a,b,k,v in by[i]): rec(i+1,used|1<<s)
        pos[i]=None
    rec(0,0);assert len(sols)==1,len(sols)
    return ','.join(N[i] for i in sorted(range(n),key=lambda i:sols[0][i]))
SOLVERS.update({'Carry Cipher':carry,'Fragmented Seating':seating})
# --- Latent Channel, Column Cipher ---
def latent(items,spec,data):
    j=items[0]['json'];S=j['states'];T=j['transition_cost'];E=j['emission_cost'];O=j['observations'];n=len(S)
    nxt={s:(0,'') if s==j['terminal'] else None for s in range(n)}
    # suffix DP: nxt[s] = best cost/path after state s at position t
    for t in range(len(O)-1,0,-1):
        cur={}
        for p in range(n):
            o=[(T[p][s]+E[s][O[t]]+nxt[s][0],S[s]+nxt[s][1]) for s in range(n) if nxt[s] is not None]
            cur[p]=min(o)
        nxt=cur
    c,path=min((T[j['start']][s]+E[s][O[0]]+nxt[s][0],S[s]+nxt[s][1]) for s in range(n) if nxt[s] is not None)
    return f'{c}|{path}'
def column(items,spec,data):
    j=items[0]['json'];P=j['probes'];n=7
    B=[(a[i:i+n],b[i:i+n]) for a,b in P for i in range(0,len(a),n)]
    perm=[];sub={}
    for i in range(n):
        fits=[]
        for k in range(n):
            m={}
            if all(m.setdefault(a[k],b[i])==b[i] for a,b in B): fits.append((k,m))
        assert len(fits)==1,len(fits)
        k,m=fits[0];perm.append(k)
        for x,y in m.items(): assert sub.setdefault(x,y)==y
    inv={v:k for k,v in sub.items()}
    T=next(v for k,v in j.items() if k not in('alphabet','probes','answer_sha256'))
    if isinstance(T,list): T=''.join(T)
    out=''
    for q in range(0,len(T),n):
        c=T[q:q+n];x=[None]*n
        for i,k in enumerate(perm): x[k]=inv[c[i]]
        out+=''.join(x)
    return out.rstrip(j['alphabet'][0])
SOLVERS.update({'Latent Channel':latent,'Column Cipher':column})
# --- Congruence Matrix ---
def congruence(items,spec,data):
    j=items[0]['json'];X=[0]*5;M=1
    for t in j['tables']:
        p=t['p'];R=t['rows'];rows,bad=affine_fit_lin(R,p)
        for i in range(5): X[i]+=M*((rows[i]-X[i])*pow(M,-1,p)%p)
        M*=p
    return ','.join(map(str,X))
def affine_fit_lin(R,p):
    import itertools
    sols=set()
    for S in itertools.combinations(R,5):
        s=solve([r[:5] for r in S],[r[5] for r in S],p)
        if s and sum((sum(a*b for a,b in zip(r[:5],s))-r[5])%p!=0 for r in R)==3: return s,None
    raise Exception('none')
SOLVERS.update({'Congruence Matrix':congruence})
# ===================== stage 2: the archive chain =====================
def records():
    a, i, out = CHUNKS[b'ARCV'], 0, []
    while i < len(a):
        n = struct.unpack('>I', a[i:i+4])[0]
        out.append(a[i+4:i+4+n])
        i += 4 + n
    return out

def parts(b):
    i, out = 4, []
    while i < len(b):
        tag, n = b[i:i+4], struct.unpack('>I', b[i+4:i+8])[0]
        value = b[i+8:i+8+n]
        i += 8 + n
        if tag == b'SPEC':
            out.append([value.decode(), None])
        else:
            assert tag == b'DATA'
            out[-1][1] = value
    return out

def main():
    previous = recover_dispatch()
    print('dispatch:', previous, flush=True)
    for seq, cipher in enumerate(records(), 1):
        key = hashlib.shake_256(b'CR' + struct.pack('>I', seq) + previous.encode()).digest(len(cipher))
        plain = zlib.decompress(bytes(x ^ y for x, y in zip(cipher, key)))
        if plain[:4] != b'CVM4':
            print('FLAG:', plain.decode())
            return
        answers = []
        for spec, data in parts(plain):
            title = spec.split('\n')[0]
            items = json.loads(data) if data[:1] in b'[{' else None
            answer = SOLVERS[title](items, spec, data)
            for it in items or []:
                meta = it.get('json')
                if isinstance(meta, dict) and 'answer_sha256' in meta:
                    assert hashlib.sha256(answer.encode()).hexdigest() == meta['answer_sha256'], title
            answers.append(answer)
            print(f'record {seq:2d}: {title}', flush=True)
        previous = '\n'.join(answers)

if __name__ == '__main__':
    main()
