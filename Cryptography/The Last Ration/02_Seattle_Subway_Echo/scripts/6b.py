import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
A,B=load(6);e=A['observations'][0]['json'];al=e['alphabet'];n=len(e['pilot'])//32
P=np.array(e['pilot'],float).reshape(32,n);R=np.array(e['recording'],float).reshape(-1,n)
t=np.arange(n);W=np.array([np.exp(-2j*np.pi*(14*t/n+q*t*t/(2*n*n))) for q in range(-16,17)])
g=lambda X:abs(X@W.T).argmax(1).tolist()
gp=g(P);assert len(set(gp))==32;a1=''.join(al[gp.index(q)] for q in g(R));print(a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
c=B['observations'][0]['json'];m={}
for x in c['examples']:
    for a,b in zip(x['encoded'],base64.b32encode(bytes.fromhex(x['raw'])).decode().rstrip('=')):assert m.setdefault(a,b)==b
print(len(m));r={}
for x in B['observations'][1]['json']:
    if zlib.crc32(x['content'].encode())==x['crc32']:r[x['order']]=x['content']
t=''.join(m[ch] for k in sorted(r) for ch in r[k]);t+='='*(-len(t)%8);d=base64.b32decode(t)
print(sorted(r),len(d),c['size'],hashlib.sha256(d).hexdigest()==c['archive_sha256']);a2=d[256:304].decode();print(a2)
json.dump([a1,a2],open('a6.json','w'));print(unlock(7,[a1,a2]) is not None);show(7)
