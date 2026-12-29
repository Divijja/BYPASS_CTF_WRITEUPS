from h import *; import zlib
t=page(45,results()['44']).strip()
a=D['sealed_archive'];d=a['descriptor']
c=bytes.fromhex(a['data']) if all(ch in '0123456789abcdef' for ch in a['data'][:200]) else __import__('base64').b64decode(a['data'])
key=hashlib.sha256(t.encode('ascii')).digest();n=bytes.fromhex(d['nonce'])
s=b''.join(hmac.new(key,n+i.to_bytes(4,'big'),hashlib.sha256).digest() for i in range(len(c)//32+1))
x=bytes(i^j for i,j in zip(c,s))
pl=zlib.decompress(x)
print(len(c),len(pl),d['bytes'])
print('sha plain',hashlib.sha256(pl).hexdigest()==d['sha256'],'sha compressed',hashlib.sha256(x).hexdigest()==d['sha256'])
open('archive/restored.json','wb').write(pl)
j=json.loads(pl);print(list(j.keys()))
for k,v in j.items(): print(k,len(json.dumps(v)),json.dumps(v)[:1500])
