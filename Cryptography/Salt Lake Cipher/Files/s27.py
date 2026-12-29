from h import *; from lib import *
o=get(27)['observations'];p=o['p'];F,Q,R=o['F'],o['Q'],o['R']
D=[(Q[i]-(R[i] if i<len(R) else 0))%p for i in range(len(Q))]
r=[x for x in range(p) if peval(F,x,p)==0 and peval(D,x,p)==0];print(len(r))
G=[1]
for x in r: G=pmul(G,[-x%p,1],p)
submit(27,G)
