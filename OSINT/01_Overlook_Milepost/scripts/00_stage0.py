import sys,zlib,struct,json,hashlib,hmac,base64,itertools
from PIL import Image
import numpy as np
d=open('Overlook_Milepost.png','rb').read();i=8
while i<len(d):
    n,t=struct.unpack('>I4s',d[i:i+8]);c=d[i+8:i+8+n];i+=12+n
    if t==b'tEXt': k,v=c.split(b'\0',1); S=json.loads(v)
    else: print(t,n)
print(S.keys(),S['notebook'].keys())
for p in S['notebook']['pages']: print({k:(v if len(str(v))<200 else len(v)) for k,v in p.items()})
a=np.array(Image.open('Overlook_Milepost.png')).astype(int)
leg=np.array(S['legend']);pal=S['landmark_palette'];P=37
out=[]
for ch in S['charts']:
    q=ch['chart'];im=a[:,q*P:(q+1)*P]
    pts=[[(int(x),int(y)) for y,x in np.argwhere((im==c).all(2))] for c in pal]
    print(q,pts)
    L=ch['landmark_coordinates'];sol=set()
    for combo in itertools.product(*pts):
        for tri in itertools.combinations(range(6),3):
            M=[[*L[t],1] for t in tri]
            (A,B,C),(D,E,F),(G,H,I)=M
            det=(A*(E*I-F*H)-B*(D*I-F*G)+C*(D*H-E*G))%P
            if not det: continue
            iv=pow(det,-1,P)
            adj=[[E*I-F*H,C*H-B*I,B*F-C*E],[F*G-D*I,A*I-C*G,C*D-A*F],[D*H-E*G,B*G-A*H,A*E-B*D]]
            m=tuple(tuple(sum(adj[r][k]*combo[tri[k]][o] for k in range(3))*iv%P for r in range(3)) for o in(0,1))
            f=lambda x,y:tuple((r[0]*x+r[1]*y+r[2])%P for r in m)
            if all(f(*L[j])==combo[j] for j in range(6)): sol.add(m)
            break
    print(sol); m,=sol
    for r in ch['range_observations']:
        c=[(x,y) for x in range(P) for y in range(P) if sum((x-u)**2+(y-v)**2==w for (u,v),w in zip(L,r))==5]
        (x,y),=c
        X,Y=[(k[0]*x+k[1]*y+k[2])%P for k in m]
        dd=((leg-im[Y,X])**2).sum(1); s=np.sort(dd)
        out.append([q,x,y,int(dd.argmin())]); print(out[-1],im[Y,X],s[:2])
tok=hashlib.sha256(json.dumps(out,separators=(',',':')).encode()).hexdigest();print(tok)
prev=tok;salt=S['notebook']['salt']
for p in S['notebook']['pages']:
    b=base64.b64decode(p['body']);n=p['number'];ok=0
    for sl in(bytes.fromhex(salt),salt.encode()):
        key=hashlib.sha256(prev.encode()+sl).digest()
        ks=b''.join(hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest() for c in range(len(b)//32+1))
        try: t=zlib.decompress(bytes(x^y for x,y in zip(b,ks)));ok=1;break
        except Exception as e: print(e)
    if not ok: break
    print(n,len(t),hashlib.sha256(t).hexdigest(),{k:v for k,v in p.items() if k!='body'});open(f'n{n}.txt','wb').write(t);print(t[:6000]);break
