from common import *
import numpy as np,wave,io
R=load(6);C=obs(R[0],'terminal-card.json')
def rd(n):
    w=wave.open(io.BytesIO(base64.b64decode(obs(R[0],n))));return w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
r,tr=rd('training.wav');_,x=rd('recording.wav')
nz=np.nonzero(np.abs(tr)>100)[0];print(r,len(tr),nz[0],nz[-1],len(x))
sc=(nz[-1]+1-nz[0])/(32*640);print('scale',sc)
d0=round(640*sc);A=C['alphabet'];N=C['nominal_frequency_candidates']
def cum(sig,f): return np.concatenate([[0],np.cumsum(sig*np.exp(-2j*np.pi*f/sc*np.arange(len(sig))/r))])
T=[cum(tr,f) for f in N];X=[cum(x,f) for f in N];book={};inv={}
for i,s in enumerate(C['training_symbols']):
    a=nz[0]+i*d0;m=[abs(c[a+d0-10]-c[a+10]) for c in T];o=np.argsort(m)[::-1]
    pair=tuple(sorted((N[o[0]],N[o[1]])));assert pair not in inv,(pair);book[s]=pair;inv[pair]=s
def sym(a,b):
    m=[abs(c[b]-c[a]) for c in X];o=np.argsort(m)[::-1];return inv.get(tuple(sorted((N[o[0]],N[o[1]]))),'?')
def run():
    for delta in C['actual_duration_delta_candidates']:
        for short in (d0,d0-delta,d0-delta//2,round(d0-delta*sc/2),d0-round(delta*sc)):
            for ds in (delta,round(delta*sc)):
                for dur in ((short,short+ds),(short+ds,short)):
                    for t0 in range(C['start_interval'][0],C['start_interval'][1]+1,4):
                        t=t0;s=''
                        for i in range(77):
                            d=dur[i%2]
                            if t+d>len(x):break
                            s+=sym(t+40,t+d-40)
                            if i<6 and s[i]!=C['sync'][i]: break
                            t+=d
                        if len(s)==77 and '?' not in s:
                            v=0
                            for ch in s[70:]: v=v*32+A.index(ch)
                            if zlib.crc32(s[6:70].encode())==v: print(delta,dur,t0,t);return s[6:70]
msg=run();print(msg)
a1=msg+'|'+','.join(f'{book[s][0]}/{book[s][1]}' for s in A)
C=obs(R[1],'card.json');lanes=[base64.b64decode(obs(R[1],f'lanes/{i}.bin')) for i in range(8)]
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in C['calibration']]
mp=[]
for j in range(8):
    g=[]
    for i in range(8):
        m,c=collections.Counter(a[i]^b[j] for a,b in cal).most_common(1)[0]
        if c>=len(cal)-4: g.append((i,m))
    assert len(g)==1,g;mp.append(g[0])
out=bytearray(8*len(lanes[0]))
for j,(i,m) in enumerate(mp):
    for w,v in enumerate(lanes[j]): out[8*w+i]=v^m
out=bytes(out[:C['size']]);print(hashlib.sha256(out).hexdigest()==C['archive_sha256'])
a2=out[256:304].decode();print(a2)
advance(6,[a1,a2])
