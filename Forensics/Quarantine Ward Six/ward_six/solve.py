import sqlite3,sys,json,zlib,hashlib,hmac,base64,struct
c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro&immutable=1',uri=True)
sha=lambda s:hashlib.sha256(s).hexdigest()
J=lambda o:json.dumps(o,separators=(',',':'),ensure_ascii=True).encode()
rows=c.execute('select id,generation,before,after,patch,crc from patient').fetchall()
final={}
for pid,term in c.execute('select * from commits'):
    chain=[];cur=term
    while cur!='0'*64:
        cand={(r[2],r[4].strip()) for r in rows if r[0]==pid and r[3]==cur and zlib.crc32(r[4].encode())==r[5]}
        assert len(cand)==1,(pid,cur,cand)
        b,p=cand.pop();chain.append((p,b,cur));cur=b
    cells=None
    for p,b,a in reversed(chain):
        o=json.loads(p)
        if o[0]=='base': cells=list(o[1])
        else: cells[o[1]]+=o[2]
        assert sha(J(cells))==a,(pid,p)
    final[pid]=cells
token=sha(J([[k,final[k]] for k in sorted(final)]))
print('token',token)
s=json.loads(c.execute('select body from sealed_notes').fetchone()[0])
salt=bytes.fromhex(s['salt']);prev=token
for pg in s['pages']:
    n=pg['number'];body=base64.b64decode(pg['body'])
    key=hashlib.sha256(prev.encode()+salt).digest()
    ks=b'';i=0
    while len(ks)<len(body):
        ks+=hmac.new(key,struct.pack('>HI',n,i),'sha256').digest();i+=1
    pt=zlib.decompress(bytes(x^y for x,y in zip(body,ks)))
    print('--- page',n,{k:v for k,v in pg.items() if k!='body'});print(pt.decode())
    break
print('pages',len(s['pages']))
json.dump({'token':token,'final':final},open('state.json','w'))
