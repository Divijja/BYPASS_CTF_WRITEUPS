import sys;sys.path.insert(0,'.')
from el import *;from lib import *
import numpy as np
A,B=load(24);e=B['observations'][0]['json'];d=base64.b64decode(e['image']);mk=bytes.fromhex('9d5352');R=[]
i=d.find(mk)
while i>=0:
    j=i+3
    try:
        sq=struct.unpack('>H',d[j:j+2])[0];nonce=d[j+2:j+6];par=d[j+6:j+22];L=d[j+22];pl=d[j+23:j+23+L];dg=d[j+23+L:j+39+L];cr=d[j+39+L:j+43+L]
        if hashlib.sha256(d[j:j+23+L]).digest()[:16]==dg and zlib.crc32(d[j:j+39+L])==int.from_bytes(cr,'big'):R.append((sq,par,pl,dg))
    except Exception:pass
    i=d.find(mk,i+1)
print(len(R));by=defaultdict(list)
for r in R:by[r[1]].append(r)
def ch(par,acc):
    if par.hex()==e['terminal']:yield acc
    for r in by.get(par,[]):yield from ch(r[3],acc+r[2])
for m in ch(bytes(16),b''):
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:print('A2',m);open('a24_2','wb').write(m)
g={o['name']:o for o in A['observations']};print(g['receiver-card.json'])
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float).reshape(-1,2)
P=wav('pilot.wav');D=P[:,0]-P[:,1];S=P[:,0]+P[:,1];print(len(P))
nz=np.nonzero(abs(D)>0)[0];print(nz[:5],nz[-5:]);
b=np.split(nz,np.nonzero(np.diff(nz)>20)[0]+1);print([(x[0],x[-1],x[-1]-x[0]+1) for x in b])
