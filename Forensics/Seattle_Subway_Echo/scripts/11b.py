import sys;sys.path.insert(0,'.')
from el import *
import base64,numpy as np
A,B=load(11);O=A['observations'];G={}
for o in O:
    if 'json' in o:C=o['json'];print(o);continue
    d=base64.b64decode(o['base64']);s,pc,n,c=struct.unpack('>HIHI',d[:12]);q=0;r=b''
    if len(d)-12!=n:continue
    for v in d[12:]:q=v^q^((pc^s*41)&255);r+=bytes([q])
    if zlib.crc32(r)==c:G[s,pc]=(c,r)
out=b'';pc=0;s=0
while (s,pc) in G:pc,r=G[s,pc];out+=r;s+=1
print(s,len(out),hashlib.sha256(out).hexdigest(),pc);a1=out[256:304].decode();print(a1)
e=B['observations'][0]['json'];n=e['block_samples'];f=lambda k:np.abs(np.fft.rfft(np.array(e[k],float).reshape(-1,n),axis=1))[:,e['bins']]
def pat(F):return [tuple(np.nonzero(v>v.max()*.35)[0].tolist()) for v in F]
P,T=pat(f('pilot')),pat(f('target'));print(len(set(P)),sorted(map(len,P)));a2=''.join(e['alphabet'][P.index(t)] if t in P else '?' for t in T)
print(a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
json.dump([a1,a2],open('a11.json','w'));print(unlock(12,[a1,a2]) is not None);show(12)
