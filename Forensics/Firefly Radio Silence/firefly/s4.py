from chain import *
import base64,random,math,numpy as np
B=rec(4)
j=B[0]['observations'][0]['json']
print([k for k in j], B[0]['specification'][-200:])
M=np.array([m['mask'] for m in j['measurements']]);R=np.array([m['reading'] for m in j['measurements']])
rt=np.array(j['row_totals']);ct=np.array(j['column_totals']);nf=7
def anneal(seed):
    rng=random.Random(seed)
    g=np.zeros((6,6),int)
    need=rt.copy();
    for r in range(6):
        for _ in range(rt[r]):
            c=rng.choice([c for c in range(6) if g[r,c]<3]);g[r,c]+=1
    def cost(g):
        d=np.abs(M@g.ravel()-R);colp=np.abs(g.sum(0)-ct).sum()
        return np.minimum(d,4).sum()*0.5+(d!=0).sum()+4*colp
    cur=cost(g);T=6.0
    for it in range(60000):
        r=rng.randrange(6);a,b=rng.sample(range(6),2)
        h=g.copy()
        if rng.random()<.6:
            r2=rng.randrange(6)
            if h[r,a]<1 or h[r,b]>2 or h[r2,a]>2 or h[r2,b]<1 or r2==r: continue
            h[r,a]-=1;h[r,b]+=1;h[r2,a]+=1;h[r2,b]-=1
        else:
            if h[r,a]<1 or h[r,b]>2:continue
            h[r,a]-=1;h[r,b]+=1
        c=cost(h)
        if c<cur or rng.random()<math.exp((cur-c)/T):g,cur=h,c
        T=max(.4,T*.9999)
        if (g.sum(0)==ct).all() and (M@g.ravel()!=R).sum()<=nf:return g
for s in range(60):
    g=anneal(s)
    if g is not None:break
bad=sorted(m['id'] for m,v in zip(j['measurements'],M@g.ravel()) if m['reading']!=v)
a1=''.join(map(str,g.ravel()))+'|'+','.join(bad);print(s,len(bad),a1)
# directory
card=B[1]['observations'][0]['json'];blocks={}
for ob in B[1]['observations'][1:]:
    d=base64.b64decode(ob['base64'])
    for fmt in 'AB':
        h=d[:8]
        if fmt=='A':par,o,L,crc=struct.unpack('<BBHI',h)
        else:crc,o,par,L=struct.unpack('>IBBH',h)
        if L!=len(d)-8:continue
        k=(par^(o*29))&255;p=bytes(x^k for x in d[8:])
        if len(p)%2:continue
        out=bytearray();ok=True
        for i in range(0,len(p),2):
            c,v=(p[i],p[i+1]) if fmt=='A' else (p[i+1],p[i])
            if c==0:ok=False;break
            out+=bytes([v])*c
        if not ok:continue
        prevb=0;pl=bytearray()
        for x in out:prevb^=x;pl.append(prevb)
        if zlib.crc32(pl)==crc:blocks[(par,o,crc)]=bytes(pl)
print('valid',len(blocks))
N=card['blocks']
def dfs(i,par,acc):
    if i==N:
        return acc if hashlib.sha256(acc).hexdigest()==card['archive_sha256'] else None
    for (p,o,c),pl in blocks.items():
        if p==par and o==i%8 and (i<N-1 or c==card['terminal_crc32']):
            r=dfs(i+1,c&255,acc+pl)
            if r:return r
arc=dfs(0,0,b'');a2=arc.decode();print(len(a2),a2[:300])
save(4,[a1,a2]);show(rec(5),700)
