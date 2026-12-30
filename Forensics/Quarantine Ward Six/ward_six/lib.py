import sqlite3,json,zlib,hashlib,hmac,base64,struct,os
def openpage(n,prev,db=None):
    db=db or os.environ['QW_DB']  # set by run_all.py
    c=sqlite3.connect('file:'+db+'?mode=ro&immutable=1',uri=True)
    s=json.loads(c.execute('select body from sealed_notes').fetchone()[0])
    pg=s['pages'][n-1];body=base64.b64decode(pg['body'])
    key=hashlib.sha256(prev.encode()+bytes.fromhex(s['salt'])).digest()
    ks=b'';i=0
    while len(ks)<len(body):
        ks+=hmac.new(key,struct.pack('>HI',pg['number'],i),'sha256').digest();i+=1
    pt=zlib.decompress(bytes(x^y for x,y in zip(body,ks)))
    assert hashlib.sha256(pt).hexdigest()==pg['sha256'],'bad hash'
    return pt.decode()
