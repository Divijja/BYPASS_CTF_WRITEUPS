import sqlite3,sys,json,hashlib,hmac,zlib
sys.stdout.reconfigure(encoding='utf-8')
c=sqlite3.connect('file:'+sys.argv[1].replace('\\','/')+'?mode=ro',uri=True)
desc,data=c.execute('select * from sealed_evidence').fetchone();d=json.loads(desc)
tok=open(sys.argv[2],'rb').read();key=hashlib.sha256(tok).digest();n=bytes.fromhex(d['nonce'])
ks=b''.join(hmac.new(key,n+i.to_bytes(4,'big'),'sha256').digest() for i in range(len(data)//32+1))
pt=zlib.decompress(bytes(a^b for a,b in zip(data,ks)))
print(len(pt),hashlib.sha256(pt).hexdigest()==d['sha256'],pt[:16])
open(sys.argv[3],'wb').write(pt)
db=sqlite3.connect(sys.argv[3])
for name,t,q in db.execute('select name,type,sql from sqlite_master'):
    print(q)
    if t=='table':
        print(name,db.execute(f'select count(*) from "{name}"').fetchone())
        for r in db.execute(f'select * from "{name}" limit 10'):print('  ',str(r)[:600])
