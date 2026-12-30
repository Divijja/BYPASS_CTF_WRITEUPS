from lib import *
import base64,io,wave,numpy as np
G=files(18);O=G[0][1]['observations.json'];p=257
def enc(xs,a,b,S,dec=False):
    o=[]
    for x in xs:
        if dec:y=x;x=(y-b-S)*pow(a,-1,p)%p;o.append(x)
        else:y=(a*x+b+S)%p;o.append(y)
        S=(3*S+5*x+y)%p
    return o
sol=[]
x,y=O['probes'][0]
for a in range(1,p):
    for S in range(p):
        b=(y[0]-a*x[0]-S)%p
        if enc(x[:4],a,b,S)==y[:4]:
            e=sum(enc(u,a,b,S)!=v for u,v in O['probes'])
            if e<4:sol.append((e,a,b,S))
print(sol)
for _,a,b,S in sol:
    m=enc(O['target'],a,b,S,True)
    if max(m)<256 and chk(bytes(m).decode('latin1'),O):a1=bytes(m).decode();print(a1)
F=G[1][1];T=F['terminal-card.json']
def wav(n):
    w=wave.open(io.BytesIO(base64.b64decode(F[n]['base64'])));print(w.getparams());return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
tr,fs=wav('training.wav');mn,_=wav('recording.wav')
L=len(tr)//32;cl=L/T['nominal_training_samples'];f0=np.array(T['nominal_frequency_candidates'],float);print(L,cl)
def cum(s,c):
    t=np.arange(len(s));E=s*np.exp(-2j*np.pi*(f0/c)[:,None]*t/fs);return np.concatenate([np.zeros((len(f0),1)),np.cumsum(E,1)],1)
for c in(cl,1/cl,1):
    C=cum(tr,c);A=np.abs(C[:,L::L]-C[:,:-1:L])[:,:32]/L;so=np.sort(A,0);print('clk',c,so[-2].min(),so[-3].max())
C=cum(tr,cl);A=np.abs(C[:,L::L]-C[:,:-1:L])[:,:32];B={}
for i,ch in enumerate(T['training_symbols']):B[ch]=tuple(sorted(np.argsort(A[:,i])[-2:]))
print(len(set(B.values())),B)
al=T['alphabet'];lo=np.array([B[c][0] for c in al]);hi=np.array([B[c][1] for c in al]);C=cum(mn,cl);N=C.shape[1]-1
nz=np.nonzero(mn)[0];print('nz',nz[0],nz[-1],N)
n=6+64+7;res=[]
def sched(st,s,d,o):
    D=np.array([s+d*((i+o)&1) for i in range(n)]);return st+np.concatenate([[0],np.cumsum(D)])
def score(e):
    A=np.abs(C[:,e[1:]]-C[:,e[:-1]]);Q=A[lo]+A[hi];return Q
sy=[al.index(c) for c in T['sync']]
for d in T['actual_duration_delta_candidates']:
  for o in(0,1):
    for s in range(480,720,1):
      for st in range(0,601,20):
        e=sched(st,s,d,o)
        if e[-1]>N:continue
        Q=score(e);res.append((Q.max(0).sum()+Q[sy,range(6)].sum(),st,s,d,o))
res.sort(reverse=True);print(res[:5])
_,st,s,d,o=res[0]
_,st,s,d,o=max((lambda Q:(Q.max(0).sum(),a,b,d,o))(score(sched(a,b,d,o))) for a in range(max(0,st-20),st+21) for b in range(s-2,s+3) if sched(a,b,d,o)[-1]<=N)
Q=score(sched(st,s,d,o));k=Q.argmax(0);t=''.join(al[i] for i in k);print(st,s,d,o,t)
m=t[6:70];v=0
for i in k[70:]:v=v*32+int(i)
print(m,v==zlib.crc32(m.encode()),t[:6]==T['sync'])
f=[int(x) for x in f0];nxt(18,[a1,m+'|'+','.join(f'{f[a]}/{f[b]}' for a,b in zip(lo,hi))])
