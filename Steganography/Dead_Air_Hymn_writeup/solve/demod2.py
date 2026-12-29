import numpy as np
from load import load
x,ch=load()
FS=16384
FL=[697,770,852,941];FH=[1209,1336,1477,1633]
KP=["123A","456B","789C","*0#D"]
segs=[(400,20060),(20880,128160),(128960,193200),(194000,301280),(302000,409280),(410240,517760),(518400,626000),(626640,734160),(734560,841920)]
chans={'lo':x,'hi':x*(-1)**np.arange(len(x))}
def decode(y,a,L,n):
    out='';score=0;margin=[]
    for k in range(n):
        s=a+int(round(k*L));m=int(L*0.12)
        w=y[s+m:s+int(round(L))-m]
        t=np.arange(len(w))/FS
        idx=[]
        for F in (FL,FH):
            p=np.array([abs(np.dot(w,np.exp(-2j*np.pi*f*t))) for f in F])/len(w)
            i=p.argmax();idx.append(i);q=np.sort(p);score+=q[-1]-q[-2];margin.append(q[-1]/q[-2])
        out+=KP[idx[0]][idx[1]]
    return out,score/n,min(margin)
def edges(y,a,b):
    w=80
    r=np.array([np.sqrt(np.mean(y[i:i+w]**2)) for i in range(a-800,min(b+800,len(y)),10)])
    on=np.nonzero(r>2500)[0]
    return a-800+on[0]*10+40, a-800+on[-1]*10+40
for c,y in chans.items():
    print(c,'pilot',decode(y,*[400,1228.8,16]))
