import sys,io,wave;sys.path.insert(0,'.')
from lib import *
import numpy as np
P=load(28)
D=P[0][2];c=D['receiver-card.json']
def wav(b):
    w=wave.open(io.BytesIO(b));a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2);return a[:,0]-a[:,1],w.getframerate()
p,fs=wav(D['pilot.wav']);nz=np.nonzero(abs(p)>0)[0]
segs=[];a=nz[0];b=a
for i in nz[1:]:
    if i-b>8: segs.append((a,b));a=i
    b=i
segs.append((a,b));print(fs,len(p),segs,c)
L=[b-a+1 for a,b in segs];nom=[int(v) for v in c['nominal_pilot_samples']]
r=sum(L)/sum(nom);print([l/n for l,n in zip(L,nom)],r)
sig,fs=wav(D['receiver.wav']);al=c['alphabet']
lo=[int(v)/r for v in c['low_nominal_hz']];hi=[int(v)/r for v in c['high_nominal_hz']]
durs=[n*r for n in nom];t=np.arange(len(sig))
def cum(f): return np.concatenate([[0],np.cumsum(sig*np.exp(-2j*np.pi*f*t/fs))])
CL=np.array([cum(f) for f in lo]);CH=np.array([cum(f) for f in hi])
s0,s1=[int(v) for v in c['start_interval']];best=[]
for order in((0,1),(1,0)):
    off=np.concatenate([[0],np.cumsum([durs[order[i%2]] for i in range(61)])])
    for st in range(s0,s1+1):
        e=np.round(st+off).astype(int)
        if e[-1]>len(sig)+20: continue
        e=np.minimum(e,len(sig));n=np.diff(e)
        El=np.abs(CL[:,e[1:]]-CL[:,e[:-1]])/n;Eh=np.abs(CH[:,e[1:]]-CH[:,e[:-1]])/n
        sc=El.max(0).sum()+Eh.max(0).sum()
        s=''.join(al[i*8+j] for i,j in zip(El.argmax(0),Eh.argmax(0)))
        best.append((sc,st,order,s))
best.sort(reverse=True)
a1=None
for sc,st,order,s in best:
    msg=s[6:54];v=0
    for ch in s[54:]: v=v*32+al.index(ch)
    if s[:6]==c['sync'] and zlib.crc32(msg.encode())==v: a1=msg;print(st,order,msg);break
assert a1,best[:3]
d=P[1][2]['observations.json']
T=[]
for j in range(32):
    n,i,m=min((sum(((x>>i&1)^m)!=(y>>j&1) for x,y in d['probes']),i,m) for i in range(32) for m in(0,1));T.append((i,m))
assert len({i for i,m in T})==32
out=b''
for y in d['target']:
    x=0
    for j,(i,m) in enumerate(T): x|=((y>>j&1)^m)<<i
    out+=struct.pack('<I',x)
assert hashlib.sha256(out).hexdigest()==d['answer_sha256']
open('a28.txt','w').write(a1+'\n'+out.decode())
