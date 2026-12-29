from lib import *
P=load(1)
# plates
d=P[0][2]; card=d['plate-card.json']; cols=[tuple(c) for c in card['fiducial_bgr']]
frames={}
for n in range(4):
    e=bmp(d['plate-%d-exposed.bmp'%n]); r=bmp(d['plate-%d-reference.bmp'%n])
    H,W=len(r),len(r[0])
    pts=[{(x,y) for y in range(H) for x in range(W) if r[y][x]==c} for c in cols]
    def cents(s):
        s=set(s); res=[]
        while s:
            st=[s.pop()]; comp=[]
            while st:
                a,b=st.pop(); comp.append((a,b))
                for dx in (-1,0,1):
                    for dy in (-1,0,1):
                        q=(a+dx,b+dy)
                        if q in s: s.remove(q); st.append(q)
            res.append((round(sum(p[0] for p in comp)/len(comp)),round(sum(p[1] for p in comp)/len(comp))))
        return res
    C=[cents(p) for p in pts]
    for o,a,b in itertools.product(*C):
        u=(a[0]-o[0],a[1]-o[1]); v=(b[0]-o[0],b[1]-o[1])
        if not((u[0]==0)!=(u[1]==0) and u[0]*v[0]+u[1]*v[1]==0 and abs(u[0])+abs(u[1])==abs(v[0])+abs(v[1])): continue
        pos=[(o[0]+x*u[0]+y*v[0],o[1]+x*u[1]+y*v[1],x,y) for y in range(1,16) for x in range(1,16)]
        if not all(0<=p<W and 0<=q<H for p,q,_,_ in pos): continue
        for c in range(3):
            bits=[(e[q][p][(x+2*y+c)%3]^r[q][p][(x+2*y+c)%3])&1 for p,q,x,y in pos]
            f=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
            if zlib.crc32(f[:22])==struct.unpack('>I',f[22:])[0]:
                print(n,f[0],f[1],f[2:22]); frames[f]=1
for p in itertools.permutations(frames,3):
    if [f[0] for f in p]==[0,1,2]:
        m=b''.join(f[2:22] for f in p)
        if zlib.crc32(m)==card['combined_crc32']: a1=m.decode()
d=P[1][2]['observations.json']
S={}
for st,k,fr in d['records']:
    for i in range(16): 
        v=fr[(i-k)%16]; q=(st+i)%101; assert S.get(q,v)==v; S[q]=v
a2=','.join(str(S[i]) for i in d['indices'])
assert hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']
ans=a1+'\n'+a2; open('a1.txt','w').write(ans); print(ans)
