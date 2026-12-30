from chain import *
import numpy as np,base64
B=rec(2)
# lattice
o={x['name']:x['json'] for x in B[0]['observations']}
print(list(o), {k:(list(v) if isinstance(v,dict) else len(v)) for k,v in o.items()})
cal=o['binary-calibration.json']
tr=cal['traces'];N=1<<20
masks=[];consts=[]
for j in range(20):
    f=np.zeros(N,np.int32)
    for x,y in tr: f[x]+=1-2*((y>>j)&1)
    h=1
    while h<N:
        f=f.reshape(-1,2*h);a=f[:,:h].copy();b=f[:,h:].copy();f[:,:h]=a+b;f[:,h:]=a-b;h*=2;f=f.reshape(-1)
    k=int(np.abs(f).argmax());srt=np.sort(np.abs(f))
    print(j,int(srt[-1]),int(srt[-2]),len(tr),end='; ')
    masks.append(k);consts.append(int(f[k]<0))
X=np.arange(N,dtype=np.uint32);Y=np.zeros(N,np.uint32)
for j in range(20):
    v=X&masks[j]
    for s in (16,8,4,2,1): v^=v>>s
    Y|=((v&1)^consts[j])<<j
inv=np.zeros(N,np.uint32);inv[Y]=X;assert len(np.unique(Y))==N
others=[k for k in cal if k not in('traces','width')]
print(others)
main=cal['capture'] if 'capture' in cal else None
a1=','.join(f'{inv[v]:05x}' for v in main);print('\n',len(main),a1[:100])
# alphabet
o={x['name']:x['json'] for x in B[1]['observations']}
card=o['card.json'];M={}
for e in card['examples']:
    s=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
    assert len(s)==len(e['encoded'])
    for p,q in zip(e['encoded'],s):
        assert M.get(p,q)==q;M[p]=q
parts={}
for r in o['records.json']:
    if zlib.crc32(r['content'].encode())==r['crc32']:parts[r['order']]=r['content']
s=''.join(parts[k] for k in sorted(parts));t=''.join(M[c] for c in s)
raw=base64.b32decode(t+'='*(-len(t)%8))
print(len(M),len(raw),card['size'],hashlib.sha256(raw).hexdigest()==card['archive_sha256'])
a2=raw[256:304].decode();print(a2)
save(2,[a1,a2])
show(rec(3),1500)
