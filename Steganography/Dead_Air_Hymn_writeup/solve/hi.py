exec(open('demod2.py').read().split('for c,y in chans.items():')[0])
X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/8000)
def band(a,b): Z=X.copy();Z[(f<a)|(f>b)]=0;return np.fft.irfft(Z,len(x))
sgn=(-1)**np.arange(len(x))
chans={'lo':band(250,950),'hi':band(3100,3750)*sgn}
pil,sc,mm=decode(chans['hi'],400,1228.8,16);print('pilot',pil,mm,len(set(pil)))
import json
out={}
for c,y in chans.items():
    out[c]=[]
    for a,b in segs:
        res=[]
        for a2 in (a,a-40,a+40,a-80,a+80):
          for n in range(int((b-a)/1240),int((b-a)/975)+2):
            L=(b-a)/n
            if 975<=L<=1236 and b+80<len(y):
                o,sc,m=decode(y,a2,L,n);res.append((sc,m,L,n,a2,o))
        res.sort(reverse=True)
        sc,m,L,n,a2,o=res[0]
        print(c,a,round(L,1),n,a2-a,round(sc),round(m,2))
        print(o)
        out[c].append(o)
json.dump({'pilot':pil,'out':out},open('sym.json','w'))
