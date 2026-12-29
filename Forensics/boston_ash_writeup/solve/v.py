import sqlite3,json,sys,hashlib,zlib,bz2,lzma,itertools,struct,heapq
from collections import Counter,defaultdict
sys.stdout.reconfigure(encoding='utf-8')
c=sqlite3.connect(sys.argv[1]);crc=zlib.crc32;J=b''.join
def mul(x,y):
    r=0
    while y:
        if y&1:r^=x
        x<<=1
        if x&256:x^=0x11b
        y>>=1
    return r
MT=[[mul(a,b) for b in range(256)] for a in range(256)]
INV=[0]+[MT[a].index(1) for a in range(1,256)]
def rows(o):
    R=defaultdict(list)
    for s,p,b,k,a in c.execute('select slot,part,body,crc,aux from fragments where oid=? order by slot,part,rowid',(o,)):
        if crc(b)==k and (p,b,a) not in R[s]:R[s].append((p,b,a))
    return dict(sorted(R.items()))
def one(R):
    for s,v in R.items():
        if len(v)!=1:raise Exception(f'ambiguous {s} {v}')
    return {s:v[0][1] for s,v in R.items()}
def cat(R):return J(one(R).values())
def parts(R,s):
    d={}
    for p,b,a in R[s]:
        assert p not in d;d[p]=b
    return d
def valid(x):return x[:4]==b'RBL7' and crc(x[:-4]).to_bytes(4,'big')==x[-4:]

def mixed(R,d):
    out=b''
    for s,v in R.items():
        got=set()
        for _,b,_ in v:
            for f in (zlib.decompress,bz2.decompress,lzma.decompress):
                try:
                    p=f(b[8:])
                    if hashlib.sha256(p).digest()[:8]==b[:8]:got.add(p)
                except Exception:pass
        assert len(got)==1;out+=got.pop()
    return out
def circ(R,d):
    x=cat(R)
    for n in range(5,21):
        for y in (x[n:],x[:-n]):
            for r in [y]+[y[i:]+y[:i] for i in range(1,len(y))]:
                if crc(r)==d['expected_crc']:return r
def torn(R,d):
    out={}
    for s,v in R.items():
        got=set()
        for _,b,_ in v:
            n=b[0];off=list(b[1:1+n]);k=int.from_bytes(b[1+n:5+n],'big');p=bytearray(b[5+n:])
            for val in itertools.product(range(256),repeat=n):
                for o,q in zip(off,val):p[o]=q
                if crc(p)==k:got.add(bytes(p))
        assert len(got)==1,(n,len(got));out[s]=got.pop()
    return J(out.values())
def erasure(R,d):
    out=b''
    for s in R:
        p={k:v[0] for k,v in parts(R,s).items()}
        x,y=[j for j in range(9) if j not in p];P,Q=p[9],p[10]
        for j in range(9):
            if j in p:P^=p[j];Q^=MT[j+1][p[j]]
        dx=MT[INV[(x+1)^(y+1)]][Q^MT[y+1][P]];p[x]=dx;p[y]=P^dx
        out+=bytes(p[j] for j in range(9))
    return out[:192]
def rolled(R,d):
    rol=lambda v,r:((v<<r)|(v>>(32-r)))&0xffffffff
    r,(k,n)=max(((r,Counter(p^rol(l,r) for l,p in d['probes']).most_common(1)[0]) for r in range(32)),key=lambda t:t[1][1])
    print('  rot',r,n,len(d['probes']))
    return J(rol(int.from_bytes(b,'little')^k,(32-r)%32).to_bytes(4,'big') for b in one(R).values())
def solve(A,y,n):
    M=[a+[b] for a,b in zip(A,y)]
    for col in range(n):
        piv=next(i for i in range(col,len(M)) if M[i][col]);M[col],M[piv]=M[piv],M[col]
        iv=INV[M[col][col]];M[col]=[MT[iv][v] for v in M[col]]
        for i in range(len(M)):
            if i!=col and M[i][col]:
                f=M[i][col];M[i]=[a^MT[f][b] for a,b in zip(M[i],M[col])]
    assert all(r[n]==0 for r in M[n:]),'inconsistent'
    return [M[i][n] for i in range(n)]
def affine(R,d):
    pr=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in d['probes']]
    for direction in (0,1):
        try:
            A=[list(p[1-direction])+[1] for p in pr]
            N=[solve(A,[p[direction][i] for p in pr],5) for i in range(4)];break
        except (AssertionError,StopIteration):pass
    print('  dir',direction)
    out=b''
    for b in one(R).values():
        for row in N:
            v=row[4]
            for a,q in zip(row,b):v^=MT[a][q]
            out+=bytes([v])
    return out
def bwt(R,d):
    out=b''
    for b in one(R).values():
        sen,i,L=b[0],b[1],b[2:]
        order=sorted(range(len(L)),key=lambda k:(L[k],k));r=bytearray()
        for _ in L:
            i=order[i];r.append(L[i])
        r=bytes(r);assert r.count(sen)==1 and r[-1]==sen,(r,sen);out+=r[:-1]
    return out
def learn(pairs,w):
    perm=[];mask=[]
    for i in range(w):
        (p,m),n=Counter((p,e[i]^l[p]) for l,e in pairs for p in range(w)).most_common(1)[0]
        print('  lane',i,p,m,n,len(pairs));perm.append(p);mask.append(m)
    assert len(set(perm))==w
    return perm,mask
def hexpairs(x):return [(bytes.fromhex(a),bytes.fromhex(b)) for a,b in x]
def lanes(R,d):
    perm,mask=learn(hexpairs(d['samples']),9);B=list(one(R).values())
    out=bytearray()
    for r in range(len(B[0])):
        row=[0]*9
        for i in range(9):row[perm[i]]=B[i][r]^mask[i]
        out+=bytes(row)
    return bytes(out[:192])
def manifest(R,d):
    out=b''
    for i,(s,v) in enumerate(R.items()):
        m=[b for _,b,_ in v if hashlib.sha256(b).hexdigest()==d['leaf_sha256'][i]];assert m;out+=m[0]
    return out
def rle(R,d):
    x=cat(R);o=bytearray();i=0
    while i<len(x):
        if x[i]==255:
            n,v=x[i+1],x[i+2]
            if n==0:o.append(255);i+=2 if True else 3
            else:o+=bytes([v])*n;i+=3
        else:o.append(x[i]);i+=1
    return bytes(o)
def windows(R,d):
    B=list({b for v in R.values() for _,b,_ in v});pre=bytes.fromhex(d['first_prefix'])
    def dfs(x,used):
        if len(x)>=192:
            return x if hashlib.sha256(x).hexdigest()==d['full_sha256'] else None
        for b in B:
            if b not in used and b[:12]==x[-12:] and len(b)>12:
                r=dfs(x+b[12:],used|{b})
                if r:return r
    for b in B:
        if b.startswith(pre):
            r=dfs(b,{b})
            if r:return r
def nibble(R,d):
    pr=d['calibration'];found=None
    for perm in itertools.permutations(range(7)):
        f=lambda v:sum(((v>>i)&1)<<perm[i] for i in range(7))
        x=pr[0][1]^f(pr[0][0])
        if all(f(l)^x==p for l,p in pr):found={f(l)^x:l for l in range(128)};break
    nib=[]
    for b in cat(R):
        w=found[b&127];s=0
        for p in range(1,8):
            if w>>(p-1)&1:s^=p
        if s:w^=1<<(s-1)
        nib.append(sum(((w>>(p-1))&1)<<(3-k) for k,p in enumerate((3,5,6,7))))
    return bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib),2))
def xr(a,b):return bytes(x^y for x,y in zip(a,b))
def residual(R,d):
    o=b''
    for s in R:
        p=parts(R,s);C=p[2];B=xr(p[1],C);o+=xr(p[0],B)+B+C
    return o[:192]
def addr(R,d):
    M=101;B=one(R)
    best=max(((sum((a*l+b)%M==p for l,p in d['probes']),a,b) for a in range(M) for b in range(M)))
    n,a,b=best;print('  addr',best,len(d['probes']))
    o=b'';i=0
    while (a*i+b)%M in B and i<len(B):o+=B[(a*i+b)%M];i+=1
    assert i==len(B),(i,len(B));return o
def interp(pts,P=257):
    res=[0]*len(pts)
    for i,(xi,yi) in enumerate(pts):
        poly=[1];den=1
        for j,(xj,_) in enumerate(pts):
            if i==j:continue
            new=[0]*(len(poly)+1)
            for k,v in enumerate(poly):
                new[k+1]=(new[k+1]+v)%P;new[k]=(new[k]-v*xj)%P
            poly=new;den=den*(xi-xj)%P
        f=yi*pow(den,-1,P)
        for k,v in enumerate(poly):res[k]=(res[k]+f*v)%P
    return res
def ev(p,x):return sum(v*pow(x,k,257) for k,v in enumerate(p))%257
def prime(R,d):
    o=b''
    for s,v in R.items():
        pts=[(p,int.from_bytes(b,'big')) for p,b,_ in v]
        q=interp(pts[:8]);assert all(ev(q,x)==y for x,y in pts);o+=bytes(q)
    return o
def corrupt(R,d):
    o=b''
    for s,v in R.items():
        pts=list({(p,int.from_bytes(b,'big')) for p,b,_ in v});n=len(pts)
        import random
        rng=random.Random(s);need=n-5
        for it in range(200000):
            q=interp(rng.sample(pts,8))
            if max(q)<256 and sum(ev(q,x)==y for x,y in pts)>=need:break
        else:raise Exception(f'no fit {n}')
        o+=bytes(q)
    return o
def frames(R,d):
    out={}
    for f in cat(R).split(b'\x7e'):
        u=bytearray();i=0
        while i<len(f):
            if f[i]==0x7d and i+1<len(f):u.append(f[i+1]^32);i+=2
            else:u.append(f[i]);i+=1
        if len(u)>=7 and len(u)==7+u[2] and crc(u[:-4]).to_bytes(4,'big')==u[-4:]:
            off=int.from_bytes(u[:2],'big');p=bytes(u[3:-4]);assert out.get(off,p)==p;out[off]=p
    o=b''
    for off in sorted(out):assert off==len(o),(off,len(o));o+=out[off]
    return o
def linked(R,d):
    def dfs(n,prev,acc,seen):
        if n==0:return acc if len(acc)==192 else None
        for _,b,_ in R.get(n,[]):
            pv,nx,ln=struct.unpack('>IIH',b[:10])
            if pv==prev and ln==len(b)-10 and n not in seen:
                r=dfs(nx,n,acc+b[10:],seen|{n})
                if r:return r
    return dfs(d['start'],0,b'',set())
def merkle(R,d):
    for ch in itertools.product(*[[b for _,b,_ in v] for v in R.values()]):
        h=[hashlib.sha256(b).digest() for b in ch]
        while len(h)>1:
            if len(h)&1:h.append(h[-1])
            h=[hashlib.sha256(h[i]+h[i+1]).digest() for i in range(0,len(h),2)]
        if h[0].hex()==d['root']:return J(ch)
def clock(R,d):
    P=d['p'];out=[]
    for ch,v in R.items():
        pr=[(u,t) for k,u,t in d['probes'] if k==ch]
        n,a,b=max((cnt,a,b) for a in range(2,30) for b,cnt in Counter((t-a*u)%P for u,t in pr).most_common(1))
        print('  clock',ch,a,b,n,len(pr))
        for p,body,_ in v:out.append(((p-b)*pow(a,-1,P)%P,body))
    out.sort();assert all(10000<=u<20000 for u,_ in out),[u for u,_ in out]
    return J(b for _,b in out)
def nrzi(R,d):
    prev=d['initial'];bits=[];ones=0
    for l in cat(R):
        bit=int(l==prev);prev=l
        if ones==5:
            assert bit==0;ones=0;continue
        ones=ones+1 if bit else 0;bits.append(bit)
    return bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits)//8*8,8))
def gray(R,d):
    def dg(g):
        r=0
        while g:r^=g;g>>=1
        return r
    B=one(R)
    return J(bytes(dg(x>>4)<<4|dg(x&15) for x in B[i^(i>>1)]) for i in range(len(B)))
def cache(R,d):
    perm,mask=learn(hexpairs(d['calibration']),8);o=b''
    for b in one(R).values():
        row=[0]*8
        for i in range(8):row[perm[i]]=b[i]^mask[i]
        o+=bytes(row)
    return o
def lz(R,d):
    x=cat(R);o=bytearray();i=0
    while i<len(x):
        if x[i]==0:o.append(x[i+1]);i+=2
        else:
            assert x[i]==1
            for _ in range(x[i+2]):o.append(o[-x[i+1]])
            i+=3
    return bytes(o)
def checkpoint(R,d):
    st=bytearray.fromhex(d['initial']);saved={};cmds=list(one(R).values())
    try:
        for b in cmds:
            j=json.loads(b);op=j[0] if isinstance(j,list) else j.get('op') or j.get('command') or j.get('cmd')
            a=j[1:] if isinstance(j,list) else j
            get=lambda i,*ks:a[i] if isinstance(a,list) else next(a[k] for k in ks if k in a)
            if op=='save':saved[get(0,'label','name')]=bytes(st)
            elif op=='restore':st=bytearray(saved[get(0,'label','name')])
            elif op=='xor':
                o=get(0,'offset','at','byte_offset')
                for k,v in enumerate(bytes.fromhex(get(1,'delta','hex','value'))):st[o+k]^=v
            else:raise Exception('op')
    except Exception:
        print(cmds[:12]);raise
    return bytes(st)
def replicas(R,d):
    o={}
    for off,v in R.items():
        for _,b,_ in v:
            for i,q in enumerate(b):assert o.get(off+i,q)==q;o[off+i]=q
    return bytes(o[i] for i in range(len(o)))
def bias(R,d):
    c_=[Counter() for _ in range(13)]
    for l,e in hexpairs(d['probes']):
        for i,(x,y) in enumerate(zip(l,e)):c_[i%13][(y-x)&255]+=1
    k=[q.most_common(1)[0][0] for q in c_];o=b''
    for off,b in one(R).items():
        assert off==len(o);o+=bytes((x-k[i%13])&255 for i,x in enumerate(b))
    return o
def huff(R,d):
    code=0;prev=0;T={}
    for l,s in sorted((l,s) for s,l in d['lengths']):
        code<<=l-prev;T[(l,code)]=s;code+=1;prev=l
    bits=''.join(f'{b:08b}' for b in cat(R))[:d['bits']];o=bytearray();v=n=0
    for ch in bits:
        v=v*2+int(ch);n+=1
        if (n,v) in T:o.append(T[(n,v)]);v=n=0
    assert n==0;return bytes(o)
def mirror(R,d):
    o=b''
    for i,s in enumerate(R):
        g=defaultdict(list)
        for p,b,_ in R[s]:g[p].append(b)
        m={xr(a,b) for a in g[0] for p in (1,2) for b in g[p] if crc(xr(a,b))==d['page_crc'][i]}
        assert len(m)==1;o+=m.pop()
    return o
def mtf(R,d):
    D=[0]*256
    for s,i in d['reset_probes']:D[i]=s
    assert len(set(D))==256
    o=bytearray()
    for i in cat(R):
        s=D.pop(i);D.insert(0,s);o.append(s)
    return bytes(o)
def cross(R,d):
    out=[]
    for s in R:
        p=parts(R,s)
        for flip in (0,1):
            g=[[p.get(y*8+x,[None])[0] for x in range(8)] for y in range(8)]
            rp,cp=(p[65],p[64]) if flip else (p[64],p[65])
            ok=True
            for y in range(8):
                m=[x for x in range(8) if g[y][x] is None];assert len(m)==1
                v=rp[y]
                for q in g[y]:
                    if q is not None:v^=q
                g[y][m[0]]=v
            for x in range(8):
                v=cp[x]
                for y in range(8):v^=g[y][x]
                ok&=v==0
            if ok:out.append(bytes(q for r in g for q in r));break
        else:raise Exception('parity')
    return J(out)
def tags(R,d):
    found={}
    for s,v in R.items():
        for _,b,a in v:
            for li in range(len(R)):
                p=bytes(q^((li*17+j*3)&255) for j,q in enumerate(b[::-1]))
                if crc(p)==a:found[li]=p
    print('  found',sorted(found))
    return J(found[i] for i in range(len(found)))

F={'6179b9':mixed,'4aa1b7':circ,'b3464d':torn,'143ddd':erasure,'bd92b1':rolled,'8f08da':affine,'80b4e6':bwt,'c1108c':lanes,'c38d4d':manifest,'72e9c6':rle,'932d8b':windows,'f3b990':nibble,'2ee9e0':residual,'ee1a51':addr,'79ed08':prime,'9ac664':frames,'d3e1ce':linked,'1120b9':merkle,'b8416d':clock,'f6f974':nrzi,'cb3f8d':gray,'8ce141':cache,'a03da2':lz,'592ecd':checkpoint,'8b8c2e':replicas,'ac9f6a':bias,'42c376':huff,'380375':corrupt,'284d11':mirror,'be6e35':mtf,'ecfa8d':cross,'b496f9':tags}
meta=json.loads(c.execute('select value from directory').fetchone()[0])
oid=meta['entry'];acc=None;seen=0
while True:
    label,card=c.execute('select label,card from catalog where oid=?',(oid,)).fetchone()
    d=json.loads(card)
    b=F[oid[:6]](rows(oid),d)
    assert b and valid(b),(label,b)
    assert int.from_bytes(b[4:6],'big')==seen
    nxt=b[6:18].hex();n=b[18];share=b[19:19+n]
    acc=share if acc is None else xr(acc,share);assert len(acc)==n
    print(seen,label,n,len(b));seen+=1
    if nxt=='0'*24:break
    oid=nxt
print(seen,acc)
open(sys.argv[2],'wb').write(acc)
