import json,hashlib,hmac,zlib,base64,sys,struct,collections,itertools
NB=json.load(open('notes.json'));salt=bytes.fromhex(NB['salt'])
def dec(n,prev):
    pg=NB['pages'][n-1];body=base64.b64decode(pg['body']);key=hashlib.sha256(prev.encode()+salt).digest()
    ks=b'';c=0
    while len(ks)<len(body): ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    out=zlib.decompress(bytes(a^b for a,b in zip(body,ks)))
    assert hashlib.sha256(out).hexdigest()==pg['sha256']
    return out.decode()
import struct

def page(n,prev):
    t=dec(n,prev); open('page%d.json'%n,'w').write(t); return t
