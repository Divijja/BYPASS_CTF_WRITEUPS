from lib import *
W=load(21)['data']['spectrum'];r=[]
for x in range(128):
    s=sum(w*(-1)**(bin(x&m).count('1')) for m,w in enumerate(W))//128
    assert s in(1,-1);r.append(0 if s==1 else 1)
submit(21,r)
