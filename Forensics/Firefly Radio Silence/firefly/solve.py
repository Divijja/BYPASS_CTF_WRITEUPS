import sys,json,numpy as np,hashlib,hmac,zlib
d=open(sys.argv[1],'rb').read()
y=np.frombuffer(d[44:44+127360],'<i2').reshape(-1,2).astype(float)
cfg=json.loads(d[127412:127412+3911]);s=cfg['signal']
X=np.array(s['calibration'],float)
M=np.linalg.lstsq(X,y[:96],rcond=None)[0].T
print('M',M);M=np.round(M);print('resid',np.abs(y[:96]-X@M.T).max())
src=(y@np.linalg.inv(M).T)[:,0]
def tmpl(mode,k,t):
    c=np.floor(16*t).astype(int);p=2*np.pi
    if mode=='FSK':v=np.sin(p*(k+2)*t)
    elif mode=='QAM':v=((2*(k//4)-3)*np.sin(10*np.pi*t)+(2*(k%4)-3)*np.cos(10*np.pi*t))/6
    elif mode=='WALSH':v=1-2*np.array([bin(k&x).count('1')%2 for x in c])
    elif mode=='PPM':v=(c==k).astype(float)
    elif mode=='MULTI':v=sum((1 if k>>j&1 else -1)*np.sin(p*(j+3)*t) for j in range(4))/4
    elif mode=='PWM':v=np.where(c<=k,1.,-1.)
    elif mode=='PSK':v=np.sin(12*np.pi*t+p*k/16)
    elif mode=='CHIRP':v=np.sin(p*(3*t+(k+1)*t*t/2))
    return 1600*v
out=b''
for b in s['bursts']:
    a0,a1=b['frames'];L=b['symbol_frames'];assert (a1-a0)==16*L
    t=np.arange(L)/L;T=np.array([tmpl(b['mode'],k,t) for k in range(16)])
    obs=[];err=[]
    for i in range(16):
        e=((T-src[a0+i*L:a0+(i+1)*L])**2).mean(1);o=np.argsort(e)
        obs.append(int(o[0]));err.append((e[o[0]]**.5,e[o[1]]**.5))
    sol=[(a,c) for a in range(1,16,2) for c in range(16) if all((a*l+c)%16==obs[i] for i,l in enumerate(b['training']))]
    print(b['number'],b['mode'],sol,round(max(e[0] for e in err)),round(min(e[1] for e in err)))
    a,c=sol[0];ai=pow(a,-1,16)
    n=[ai*(o-c)%16 for o in obs[4:]]
    out+=bytes(n[i]*16+n[i+1] for i in range(0,12,2))
token=out.hex();print('token',token,out)
ar=cfg['archive']
i=d.index(b'bDAT',127404+8+3911);n=int.from_bytes(d[i+4:i+8],'little');ct=d[i+8:i+8+n]
key=hashlib.sha256(token.encode()).digest();nonce=bytes.fromhex(ar['nonce'])
ks=b''.join(hmac.new(key,nonce+j.to_bytes(4,'big'),hashlib.sha256).digest() for j in range(n//32+1))
pt=zlib.decompress(bytes(x^y_ for x,y_ in zip(ct,ks)))
print(len(pt),hashlib.sha256(pt).hexdigest()==ar['sha256'],pt[:200])
open('out/inner.wav','wb').write(pt)
