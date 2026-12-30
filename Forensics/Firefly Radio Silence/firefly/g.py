import numpy as np
d=open('out/inner.wav','rb').read()
x=np.frombuffer(d[308:308+1685720],'<i2').reshape(-1,2).astype(float)
m=x.mean(1)
q=np.array([np.abs(m[max(i-20,0):i+20]).max() for i in range(len(m))])<2500
e=np.flatnonzero(np.diff(q.astype(int)))+1
b=np.r_[0,e,len(m)]
g=[(int(a),int(c)) for a,c in zip(b[:-1],b[1:]) if q[a] and c-a>60]
print(g)
segs=[(g[i][1],g[i+1][0]) for i in range(len(g)-1)]
for s,t in segs: print(s,t,t-s,(t-s)/480,(t-s)/600)
F=np.array([697,770,852,941,1209,1336,1477,1633])
def det(a,L):
    seg=m[int(a+L*.12):int(a+L*.88)]; n=np.arange(len(seg))
    p=np.abs(np.exp(-2j*np.pi*np.outer(F,n)/8000)@seg)
    r=p[:4].argmax();c=p[4:].argmax()
    o=np.sort(p[:4]),np.sort(p[4:])
    return int(r*4+c), min(o[0][-1]/o[0][-2],o[1][-1]/o[1][-2])
pil=[det(segs[0][0]+i*600,600) for i in range(16)]
print('pilot',pil)
mp={k:'0123456789ABCDEF'[i] for i,(k,_) in enumerate(pil)}
for s,t in segs[1:]:
    N=round((t-s)/480);L=(t-s)/N
    r=[det(s+i*L,L) for i in range(N)]
    print(N,round(min(c for _,c in r),2),''.join(mp[k] for k,_ in r))
