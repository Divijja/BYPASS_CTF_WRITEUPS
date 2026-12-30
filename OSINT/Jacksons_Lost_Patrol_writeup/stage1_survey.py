import sys,json,struct,hashlib,hmac,zlib
from PIL import Image
src,out=sys.argv[1],sys.argv[2]
print("Stage 1: solving the six scrambled panels")
d=open(src,'rb').read(); i=8; ch={}
while i<len(d):
    n=struct.unpack('>I',d[i:i+4])[0]; ch[d[i+4:i+8]]=d[i+8:i+8+n]; i+=12+n
m=json.loads(ch[b'tEXt'].split(b'\0',1)[1]); s=m['survey']; a=m['archive']
N=31; im=Image.open(src).convert('RGB')
pal=[tuple(c) for c in s['palette']]; anc=[tuple(c) for c in s['anchor_colors']]
res=[]
for p in s['panels']:
    k=p['panel']; pos={}; 
    for X in range(N):
        for Y in range(N):
            c=im.getpixel((k*N+X,Y))
            if c in anc: assert c not in pos; pos[c]=(X,Y)
    P=[pos[c] for c in anc]; o=P[0]
    u=[(P[1][j]-o[j])%N for j in (0,1)]; v=[(P[2][j]-o[j])%N for j in (0,1)]
    f=lambda x,y:tuple((o[j]+u[j]*x+v[j]*y)%N for j in (0,1))
    for (x,y),q in zip(p['anchors'],P): assert f(x,y)==q,(k,x,y)
    G={}
    for x in range(N):
        for y in range(N):
            X,Y=f(x,y); c=im.getpixel((k*N+X,Y)); G[x,y]=pal.index(c) if c in pal else -1
    for si,sg in enumerate(p['sightings']):
        os_=[]; g=sg
        for _ in range(4):
            os_+= [g,[r[::-1] for r in g]]; g=[list(r) for r in zip(*g[::-1])]
        hits={}
        for cx in range(N):
            for cy in range(N):
                for g in os_:
                    e=sum(G[(cx+dx-2)%N,(cy+dy-2)%N]!=g[dy][dx] for dy in range(5) for dx in range(5))
                    if e<=6: hits[cx,cy]=min(e,hits.get((cx,cy),99))
        best=sorted(hits.items(),key=lambda t:t[1])
        good=[h for h in best if h[1]<=2]
        print(k,si,best[:3])
        assert len(good)==1
        res.append([k,*good[0][0]])
tok=hashlib.sha256(json.dumps(res,separators=(',',':')).encode()).hexdigest()
key=hashlib.sha256(tok.encode()).digest(); nonce=bytes.fromhex(a['nonce'])
ct=ch[a and m['archive_chunk'].encode()]
st=b''.join(hmac.new(key,nonce+struct.pack('>I',c),hashlib.sha256).digest() for c in range(len(ct)//32+1))
pt=zlib.decompress(bytes(x^y for x,y in zip(ct,st)))
print(len(pt),hashlib.sha256(pt).hexdigest()==a['sha256'],pt[:8])
open(out,'wb').write(pt)
print("token =",tok)
print("recovered image written to",out)
