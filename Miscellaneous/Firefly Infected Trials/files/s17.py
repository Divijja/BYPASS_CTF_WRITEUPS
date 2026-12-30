from lib import *
import random,numpy as np
x=load(17)['data'];C=x['calibration']
A=np.array([r[0]+[1] for r in C],float);Y=np.array([r[1] for r in C],float)
print(len(C));res=[];random.seed(1)
for j in range(Y.shape[1]):
    for it in range(20000):
        idx=random.sample(range(len(C)),10)
        try:w=np.linalg.solve(A[idx],Y[idx,j])
        except np.linalg.LinAlgError:continue
        wr=np.rint(w)
        if np.abs(w-wr).max()>1e-6:continue
        bad=int((np.abs(A@wr-Y[:,j])>0.5).sum())
        if bad<=12:print(j,bad,it);res.append([int(k) for k in wr]);break
    else:print('fail',j)
submit(17,res)
