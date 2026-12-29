from h import *; from lib import *
o=get(35)['observations'];p=o['p'];m=o['moments']
c=solve([m[i:i+7] for i in range(7)],[-m[i+7]%p for i in range(7)],p)
r=[x for x in range(p) if peval(c+[1],x,p)==0];assert len(r)==7
w=solve([[pow(x,k,p) for x in r] for k in range(14)],m,p)
submit(35,[[x,y] for x,y in zip(r,w)])
