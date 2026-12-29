from lib import *
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
E=load(4,open('a3').read())['projection.json'];M=E['measurements'];m=len(M);K=E['faults']
A=[];lo=[];hi=[];nv=36+m
for i in range(6):
    for idx,t in (([i*6+j for j in range(6)],E['row_totals'][i]),([j*6+i for j in range(6)],E['column_totals'][i])):
        r=np.zeros(nv);r[idx]=1;A.append(r);lo.append(t);hi.append(t)
for k,q in enumerate(M):
    r=np.zeros(nv);r[:36]=q['mask']
    for sg,l,h in ((200,-np.inf,q['reading']),(-200,q['reading'],np.inf)):
        s=r.copy();s[36+k]=-sg;A.append(s);lo.append(l);hi.append(h)
s=np.zeros(nv);s[36:]=1;A.append(s);lo.append(0);hi.append(K)
def solve():
    res=milp(np.zeros(nv),constraints=LinearConstraint(np.array(A),lo,hi),integrality=np.ones(nv),bounds=Bounds(0,[3]*36+[1]*m));assert res.status==0
    return np.round(res.x[:36]).astype(int)
g=solve()
bad=[q['id'] for q in M if np.dot(q['mask'],g)!=q['reading']]
a4=''.join(map(str,g))+'|'+','.join(sorted(bad));print(m,len(bad),a4);open('a4','w').write(a4);show(5,a4)
