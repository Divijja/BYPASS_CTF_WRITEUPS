import sys;sys.path.insert(0,'.')
from lib import *
P=load(7)
d=P[0][2]['observations.json'];w=d['width'];o=''
for t in d['scans']:
    ref=t[0]
    c=[s for scan in t[1:] for s in range(1,len(d['alphabet'])+1) if sum(scan[i]!=ref[(i+s)%w] for i in range(w))==15]
    assert len(c)==1,c
    o+=d['alphabet'][c[0]-1]
a1=o
D=P[1][2];card=D['card.json']; st=collections.defaultdict(dict)
for k,v in D.items():
    if k.endswith('.bin'):
        assert zlib.crc32(v[:-4])==struct.unpack('>I',v[-4:])[0]
        st[struct.unpack('>H',v[:2])[0]][v[2]]=v[3:-4]
out=b''
for s in sorted(st):
    L=st[s];m=[i for i in range(7) if i not in L]; assert len(m)==1
    L[m[0]]=bytes(__import__('functools').reduce(lambda a,b:a^b,t) for t in zip(*[L[i] for i in L]))
    out+=b''.join(L[i] for i in range(6))
for z in (out.rstrip(b'\0'),out[:card['size']]):
    if hashlib.sha256(z).hexdigest()==card['archive_sha256']: break
else: print('sha mismatch',len(out),card)
a2=out[256:304].decode(); print(a1,a2); open('a7.txt','w').write(a1+'\n'+a2)
