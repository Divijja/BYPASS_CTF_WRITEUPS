import json,hashlib,struct,zlib,base64
L=open('archive.txt',encoding='utf-8').read().split('\n');h=json.loads(L[0])
B=h['budget'];T={(0,0):(0,())}
for layer in h['layers']:
    N={}
    for (u,c),(r,path) in T.items():
        for a,b,cost,rew in layer:
            if a==u and c+cost<=B:
                v=(r-rew,path+(b,))
                k=(b,c+cost)
                if k not in N or v<N[k]: N[k]=v
    T=N
r,path=min(T.values())
disp=''.join(h['glyphs'][i][n] for i,n in enumerate(path))
print(-r,disp)
ct=base64.b85decode(L[1].split('|',1)[1])
ks=hashlib.shake_256(b'WS'+struct.pack('>I',1)+disp.encode()).digest(len(ct))
pt=zlib.decompress(bytes(x^y for x,y in zip(ct,ks))).decode()
open('rec1.json','w').write(pt);print(len(pt));print(pt[:3500])
