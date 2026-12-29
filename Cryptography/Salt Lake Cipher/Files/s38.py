from h import *; from lib import *
o=get(38)['observations'];p=o['p'];P,Q=o['P'],o['Q']
c=[s for s in range(p) if all(P[i]*pow(s,i,p)%p==Q[i] for i in range(len(P)))];print(c)
submit(38,[c[0],[peval(P,c[0]*i%p,p) for i in range(1,8)]])
