import sqlite3,json,zlib,hashlib,itertools,sys
from collections import Counter
c=sqlite3.connect(sys.argv[1])
m=json.loads(c.execute('select value from configuration').fetchone()[0]);M=m['modulus']
pr=c.execute('select * from calibration').fetchall();best=Counter()
for (l1,t1),(l2,t2) in itertools.combinations(pr,2):
    if (l1-l2)%M:
        a=(t1-t2)*pow(l1-l2,-1,M)%M;best[(a,(t1-a*l1)%M)]+=1
(a,b),n=best.most_common(1)[0];print('addr',a,b,n)
h=lambda x:hashlib.sha256(x).digest()[:12]
E=dict(c.execute('select * from page_map'));data=b'';bad=[]
for L in range(len(E)):
    p=(a*L+b)%M
    rows=[r for r in c.execute('select revision,parent,result,payload,crc from journal where physical=?',(p,)) if zlib.crc32(r[3])==r[4]]
    pages={bytes(12):bytes(384)};changed=True
    while changed:
        changed=False
        for rev,par,res,pl,_ in rows:
            if par in pages and res not in pages:
                pg=bytes(x^y for x,y in zip(pages[par],pl))
                if h(pg)==res:pages[res]=pg;changed=True
    if E.get(p) not in pages:bad.append((L,p))
    data+=pages.get(E.get(p),bytes(384))
print('bad',len(bad),bad[:5])
raw=data[:m['length']]
print(hashlib.sha256(raw).hexdigest(),m['volume_sha256'])
out=zlib.decompress(raw);print(len(out),out[:32])
open(sys.argv[2],'wb').write(out)
if out[:6]==b'SQLite':
    c=sqlite3.connect(sys.argv[2])
    for n,t,q in c.execute('select name,type,sql from sqlite_master'):
        print(q)
        if t=='table':
            print(n,c.execute(f'select count(*) from "{n}"').fetchone())
            for r in c.execute(f'select * from "{n}" limit 8'):print('  ',str(r)[:900])
