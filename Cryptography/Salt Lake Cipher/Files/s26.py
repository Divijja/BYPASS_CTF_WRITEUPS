from h import *; from lib import *
o=get(26)['observations'];p=o['p'];P,Q=o['P'],o['Q']
c=[s for s in range(p) if all(peval(Q,t,p)==peval(P,(t+s)%p,p) for t in range(p))];print(c)
s=c[0];submit(26,[s,peval(P,s,p),peval(P,2*s%p,p),peval(Q,1,p)])
