from chain import *
import base64,itertools,numpy as np
B=rec(14)
o={x['name']:x for x in B[0]['observations']};c=o['card.json']['json']
planes=[]
for j in range(8):
    d=base64.b64decode(o[f'planes/{j}.rle']['base64']);bits=[]
    for k in range(0,len(d),5):
        b,n=struct.unpack('<BI',d[k:k+5]);bits+=[b]*n
    planes.append(np.array(bits))
sm=c['samples'];perm=[];pol=[]
for j in range(8):
    sc=sorted(((sum(((a>>i)&1)^s==((e>>j)&1) for a,e in sm),i,s) for i in range(8) for s in (0,1)),reverse=True)
    perm.append(sc[0][1]);pol.append(sc[0][2])
assert len(set(perm))==8
out=np.zeros(len(planes[0]),int)
for j in range(8):out|=(planes[j]^pol[j])<<perm[j]
raw=bytes(out.tolist())[:c['size']];print(len(out),hashlib.sha256(raw).hexdigest()==c['archive_sha256']);a1=raw[256:304].decode();print(a1)
o={x['name']:x for x in B[1]['observations']};card=o['plate-card.json']['json']
def bmp(n):
    d=base64.b64decode(o[n]['base64']);off=struct.unpack('<I',d[10:14])[0];w,h=struct.unpack('<ii',d[18:26]);bpp=struct.unpack('<H',d[28:30])[0]
    assert bpp==24
    row=(w*3+3)//4*4
    a=np.frombuffer(d[off:off+row*abs(h)],np.uint8).reshape(abs(h),row)[:,:w*3].reshape(abs(h),w,3)
    return a if h<0 else a[::-1]
frames=[]
for p in range(4):
    r=bmp(f'plate-{p}-reference.bmp');e=bmp(f'plate-{p}-exposed.bmp');H,W=r.shape[:2]
    pts=[[(int(x),int(y)) for y,x in zip(*np.where((r==col).all(2)))] for col in card['fiducial_bgr']]
    print([len(q) for q in pts])
    X=r.astype(int)^e.astype(int)
    for a in pts[0]:
        for b in pts[1]:
            u=(b[0]-a[0],b[1]-a[1])
            if (u[0]==0)==(u[1]==0):continue
            for cc in pts[2]:
                v=(cc[0]-a[0],cc[1]-a[1])
                if u[0]*v[0]+u[1]*v[1]!=0 or abs(sum(u))!=abs(sum(v)):continue
                if not all(0<=a[0]+x*u[0]+y*v[0]<W and 0<=a[1]+x*u[1]+y*v[1]<H for x in (0,15) for y in (0,15)):continue
                for off in range(3):
                    bits=[X[a[1]+x*u[1]+y*v[1],a[0]+x*u[0]+y*v[0],(x+2*y+off)%3]&1 for y in range(1,16) for x in range(1,16)]
                    f=bytes(int(''.join(map(str,bits[k:k+8])),2) for k in range(0,208,8))
                    if zlib.crc32(f[:22]).to_bytes(4,'big')==f[22:]:
                        print('plate',p,f[0],f[1],f[2:22]);frames.append((f[0],f[2:22]))
parts={}
for i,m in frames:parts.setdefault(i,set()).add(m)
for t in itertools.product(*[parts[i] for i in range(3)]):
    s=b''.join(t)
    if zlib.crc32(s)==card['combined_crc32']:a2=s.decode();print(a2)
save(14,[a1,a2]);show(rec(15),700)
