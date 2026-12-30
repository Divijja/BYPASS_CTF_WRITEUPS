from lib import *
import base64,hmac,zlib,re
a=d['sealed_archive'];D=a['descriptor']
tok=open('page34.json','rb').read()
k=hashlib.sha256(tok).digest();n=bytes.fromhex(D['nonce']);ct=base64.b64decode(a['data'])
s=b''.join(hmac.new(k,n+i.to_bytes(4,'big'),'sha256').digest() for i in range(len(ct)//32+1))
pt=zlib.decompress(bytes(x^y for x,y in zip(ct,s)))
print(len(pt),hashlib.sha256(pt).hexdigest()==D['sha256'])
open('restored.json','wb').write(pt)
print(pt[:600]);print(re.findall(rb'BYPASS_CTF\{[^}]*\}',pt)[:10])
j=json.loads(pt)
print(list(j) if isinstance(j,dict) else len(j))
