from PIL import Image
import numpy as np
from collections import Counter
I=Image.open('m.png');print(I.size,I.info);im=np.array(I.convert('RGB')).astype(int)
def mode(b): return Counter(map(tuple,b.reshape(-1,3).tolist())).most_common(1)[0][0]
at=[[mode(im[90+10*r:100+10*r,35+10*c:45+10*c]) for c in range(96)] for r in range(96)]
P={}
for i,n in enumerate('ABCDEF'):
    x0=1020+288*(i%3);y0=112+326*(i//3)
    P[n]=[[mode(np.concatenate([im[y0+25*r+1:y0+25*r+4,x0+25*c+1:x0+25*c+24].reshape(-1,3)])) for c in range(11)] for r in range(11)]
cols=Counter(sum(at,[]));print(cols);print(Counter(sum(sum(P.values(),[]),[])))
k=[c for c,_ in cols.most_common(7)]
q=lambda g:np.array([[int(np.argmin([sum(abs(a-b) for a,b in zip(c,z)) for z in k])) for c in r] for r in g])
A=q(at);np.save('atlas.npy',A)
for n in P:
    g=q(P[n]);np.save(n+'.npy',g);res=[]
    for t in range(8):
        h=np.rot90(g,t%4); h=h[:,::-1] if t>3 else h
        for s in (1,2,3):
          m=11*s
          for r in range(0,96-10*s):
            for c in range(0,96-10*s):
                w=A[r:r+10*s+1:s,c:c+10*s+1:s]
                # normalised by best colour permutation too
                res.append(((w==h).sum(),t,s,r,c))
    res.sort(reverse=True);print(n,[tuple(map(int,x)) for x in res[:7]])
