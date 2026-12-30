#!/usr/bin/env python3
# The Vaccine Courier solver. Usage: python3 solve.py The_Vaccine_Courier.dat  (needs numpy)
import json,hashlib,hmac,base64,zlib,itertools
import sys
raw=open(sys.argv[1] if len(sys.argv)>1 else 'The_Vaccine_Courier.dat','rb').read()
D=json.loads(raw[8:]); R=D['records']; P=lambda v:bin(v).count('1')&1
def near(words,k,enc):
    cb=[enc(m) for m in range(1<<k)]; out=''
    for w in words:
        d=[bin(w^c).count('1') for c in cb]; b=min(d)
        print(' dist',b,'ties',d.count(b),end=';')
        out+=format(d.index(b),'0%db'%k)
    print(); return out
def ham(m):
    b=[0]*9
    for i,p in enumerate((3,5,6,7)): b[p]=m>>i&1
    for p in (1,2,4): b[p]=sum(b[i] for i in range(1,8) if i&p and i!=p)&1
    b[8]=sum(b[1:8])&1
    return sum(b[i]<<(i-1) for i in range(1,9))
def aff(m): return sum((P((m&31)&x)^(m>>5&1))<<x for x in range(32))
def basis(m):
    w=0
    for i,r in enumerate(R[2]['basis']):
        if m>>i&1: w^=r
    return w
tok=b''
for r,k,e in zip(R[:3],(4,6,8),(ham,aff,basis)):
    bits=near(r['words'],k,e)
    if r['padding_bits']: bits=bits[:-r['padding_bits']]
    tok+=int(bits,2).to_bytes(len(bits)//8,'big')
# Viterbi: (cost, input string)
best={0:(0,'')}; rx=R[3]['bits']
for i in range(len(rx)//2):
    nx={}
    for s,(c,path) in best.items():
        for u in (0,1):
            z=s<<1|u
            v=(c+(P(z&7)!=rx[2*i])+(P(z&5)!=rx[2*i+1]),path+str(u))
            if z&3 not in nx or v<nx[z&3]: nx[z&3]=v
    best=nx
c,path=best[0]; path=path[:-2]; print('viterbi errors',c,len(path))
tok+=int(path,2).to_bytes(len(path)//8,'big')
r=R[4]; p=r['p']; n=r['degree_bound']+1; rows=r['rows']
def interp(pts):
    M=[[pow(x,j,p) for j in range(n)]+[y] for x,y in pts]
    for c in range(n):
        q=next(i for i in range(c,n) if M[i][c]); M[c],M[q]=M[q],M[c]
        inv=pow(M[c][c],-1,p); M[c]=[a*inv%p for a in M[c]]
        for i in range(n):
            if i!=c and M[i][c]: M[i]=[(a-M[i][c]*b)%p for a,b in zip(M[i],M[c])]
    return [M[i][n] for i in range(n)]
import random
random.seed(1)
while True:
    co=interp(random.sample(rows,n))
    if sum(sum(a*pow(x,j,p) for j,a in enumerate(co))%p!=y for x,y in rows)<=r['errors']: break
tok+=bytes(co)
token=tok.hex(); print(token,tok)
salt=bytes.fromhex(D['notebook']['salt'])
def dec(n,prev):
    pg=D['notebook']['pages'][n-1]; key=hashlib.sha256(prev.encode()+salt).digest()
    body=base64.b64decode(pg['body']); ks=b''; c=0
    while len(ks)<len(body):
        ks+=hmac.new(key,n.to_bytes(2,'big')+c.to_bytes(4,'big'),hashlib.sha256).digest(); c+=1
    pt=zlib.decompress(bytes(a^b for a,b in zip(body,ks)))
    assert hashlib.sha256(pt).hexdigest()==pg['sha256']
    return pt

def solve(M,p):
    M=[r[:] for r in M]; nc=len(M[0])-1; piv=[]; rk=0
    for c in range(nc):
        q=next((i for i in range(rk,len(M)) if M[i][c]%p),None)
        if q is None: continue
        M[rk],M[q]=M[q],M[rk]; inv=pow(M[rk][c],-1,p); M[rk]=[a*inv%p for a in M[rk]]
        for i in range(len(M)):
            if i!=rk and M[i][c]: M[i]=[(a-M[i][c]*b)%p for a,b in zip(M[i],M[rk])]
        piv.append(c); rk+=1
    assert all(M[i][-1]==0 for i in range(rk,len(M))),'inconsistent'
    x=[0]*nc
    for i,c in enumerate(piv): x[c]=M[i][-1]
    return x
def ev(f,x,p): return sum(a*pow(x,i,p) for i,a in enumerate(f))%p
def bw(pts,d,e,p):
    # Q(x)=y E(x), E monic deg e
    M=[[pow(x,j,p) for j in range(d+e+1)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    s=solve(M,p); Q=s[:d+e+1]; E=s[d+e+1:]+[1]; f=[0]*(d+1)
    for i in range(d,-1,-1):
        f[i]=Q[i+e]; 
        for j,a in enumerate(E): Q[i+j]=(Q[i+j]-f[i]*a)%p
    assert not any(Q),'remainder'
    return f
def sqrtm(a,p):
    return next(r for r in range(p) if r*r%p==a%p)
def note1(t):
    j=json.loads(t)['evidence'][0]['json']; p=j['modulus']
    rows=[(r['x'],r['unordered_pair']) for r in j['rows'] if r['unordered_pair']]
    S=bw([(x,sum(v)%p) for x,v in rows],7,9,p); M=bw([(x,v[0]*v[1]%p) for x,v in rows],14,9,p)
    D=[0]*15
    for i,a in enumerate(S):
        for k,b in enumerate(S): D[i+k]=(D[i+k]+a*b)%p
    D=[(a-4*m)%p for a,m in zip(D,M)]
    top=max(i for i,a in enumerate(D) if a); assert top%2==0; h=top//2
    d=[0]*8; d[h]=sqrtm(D[top],p); inv=pow(2*d[h],-1,p)
    for k in range(h-1,-1,-1):
        d[k]=(D[h+k]-sum(d[i]*d[h+k-i] for i in range(k+1,h)))*inv%p
    half=pow(2,-1,p)
    A=[(s+x)*half%p for s,x in zip(S,d)]; B=[(s-x)*half%p for s,x in zip(S,d)]
    bad=sorted(x for x,v in rows if sorted(v)!=sorted([ev(A,x,p),ev(B,x,p)])); assert len(bad)==9
    j_=lambda l:','.join(map(str,l)); A,B=sorted([A,B])
    return j_(A)+'|'+j_(B)+'|'+j_(bad)

import struct
def note2(t):
    j=json.loads(t); card=j['evidence'][0]['json']; C=[]
    for e in j['evidence'][1:]:
        b=base64.b64decode(e['base64'])
        for rev in 'AB':
            if rev=='A': par,o,n,crc=struct.unpack('<BBHI',b[:8])
            else: crc,o,par,n=struct.unpack('>IBBH',b[:8])
            pl=bytes(x^((par^(o*29))&255) for x in b[8:])
            if n!=len(pl) or n%2: continue
            out=b''; ok=True
            for i in range(0,n,2):
                c,v=(pl[i],pl[i+1]) if rev=='A' else (pl[i+1],pl[i])
                if not c: ok=False;break
                out+=bytes([v])*c
            if not ok: continue
            prev=0; pt=[]
            for d in out: prev^=d; pt.append(prev)
            pt=bytes(pt)
            if zlib.crc32(pt)==crc: C.append((par,o,crc,pt))
    N=card['blocks']
    def dfs(i,par,acc):
        if i==N:
            data=b''.join(a[3] for a in acc)
            if acc[-1][2]==card['terminal_crc32'] and hashlib.sha256(data).hexdigest()==card['archive_sha256']: return data
            return
        for c in C:
            if c[0]==par and c[1]==i%8 and c not in acc:
                r=dfs(i+1,c[2]&255,acc+[c])
                if r is not None: return r
    return dfs(0,0,[]).decode()

def note3(t):
    import numpy as np
    j=json.loads(t); E={e['name']:e for e in j['evidence']}; r=E['receiver.json']['json']
    cap=np.frombuffer(base64.b64decode(E['capture.i16']['base64']),'<i2').astype(float)
    pil=np.frombuffer(base64.b64decode(E['pilot.i16']['base64']),'<i2')
    def lens(n,b,p): return [b+(i%p==0) for i in range(1,n+1)]
    fits=[(b,p) for b in r['base_candidates'] for p in r['extra_period_candidates']
          if np.array_equal(np.repeat([(-1)**i for i in range(200)],lens(200,b,p))[:len(pil)],np.sign(pil))
          or np.array_equal(np.repeat([(-1)**(i+1) for i in range(200)],lens(200,b,p))[:len(pil)],np.sign(pil))]
    print('timing',fits); b,p=fits[0]
    sync=r['sync']; nbits=len(sync)+r['payload_bytes']*14
    L=np.array(lens(nbits*31,b,p)); off=np.concatenate([[0],np.cumsum(L)])
    cs=np.concatenate([[0],np.cumsum(cap)])
    res=[]
    for s in range(r['start_interval'][0],r['start_interval'][1]+1):
        if s+off[-1]>len(cap): break
        chips=((cs[s+off[1:]]-cs[s+off[:-1]])/L).reshape(nbits,31)
        for ci,code in enumerate(r['chip_candidates']):
            corr=chips@np.array(code)
            sc=sum(c*(1 if x=='1' else -1) for c,x in zip(corr[:16],sync))
            res.append((abs(sc),s,ci,1 if sc>0 else -1,corr))
    res.sort(key=lambda x:-x[0])
    for sc,s,ci,pol,corr in res[:200]:
        bits=[int(v*pol>0) for v in corr]
        if ''.join(map(str,bits[:16]))!=sync: continue
        pl=bits[16:]; n=r['payload_bytes']*2; nib=[]
        for k in range(n):
            w=[pl[c*n+k] for c in range(7)]
            syn=0
            for i,v in enumerate(w,1):
                if v: syn^=i
            if syn: w[syn-1]^=1
            nib.append(w[2]<<3|w[4]<<2|w[5]<<1|w[6])
        d=bytes(nib[i]<<4|nib[i+1] for i in range(0,n,2))
        if zlib.crc32(d[:32])==int.from_bytes(d[32:],'big'): return d[:32].decode()

def note4(t):
    j=json.loads(t)['evidence'][0]['json']; miss=sorted(k for k,v in j['partial_lengths'].items() if v is None)
    tx=j['transmitted_bits']; N=len(tx); sols=set()
    W=[[(s,l) for l in j['burst_lengths'] for s in range(a,b-l+1)] for a,b in j['burst_windows']]
    order=[i for k in range(4) for i in range(k,N,4)]
    for perm in set(itertools.permutations(j['erased_length_multiset'])):
        L=dict(j['partial_lengths']); L.update(zip(miss,perm))
        if sum(2.0**-v for v in L.values())>1: continue
        code=0;last=0;tab={}
        for ln,ch in sorted((v,k) for k,v in L.items()):
            code<<=ln-last; tab[format(code,'0%db'%ln)]=ch; code+=1; last=ln
        for x in W[0]:
            for y in W[1]:
                b=list(tx)
                for s,l in (x,y):
                    for i in range(s,s+l): b[i]='1' if b[i]=='0' else '0'
                o=[None]*N
                for src,i in zip(b,order): o[i]=src
                out='';cur=''
                for c in o:
                    cur+=c
                    if cur in tab: out+=tab[cur];cur=''
                    elif len(cur)>8: break
                if not cur and len(out)==j['plaintext_length'] and zlib.crc32(out.encode())==j['crc32']:
                    sols.add(out+'|'+f'{x[0]}:{x[1]},{y[0]}:{y[1]}'+'|'+','.join(f'{c}:{L[c]}' for c in miss))
    assert len(sols)==1,sols
    return sols.pop()
def run(n,fn):
    A=json.load(open('ans.json'))
    a=fn(dec(n,A[-1])); A=A[:n]+[a]; json.dump(A,open('ans.json','w')); print("ANS",n,repr(a))
    show(n+1,a)
def show(n,a):
    t=dec(n,a)
    try: j=json.loads(t)
    except Exception: print('PLAIN',t); return
    print('=== NOTE',n,j['description'])
    for e in j['evidence']: print(e['name'], len(str(e)), str(e)[:900])

import collections,random
def note5(t):
    E=json.loads(t)['evidence']; j=E[0]['json']; c=E[1]['json']; p=j['modulus']
    perm=collections.Counter(tuple(l['canonical'].index(x) for x in l['exported']) for l in j['channel_labels']).most_common(1)[0][0]
    def un(v):
        o=[0]*6
        for i,x in zip(perm,v): o[i]=x
        return o
    S=[(s['id'],s['stimulus'],un(s['exported'])) for s in j['samples']]
    while True:
        sub=random.sample(S,7)
        M=[x+[1] for _,x,_ in sub]
        try:
            rows=[]
            for k in range(6): rows.append(solve([m+[y[k]] for m,(_,_,y) in zip(M,sub)],p))
        except AssertionError: continue
        enc=lambda x:[(sum(a*b for a,b in zip(r,x))+r[6])%p for r in rows]
        bad=[i for i,x,y in S if enc(x)!=y]
        if len(bad)==j['sample_faults']: break
    prev=c['initial_feedback']; out=''
    for blk in c['blocks']:
        y=un(blk)
        v=solve([r[:6]+[(y[k]-r[6])%p] for k,r in enumerate(rows)],p)
        out+=''.join(c['alphabet'][(a-b)%p] for a,b in zip(v,prev)); prev=y
    print('crc ok',zlib.crc32(out.encode())==c['crc32'],repr(out))
    return out+'|'+','.join(sorted(bad))

def note6(t):
    E=json.loads(t)['evidence']; J={e['name']:e['json'] for e in E}
    cal=J['binary-calibration.json']; tr=cal['traces']; N=len(tr); print('traces',N,[(k,list(v)) for k,v in J.items()])
    rows=[]
    for b in range(20):
        data=[(x|1<<20, y>>b&1) for x,y in tr]; best=(0,0)
        for it in range(30000):
            piv={}
            for v,y in random.sample(data,21):
                while v:
                    h=v.bit_length()-1
                    if h not in piv: piv[h]=(v,y);break
                    v^=piv[h][0]; y^=piv[h][1]
            if len(piv)<21: continue
            m=0
            for h in sorted(piv):
                v,y=piv[h]
                if y^P(m&(v^1<<h)): m|=1<<h
            sc=sum(P(v&m)==y for v,y in data)
            if sc>best[0]: best=(sc,m)
            if sc>0.8*N: break
        print('bit',b,best[0],end=';'); rows.append(best[1])
    blocks=cal['capture']; print(blocks[:4])
    res=[]
    for y in blocks:
        M=[[m>>i&1 for i in range(20)]+[(y>>b^m>>20)&1] for b,m in enumerate(rows)]
        s=solve(M,2); res.append(format(sum(v<<i for i,v in enumerate(s)),'05x'))
    return ','.join(res)

def twin(rows,d,p):
    # rows: (x,(u,v)) ; recover both polynomials from symmetric functions
    n=len(rows)
    S=bw([(x,sum(v)%p) for x,v in rows],d,(n-d-1)//2,p); M=bw([(x,v[0]*v[1]%p) for x,v in rows],2*d,(n-2*d-1)//2,p)
    D=[0]*(2*d+1)
    for i,a in enumerate(S):
        for k,b in enumerate(S): D[i+k]=(D[i+k]+a*b)%p
    D=[(a-4*m)%p for a,m in zip(D,M)]
    top=max(i for i,a in enumerate(D) if a); assert top%2==0; h=top//2
    s=[0]*(d+1); s[h]=sqrtm(D[top],p); inv=pow(2*s[h],-1,p)
    for k in range(h-1,-1,-1):
        s[k]=(D[h+k]-sum(s[i]*s[h+k-i] for i in range(k+1,h)))*inv%p
    half=pow(2,-1,p)
    A,B=sorted([[(a+x)*half%p for a,x in zip(S,s)],[(a-x)*half%p for a,x in zip(S,s)]])
    bad=sorted(x for x,v in rows if sorted(v)!=sorted([ev(A,x,p),ev(B,x,p)]))
    return A,B,bad
J_=lambda l:','.join(map(str,l))
def note7(t):
    E={e['name']:e['json'] for e in json.loads(t)['evidence']}; b=E['bench.json']; m=E['mirrors.json']
    print({k:v for k,v in b.items() if k not in('register_tests','tag_calibration')},{k:v for k,v in m.items() if k!='rows'},len(m['rows']))
    import math
    vals=[a*x+c-r for a,x,c,r in b['register_tests']]
    cnt=collections.Counter()
    for u,v in itertools.combinations(vals,2):
        g=math.gcd(u,v)
        for q in range(2,2000):
            while g%q==0 and g>300000: g//=q
        cnt[g]+=1
    p=next(g for g,_ in cnt.most_common() if g>1000 and sum(v%g==0 for v in vals)==len(vals)-b['register_faults'])
    cal=b['tag_calibration']
    for (x1,t1),(x2,t2) in itertools.combinations(cal,2):
        g=(t1-t2)*pow(x1-x2,-1,p)%p; c=(t1-g*x1)%p
        if sum((g*x+c)%p==y for x,y in cal)>=len(cal)-3: break
    rows=[((r['tag']-c)*pow(g,-1,p)%p,r['pair']) for r in m['rows'] if r['pair']]
    d=m.get('degree_each',m.get('degree'))
    A,B,bad=twin(rows,d,p); print('p,g,c',p,g,c,len(bad))
    return f'{p},{g},{c}|{J_(A)}|{J_(B)}|{J_(bad)}'

def note8(t):
    j=json.loads(t)['evidence'][0]['json']; p=j['modulus']; nodes=j['nodes']; an,av=j['anchor']
    d={}
    for r in j['readings']: d[r['a'],r['b']]=r['delta']; d[r['b'],r['a']]=-r['delta']%p
    mode=lambda l:collections.Counter(l).most_common(1)[0][0]
    ph={n:mode([(av+d[an,k]+d[k,n])%p for k in nodes if k not in(an,n)]) for n in nodes}; ph[an]=av
    for it in range(30):
        for n in nodes:
            if n!=an: ph[n]=mode([(ph[m]+d[m,n])%p for m in nodes if m!=n])
    bad=sorted(r['id'] for r in j['readings'] if (ph[r['b']]-ph[r['a']]-r['delta'])%p)
    print('bad',len(bad),{k:v for k,v in j.items() if k not in('readings','nodes')})
    return J_(ph[n] for n in nodes)+'|'+J_(bad)

def note9(t):
    E={e['name']:e['json'] for e in json.loads(t)['evidence']}; L=E['compound-lexicon.json']; T=E['long-inscription.json']
    print({k:(v if len(str(v))<200 else '') for k,v in L.items()},len(L['examples']))
    ex=[(e['gloss'],e['encoded']) for e in L['examples']]
    def opts(g,s,D):
        out=[]
        def rec(i,pos,new):
            if i==len(g):
                if pos==len(s): out.append(new)
                return
            ch=g[i]; w=D.get(ch) or new.get(ch)
            if w:
                if s.startswith(w,pos): rec(i+1,pos+len(w),new)
                return
            for l in (2,3,4):
                if pos+l>len(s): break
                w=s[pos:pos+l]
                if all(not(a.startswith(w) or w.startswith(a)) for a in itertools.chain(D.values(),new.values())):
                    rec(i+1,pos+l,{**new,ch:w})
        rec(0,0,{}); return out
    sols=[]
    def bt(D,rem):
        if len(sols)>50: return
        best=None
        for i in rem:
            o=opts(*ex[i],D)
            if not o: return
            if best is None or len(o)<len(best[1]): best=(i,o)
            if len(o)==1: break
        if best is None:
            sols.append(dict(D)); return
        for n in best[1]: bt({**D,**n},rem-{best[0]})
    bt({},frozenset(range(len(ex))))
    print('dicts',len(sols))
    res=set()
    alpha=L.get('symbols',L.get('alphabet'))
    for D in sols:
        inv={v:k for k,v in D.items()}; s=T['encoded']; i=0; out=''
        while i<len(s):
            w=next((s[i:i+l] for l in (2,3,4) if s[i:i+l] in inv),None)
            if not w: break
            out+=inv[w]; i+=len(w)
        if i==len(s) and len(out)==T['symbol_count'] and zlib.crc32(out.encode())==T['crc32']:
            order=alpha or sorted(D)
            res.add(out+'|'+','.join(D[c] for c in order))
    assert len(res)==1,res
    print('alpha',alpha,len(D))
    return res.pop()

def note10(t):
    j=json.loads(t)['evidence'][0]['json']; print({k:v for k,v in j.items() if k!='calibration' and len(str(v))<200},[k for k in j])
    F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,
       'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
    def go(e,m):
        s=[]
        for x in e:
            if isinstance(x,int): s.append(x)
            else: b=s.pop(); a=s.pop(); s.append(F[m[x]](a,b))
        return s[-1]
    main=j['program']
    for perm in itertools.permutations(F):
        m=dict(zip(j['operators'],perm))
        if sum(go(c['expression'],m)!=c['result'] for c in j['calibration'])==j['faults']:
            msg=''.join(chr(go(e if isinstance(e,list) else e['expression'],m)) for e in main); print(repr(msg))
            res=msg+'|'+','.join(f'{k}:{m[k]}' for k in sorted(m))
    return res

def note11(t):
    j=json.loads(t)['evidence'][0]['json']; print(sorted((k,len(str(v))) for k,v in j.items()), len(j['probes']))
    p=j['p']; S=j['probes']; nf=5
    while True:
        sub=random.sample(S,7); M=[x+[1] for x,_ in sub]
        try: rows=[solve([m+[y[k]] for m,(_,y) in zip(M,sub)],p) for k in range(6)]
        except AssertionError: continue
        enc=lambda x:[(sum(a*b for a,b in zip(r,x))+r[6])%p for r in rows]
        bad=[(x,y) for x,y in S if enc(x)!=y]
        if len(bad)==nf and all(sum(a!=b for a,b in zip(enc(x),y))==1 for x,y in bad): break
    key=next(k for k,v in j.items() if k not in('p','probes') and isinstance(v,list))
    print(key, j[key][:2])
    out=[]
    for y in j[key]:
        out+=solve([r[:6]+[(y[i]-r[6])%p] for i,r in enumerate(rows)],p)
    while out and out[-1]==0: out.pop()
    print({k:v for k,v in j.items() if k not in('probes',key)})
    return bytes(out).decode()

def note12(t):
    j=json.loads(t)['evidence'][0]['json']; p=j['p']; inv=[]
    for b,v in j['calibration']:
        e=next(e for e in range(1,65536,2) if pow(b,e,p)==v); inv.append(pow(e,-1,65536))
    return ''.join(chr(pow(y,inv[i%8],p)) for i,y in enumerate(j['target']))

def note13(t):
    j=json.loads(t)['evidence'][0]['json']; vals=[0]; M=1
    for p,s,m,a,b,q,c in j['rows']:
        r=[v for v in range(p) if (v*v-s*v+m)%p==0 and (a*v*v+b*v-q)%p==0 and (v**3+3*v+5-c)%p==0]
        assert r
        vals=[x+M*((v-x)*pow(M,-1,p)%p) for x in vals for v in r]; M*=p
    c=[x for x in vals if x<2**105]
    c=[x for x in c if hashlib.sha256(str(x).encode()).hexdigest()==j['answer_sha256']]
    return str(c[0])

def note14(t):
    j=json.loads(t)['evidence'][0]['json']; S=j['probes']
    def f(m,x):
        a,b,c,d=m
        n,q=(a,c) if x==257 else ((a*x+b)%257,(c*x+d)%257)
        return 257 if q==0 else n*pow(q,-1,257)%257
    def eq(x,y):
        X=(1,0) if x==257 else (x,1); Y=(1,0) if y==257 else (y,1)
        return [X[0]*Y[1],X[1]*Y[1],-X[0]*Y[0],-X[1]*Y[0]]
    while True:
        E=[eq(*s) for s in random.sample(S,3)]; m=None
        for k in range(4):
            try:
                s=solve([e[:k]+e[k+1:]+[-e[k]%257] for e in E],257); m=s[:k]+[1]+s[k:]; break
            except AssertionError: pass
        if m and (m[0]*m[3]-m[1]*m[2])%257 and sum(f(m,x)!=y for x,y in S)==9: break
    a,b,c,d=m; res=bytes(f((d,-b,-c,a),y) for y in j['target']).decode()
    assert hashlib.sha256(res.encode()).hexdigest()==j['answer_sha256']
    return res

def note15(t):
    j=json.loads(t)['evidence'][0]['json']; p=j['p']; c=j['coefficients']
    def h(x):
        r=0
        for a in c[::-1]: r=(r*x+a)%p
        return r
    r=[x for x in range(p) if h(x)==0]; assert len(r)==9
    return J_(r)

def note16(t):
    E=json.loads(t)['evidence']; card=E[0]['json']; st=collections.defaultdict(dict)
    for e in E[1:]:
        b=base64.b64decode(e['base64']); assert zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big')
        st[int.from_bytes(b[:2],'big')][b[2]]=b[3:-4]
    out=b''
    for k in sorted(st):
        d=st[k]; miss=next(i for i in range(7) if i not in d)
        x=bytes(card['block_bytes'])
        for v in d.values(): x=bytes(a^b for a,b in zip(x,v))
        d[miss]=x; out+=b''.join(d[i] for i in range(6))
    out=out[:card['size']]; assert hashlib.sha256(out).hexdigest()==card['archive_sha256']
    return out[256:304].decode()

def learn(tr,n):
    rows=[];N=len(tr)
    for b in range(n):
        data=[(x|1<<n, y>>b&1) for x,y in tr]; best=(0,0)
        for it in range(20000):
            piv={}
            for v,y in random.sample(data,n+1):
                while v:
                    h=v.bit_length()-1
                    if h not in piv: piv[h]=(v,y);break
                    v^=piv[h][0]; y^=piv[h][1]
            if len(piv)<n+1: continue
            m=0
            for h in sorted(piv):
                v,y=piv[h]
                if y^P(m&(v^1<<h)): m|=1<<h
            sc=sum(P(v&m)==y for v,y in data)
            if sc>best[0]: best=(sc,m)
            if sc>0.8*N: break
        assert best[0]>0.75*N,(b,best)
        rows.append(best[1])
    return rows
def inv2(rows,y,n):
    s=solve([[m>>i&1 for i in range(n)]+[(y>>b^m>>n)&1] for b,m in enumerate(rows)],2)
    return sum(v<<i for i,v in enumerate(s))
def note17(t):
    j=json.loads(t)['evidence'][0]['json']; print([(k,len(str(v))) for k,v in j.items()],len(j['probes']))
    rows=learn(j['probes'],32)
    res=b''.join(inv2(rows,y,32).to_bytes(4,'little') for y in j['target'])
    print(res); res=res.rstrip(b'\0').decode()
    assert hashlib.sha256(res.encode()).hexdigest()==j['answer_sha256']
    return res

def h74(w):
    w=[w>>i&1 for i in range(7)]; syn=0
    for i,v in enumerate(w,1):
        if v: syn^=i
    if syn: w[syn-1]^=1
    return w[2]<<3|w[4]<<2|w[5]<<1|w[6]
def note18(t):
    j=json.loads(t)['evidence'][0]['json']; print([(k,len(v)) for k,v in j.items()])
    m=[]
    for b in range(8):
        best=max((sum((x>>i&1)^c==(y>>b&1) for x,y in j['probes']),i,c) for i in range(8) for c in (0,1)); m.append(best[1:])
    assert len({i for i,_ in m})==8
    nib=[]
    for y in j.get('channel',j.get('target')):
        x=0
        for b,(i,c) in enumerate(m): x|=((y>>b&1)^c)<<i
        nib.append(h74(x&127))
    d=bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib),2))
    res=d.rstrip(b'\0').decode(); assert hashlib.sha256(res.encode()).hexdigest()==j['answer_sha256'],d
    return res

def note19(t):
    j=json.loads(t)['evidence'][0]['json']
    return next(f'{x},{y}' for x in range(1,12) for y in range(1,12) if hashlib.sha256(f'{x},{y}'.encode()).hexdigest()==j['answer_sha256'])

def note20(t):
    j=json.loads(t)['evidence'][0]['json']; v=[int(x) for x in j['terminal']]
    for i,k,c in j['operations'][::-1]: assert i!=k; v[i]-=c*v[k]**2
    res=J_(v); assert hashlib.sha256(res.encode()).hexdigest()==j['answer_sha256'],res
    return res

def note21(t):
    j=json.loads(t)['evidence'][0]['json']; X=dict(j['lane_calibration']); st=collections.defaultdict(list)
    for s,l,v in j['packets']: st[s].append((X[l],v))
    out=[]
    for s in sorted(st): out+=solve([[pow(x,i,257) for i in range(6)]+[v] for x,v in st[s]],257)
    res=bytes(out).rstrip(b'\0').decode(); assert hashlib.sha256(res.encode()).hexdigest()==j['answer_sha256']
    return res

answer=token
for n,fn in enumerate([note1,note2,note3,note4,note5,note6,note7,note8,note9,note10,note11,
        note12,note13,note14,note15,note16,note17,note18,note19,note20,note21],1):
    answer=fn(dec(n,answer))
    print('NOTE',n,'solved:',answer[:80],flush=True)
print('FLAG:',dec(22,answer).decode())
