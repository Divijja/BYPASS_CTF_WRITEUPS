import sqlite3,json,zlib,hashlib,itertools,sys
from collections import Counter
db,out=sys.argv[1],sys.argv[2]
c=sqlite3.connect(db)
meta=json.loads(c.execute('select value from volume').fetchone()[0]);M=65521
pr=c.execute('select * from address_probe').fetchall()
best=Counter()
for (l1,t1),(l2,t2) in itertools.combinations(pr,2):
    if (l1-l2)%M:
        a=(t1-t2)*pow(l1-l2,-1,M)%M;best[(a,(t1-a*l1)%M)]+=1
(a,b),_=best.most_common(1)[0]
print('addr',a,b,sum((a*l+b)%M==t for l,t in pr))
def mul(x,y):
    r=0
    while y:
        if y&1:r^=x
        x<<=1
        if x&256:x^=0x11b
        y>>=1
    return r
T=[bytes(mul(x,y) for y in range(256)) for x in range(256)]
def pw(x,j):
    r=1
    for _ in range(j):r=T[r][x]
    return r
fp=c.execute('select * from field_probe').fetchall();X={}
for s in range(12):
    sc=sorted(((sum(pw(x,j)==v for st,j,v in fp if st==s),x) for x in range(1,256)),reverse=True)
    X[s]=sc[0][1];print('station',s,sc[0],sc[1][0])
assert len(set(X.values()))==12
bp=c.execute('select * from bus_probe').fetchall();perm=[];mask=[]
for i in range(8):
    sc=Counter((p,ph[i]^lg[p]^i) for lg,ph in bp for p in range(8)).most_common(2)
    (p,m),n=sc[0];perm.append(p);mask.append(m);print('bus',i,p,m,n,sc[1][1])
assert len(set(perm))==8
def descramble(body,tag,st):
    o=bytearray(128)
    for off in range(0,128,8):
        for i in range(8):
            o[off+perm[i]]=body[off+i]^mask[i]^((tag*17+st*11+off+i)&255)
    return bytes(o)
def xor(a,b):return (int.from_bytes(a,'big')^int.from_bytes(b,'big')).to_bytes(len(a),'big')
inv={x:next(y for y in range(256) if T[x][y]==1) for x in range(1,256)}
cache={}
def matrix(xs):
    if xs not in cache:
        cols=[]
        for k,xk in enumerate(xs):
            poly=[1];den=1
            for j,xj in enumerate(xs):
                if j==k:continue
                new=[0]*(len(poly)+1)
                for d,v in enumerate(poly):
                    new[d+1]^=v;new[d]^=T[v][xj]
                poly=new;den=T[den][xk^xj]
            cols.append([T[v][inv[den]] for v in poly])
        cache[xs]=cols
    return cache[xs]
H={t:d for t,d in c.execute('select * from stripe_hash')}
data=b'';fails=[]
for L in range(len(H)):
    tag=(a*L+b)%M
    cand={}
    for st,cp,body,crc in c.execute('select station,copy,body,checksum from sectors where tag=?',(tag,)):
        if zlib.crc32(body)==crc:
            d=descramble(body,tag,st)
            if d not in cand.setdefault(st,[]):cand[st].append(d)
    found=None
    for sts in itertools.combinations(sorted(cand),8):
        cols=matrix(tuple(X[s] for s in sts))
        for ch in itertools.product(*(cand[s] for s in sts)):
            lanes=[]
            for d in range(8):
                acc=bytes(128)
                for k in range(8):acc=xor(acc,ch[k].translate(T[cols[k][d]]))
                lanes.append(acc)
            r=b''.join(lanes)
            if hashlib.sha256(r).digest()==H[tag]:found=r;break
        if found:break
    if not found:fails.append((L,tag,{s:len(v) for s,v in cand.items()}));found=bytes(1024)
    data+=found
print('fails',len(fails),fails[:5])
inner=zlib.decompress(data[:meta['compressed_bytes']])
print(len(inner),hashlib.sha256(inner).hexdigest()==meta['inner_sha256'])
open(out,'wb').write(inner)
c=sqlite3.connect(out)
for n,t,q in c.execute('select name,type,sql from sqlite_master'):
    print(q)
    if t=='table':
        print(n,c.execute(f'select count(*) from "{n}"').fetchone())
        for r in c.execute(f'select * from "{n}" limit 6'):print('  ',str(r)[:600])
