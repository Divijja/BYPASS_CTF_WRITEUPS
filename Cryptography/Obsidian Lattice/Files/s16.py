from chain import *; from util import *
import zlib,struct,collections
g=load(16)
for c in g['cryptograms'][1:]:
    print('=====',c['record']);print(c['specification'])
    for o in c['observations']:
        v=o.get('json',o)
        if isinstance(v,dict):
            for k,x in v.items(): print(' ',o['name'],k,len(x) if hasattr(x,'__len__') else '',str(x)[:300])
o=obs(g['cryptograms'][0]);card=o['directory-card.json'];C=[]
for k,v in o.items():
    if not k.startswith('frag'): continue
    b=base64.b64decode(v)
    for rev in 'AB':
        if rev=='A': par,od,l,crc=struct.unpack('<BBHI',b[:8])
        else: crc,od,par,l=struct.unpack('>IBBH',b[:8])
        body=b[8:]
        if len(body)!=l or l%2: continue
        x=bytes(c^((par^od*29)&255) for c in body);ex=b''
        ok=True
        for i in range(0,l,2):
            n,val=(x[i],x[i+1]) if rev=='A' else (x[i+1],x[i])
            if n==0: ok=False
            ex+=bytes([val])*n
        prev=0;out=bytearray()
        for d in ex: prev^=d;out.append(prev)
        if ok and zlib.crc32(out)==crc: C.append((od,par,crc,bytes(out)))
print(len(C))
N=card['blocks']
def dfs(i,par,acc):
    if i==N:
        d=b''.join(acc)
        if sha(d)==card['archive_sha256']: return d
        return
    for od,p,crc,data in C:
        if od==i%8 and p==par and (i<N-1 or crc==card['terminal_crc32']):
            r=dfs(i+1,crc&255,acc+[data])
            if r is not None: return r
d=dfs(0,0,[]);a1=d.decode();print(len(d),a1[:200])
open('a16p','w').write(a1)
