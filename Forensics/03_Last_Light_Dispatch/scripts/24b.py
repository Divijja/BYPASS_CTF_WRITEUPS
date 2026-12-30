import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(24);g={o['name']:o for o in A['observations']};c=g['receiver-card.json']['json']
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float).reshape(-1,2)
R=wav('receiver.wav');D=R[:,0]-R[:,1];print(len(D))
f=1.025;LO=np.array(c['low_nominal_hz'])/f;HI=np.array(c['high_nominal_hz'])/f;F=np.r_[LO,HI]
t=np.arange(len(D));Z=np.array([np.r_[0,np.cumsum(D*np.exp(-2j*np.pi*q*t/8000))] for q in F])
ab=c['alphabet'];ns=6+c['payload_symbols']+7
def sym(a,b):
    m=abs(Z[:,b]-Z[:,a]);return ab[m[:4].argmax()*8+m[4:].argmax()]
def score(a,b):
    m=abs(Z[:,b]-Z[:,a]);return m[:4].max()+m[4:].max()
best=[]
for od in(0,1):
    L=[656 if (i%2==0)!=bool(od) else 820 for i in range(ns)]
    for st in range(0,1001):
        P=st+np.r_[0,np.cumsum(L)]
        if P[-1]>len(D):break
        s=''.join(sym(P[i],P[i+1]) for i in range(6))
        if s==c['sync']:
            m=''.join(sym(P[i],P[i+1]) for i in range(ns));v=0
            for ch in m[-7:]:v=v*32+ab.index(ch)
            if zlib.crc32(m[6:6+48].encode())==v:best.append((st,od,m));break
    if best:break
print(best);a1=best[0][2][6:54];a2=open('a24_2','rb').read().decode();fin(24,a1,a2)
