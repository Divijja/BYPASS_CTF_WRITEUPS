from chain import *
import base64,numpy as np,random,io,wave
B=rec(5)
o={x['name']:x for x in B[0]['observations']};card=o['receiver-card.json']['json']
def rd(n):
    w=wave.open(io.BytesIO(base64.b64decode(o[n]['base64'])))
    x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)
    return (x[:,0]-x[:,1])/2,w.getframerate()
p,fs=rd('pilot.wav');m,_=rd('receiver.wav')
nz=np.flatnonzero(np.abs(p)>np.abs(p).max()*.05)
br=np.flatnonzero(np.diff(nz)>40);st=np.r_[nz[0],nz[br+1]];en=np.r_[nz[br],nz[-1]]+1
print('pilot bursts',list(zip(st,en,en-st)),len(p),len(m),fs)
dur=(en-st);ratio=dur/np.array(card['nominal_pilot_samples']);print(ratio)

al=card['alphabet'];low=np.array(card['low_nominal_hz'])/1.025;hi=np.array(card['high_nominal_hz'])/1.025
def mats(L):
    n=np.arange(L)
    return np.exp(-2j*np.pi*np.outer(low,n)/fs),np.exp(-2j*np.pi*np.outer(hi,n)/fs)
W={L:mats(L) for L in (656,820)}
def dec(s,first):
    a=s;sc=0;out=''
    for i in range(61):
        L=(656,820)[(i+first)%2];seg=m[a:a+L]
        if len(seg)<L:return 0,''
        l=np.abs(W[L][0]@seg);h=np.abs(W[L][1]@seg);sc+=(l.max()+h.max())
        out+=al[l.argmax()*8+h.argmax()];a+=L
    return sc,out
best=max((dec(s,f)[0],s,f) for s in range(0,1001,4) for f in (0,1))
best=max((dec(s,best[2])[0],s,best[2]) for s in range(max(0,best[1]-6),best[1]+7))
t=dec(best[1],best[2])[1];print(best[1:],t)
msg=t[6:54];chk=0
for c in t[54:]:chk=chk*32+al.index(c)
print(t[:6]==card['sync'],chk==zlib.crc32(msg.encode()));a1=msg
# kernel
o={x['name']:x['json'] for x in B[1]['observations']}
cal=o['impulse-calibration.json'];X=np.array([t[0] for t in cal['trials']],float);y=np.array([t[1] for t in cal['trials']],float)
A=np.c_[X[:,1:],np.ones(len(X))];yy=y-X[:,0]
rng=random.Random(1)
while True:
    idx=rng.sample(range(len(X)),9)
    try:c=np.rint(np.linalg.solve(A[idx],yy[idx]))
    except np.linalg.LinAlgError:continue
    if (np.abs(A@c-yy)>.5).sum()<=cal['faults']:break
coef=[1]+[int(v) for v in c[:8]];bias=int(c[8]);print(coef,bias)
ring=o['shuffled-ring.json'];sm=ring['samples']
for r in range(len(sm)):
    s=sm[r:]+sm[:r];h=list(ring['history_oldest_first']);ok=True
    for v in s:
        x=v-bias-sum(coef[k]*h[-k] for k in range(1,9))
        if not 9<=x<127:ok=False;break
        h.append(x)
    if ok and zlib.crc32(bytes(h[8:]))==ring['message_crc32']:
        a2=bytes(h[8:]).decode()+'|'+','.join(map(str,coef+[bias]));print(r,a2)
save(5,[a1,a2]);show(rec(6),900)
