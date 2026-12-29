import numpy as np, json, hashlib, hmac, zlib
exec(open('m.py').read().split("Dist=np.array")[0])
sols=json.load(open('../sols.json')); g=sols[7]
rec=json.load(open('../receipt.json','rb'))
ser=[int.from_bytes(S[n][2][:2],'big') for n in g]
cost=[[int.from_bytes(S[n][2][2+2*k:4+2*k],'big') for k in range(4)] for n in g]  # T L B R
def seam(a,ea,b,eb):
    d=S[g[a]][1][ea]+100*(S[g[a]][1][ea]>2)+S[g[b]][1][eb]+100*(S[g[b]][1][eb]>2)
    o=np.argsort(d); assert d[o[0]]<d[o[1]] or print('tie',a,b,d.tolist())
    return int(o[0])
E={}
for p in range(100):
    r,c=divmod(p,10)
    for down,q,ea,eb in ((0,p+1,3,1),(1,p+10,2,0)):
        if (c==9 and not down) or (r==9 and down): continue
        sid=seam(p,ea,q,eb)
        E[p,down]=(cost[p][ea]+cost[q][eb], (sid*(r+1)+3*(c+1)+(7 if down else 1))%11, ((ser[p]^ser[q])+sid*(c+1)+7*r)%7, sid, q)
INF=10**9
dp=np.full((1024,25,11,7),INF,np.int64); dp[0,0,0,0]=0
ch=[]
idx=np.arange(1024)
for p in range(100):
    c=p%10; bit=1<<c
    new=np.full_like(dp,INF); how=np.zeros(dp.shape,np.uint8)
    def put(masks_from,masks_to,val,code):
        cur=new[masks_to]; better=val<cur
        new[masks_to]=np.where(better,val,cur); how[masks_to]=np.where(better,code,how[masks_to])
    occ=idx[(idx&bit)!=0]; free=idx[(idx&bit)==0]
    put(occ,occ^bit,dp[occ],1)                      # already covered
    if (p,0) in E:
        f=free[(free&(bit<<1))==0]; w,m11,m7,_,_=E[p,0]
        put(f,f|(bit<<1),np.roll(np.roll(dp[f],m11,2),m7,3)+w,2)
    if (p,1) in E:
        w,m11,m7,_,_=E[p,1]
        v=np.full(dp[free].shape,INF,np.int64)
        v[:,1:]=np.roll(np.roll(dp[free][:,:-1],m11,2),m7,3)+w
        put(free,free|bit,v,3)
    dp=new; ch.append(how)
best=int(dp[0,24,7,3]); print('minimum',best,'expected',rec['minimum_cost'])
m,v,a,b=0,24,7,3; tiles=[]
for p in range(99,-1,-1):
    c=p%10; bit=1<<c; code=ch[p][m,v,a,b]
    if code==1: m|=bit
    else:
        down=int(code==3); w,m11,m7,sid,q=E[p,down]
        m&=~(bit<<1 if not down else bit); a=(a-m11)%11; b=(b-m7)%7; v-=down
        tiles.append([p//10,c,'D' if down else 'R',ser[p],ser[q],sid])
    assert code
tiles.reverse()
material=json.dumps(tiles,separators=(',',':')).encode()
key=hashlib.sha256(material).digest()
ct=bytes.fromhex(rec['sealed']['ciphertext'])
ks=b''.join(hmac.new(key,i.to_bytes(4,'big'),hashlib.sha256).digest() for i in range(len(ct)//32+1))
pt=bytes(x^y for x,y in zip(ct,ks))
print('tiles',len(tiles),'sha ok',hashlib.sha256(pt).hexdigest()==rec['sealed']['sha256'])
out=zlib.decompress(pt); open('../payload.bin','wb').write(out)
print(len(out)); print(out[:3000].decode('utf-8','replace').encode('ascii','backslashreplace').decode())
