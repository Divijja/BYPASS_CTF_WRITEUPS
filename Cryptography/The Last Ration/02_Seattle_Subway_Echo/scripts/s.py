import json,struct,numpy as np,hashlib,hmac,zlib
d=open('Seattle_Subway_Echo.wav','rb').read();C={};i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);C[t]=d[i+8:i+8+n];i+=8+n+(n&1)
cfg=json.loads(C[b'bCFG']);print(cfg['archive'],[k for k in cfg])
a=np.load('a.npy').astype(np.int64);tok=b''
for g in cfg['capture']['segments']:
    y=a[g['start_frame']:][:g['frames']]
    H=np.stack([y[0:14],y[20:34]],2);assert (H%100==0).all();H=H//100  # H[d][mic][src]
    assert not y[14:20].any() and not y[34:40].any()
    N=g['frames']-40;M=np.zeros((2*N,2*N))
    for t in range(N):
        for k in range(min(13,t)+1):M[2*t:2*t+2,2*(t-k):2*(t-k)+2]=H[k]
    Y=y[40:].ravel().astype(float)
    U,S,V=np.linalg.svd(M);r=(S>1e-9*S[0]).sum();x=V[:r].T@((U.T@Y)[:r]/S[:r]);null=V[r:]
    idx=np.array([4*k for k in range(14)]);xs=x.reshape(-1,2)
    amb=np.abs(null.reshape(-1,N,2)).max(0) if len(null) else np.zeros((N,2))
    v=xs[idx]/70
    print(g['segment'],'H0',H[0].tolist(),'det',round(np.linalg.det(H[0])),'rank',r,2*N,'cond',f'{S[0]/S[r-1]:.1e}','amb',amb[idx].max().round(3),'err',np.abs(v-v.round()).max().round(4),np.abs(M@x-Y).max().round(4),v.min(),v.max())
    if g['segment']==0:print(xs[:12].round(2).tolist())
    n=(v.round()+8).astype(int);
    if n.min()>=0 and n.max()<16: tok+=bytes(int(p*16+q) for p,q in n)
token=tok.hex();print(token)
A=cfg['archive'];key=hashlib.sha256(token.encode()).digest();c=C[b'bDAT'];no=bytes.fromhex(A['nonce'])
ks=b''.join(hmac.new(key,no+struct.pack('>I',j),hashlib.sha256).digest() for j in range(len(c)//32+1))
p=zlib.decompress((int.from_bytes(c,'big')^int.from_bytes(ks[:len(c)],'big')).to_bytes(len(c),'big'))
print(hashlib.sha256(p).hexdigest());open('arc','wb').write(p);print(len(p),p[:3000])
