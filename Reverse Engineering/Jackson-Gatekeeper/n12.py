from lib import *
import numpy as np
from scipy.optimize import linear_sum_assignment
E=load(12,open('a11').read())['observations.json'];Q=E['probes'];n=len(Q)
S=np.zeros((32,32),int);M=np.zeros((32,32),int)
for j in range(32):
    for k in range(32):
        d=sum(((x>>k)^(y>>j))&1 for x,y in Q);M[j,k]=int(d>n/2);S[j,k]=max(d,n-d)
_,perm=linear_sum_assignment(S,maximize=True)
msg=b''
for y in E['target']:
    x=0
    for j,k in enumerate(perm): x|=(((y>>j)&1)^int(M[j,k]))<<int(k)
    msg+=int(x).to_bytes(4,'little')
w=msg.decode();print(n,w,hashlib.sha256(msg).hexdigest()==E['answer_sha256']);open('a12','w').write(w);show(13,w)
