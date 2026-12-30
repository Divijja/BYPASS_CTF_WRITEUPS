import sys;sys.path.insert(0,'.')
from el import *
import random,numpy as np
from fractions import Fraction
A,B=load(3);c=A['observations'][0]['json'];r=A['observations'][1]['json'];T=c['trials'];random.seed(2)
X=np.array([t[0]+[1] for t in T],float);Y=np.array([t[1] for t in T],float)
while True:
    s=random.sample(range(len(T)),9)
    try:w=np.linalg.solve(X[s][:,1:],Y[s]-X[s][:,0])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6:
        w=np.r_[1,w.round()]
        if (X@w!=Y).sum()<=9:break
w=[int(v) for v in w];print(w)
y=r['samples'];n=len(y);a1=None
for k in range(n):
    h=list(r['history_oldest_first'])
    for i in range(n):
        v=y[(i+k)%n]-w[9]-sum(w[j]*h[-j] for j in range(1,9))
        if not 32<=v<127:break
        h.append(v)
    else:
        m=bytes(h[8:])
        if zlib.crc32(m)==r['message_crc32']:a1=m.decode()+'|'+','.join(map(str,w));print(k,a1)
e=B['observations'][0]['json'];W=e['weights'];S=sum(W);x=Fraction(int(e['tag_hex'],16),2**e['denominator_power']);o=''
for _ in range(e['length']):
    x*=S;q=0
    for ch,v in zip(e['alphabet'],W):
        if x<q+v:break
        q+=v
    o+=ch;x=(x-q)/v
print(o,zlib.crc32(o.encode())==e['crc32'])
json.dump([a1,o],open('a3.json','w'));print(unlock(4,[a1,o]) is not None);show(4)
