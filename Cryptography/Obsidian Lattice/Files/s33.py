from chain import *; from util import *
import zlib,collections
A,B=load(33)['cryptograms']
o=obs(A);card=o['card.json'];W=8
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in card['calibration']]
perm=[]
for j in range(8):
    sc,i,m=max((collections.Counter(a[i]^b[j] for a,b in cal).most_common(1)[0][1],i,collections.Counter(a[i]^b[j] for a,b in cal).most_common(1)[0][0]) for i in range(8))
    assert sc>=len(cal)-4;perm.append((i,m))
lanes=[base64.b64decode(o[f'lanes/{j}.bin']) for j in range(8)]
out=bytearray()
for t in range(len(lanes[0])):
    w=[0]*8
    for j,(i,m) in enumerate(perm): w[i]=lanes[j][t]^m
    out+=bytes(w)
out=bytes(out[:card['size']]);print(sha(out)==card['archive_sha256']);a1=out[256:304].decode();print(a1)
o=obs(B)['logic-samples.json'];E=o['examples']
mons=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i in range(8) for j in range(i+1,8)]
rows=[[int(x&m==m) for m in mons] for x,y in E];F=[]
for j in range(8):
    v=[(y>>j)&1 for x,y in E];best=None
    for it in range(20000):
        S=random.sample(range(len(E)),60);c=solve([rows[k] for k in S],[v[k] for k in S],2)
        if c:
            e=sum((sum(a&b for a,b in zip(r,c))&1)!=t for r,t in zip(rows,v))
            if e<=len(E)*.15: F.append(c);print(j,e,it);break
S_=[sum((sum(c for c,m in zip(F[j],mons) if x&m==m)&1)<<j for j in range(8)) for x in range(256)]
assert len(set(S_))==256
pt=bytes(S_.index(c) for c in o['ciphertext']);print(zlib.crc32(pt)==o['crc32'])
a2=pt.decode()+'|'+bytes(S_).hex();print(a2[:90])
submit(33,[a1,a2])
