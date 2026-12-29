from h import *; from lib import *
o=get(39)['observations'];p=o['p'];t=o['t']
c=solve([[pow(x,j,p) for j in range(8)] for x in range(8)],o['values'],p)
submit(39,[peval(c,t,p),peval([i*c[i]%p for i in range(1,8)],t,p),sum(a*b for a,b in zip(o['weights'],c))%p])
