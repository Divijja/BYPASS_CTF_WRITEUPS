import json,sys,hashlib,hmac,struct,zlib
a=json.load(open(sys.argv[1]))['sealed_archive'];d=a['descriptor']
import base64
t=open('token.txt').read().encode();k=hashlib.sha256(t).digest();n=bytes.fromhex(d['nonce'])
raw=a['data']
ct=base64.b64decode(raw)
s=b''.join(hmac.new(k,n+struct.pack('>I',i),hashlib.sha256).digest() for i in range(len(ct)//32+1))
pt=zlib.decompress(bytes(x^y for x,y in zip(ct,s)))
print(len(pt),hashlib.sha256(pt).hexdigest()==d['sha256'])
open('archive.txt','wb').write(pt)
