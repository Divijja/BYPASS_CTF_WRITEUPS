from h import *; from lib import *
o=get(30)['observations'];p=o['p'];R=o['rows']
F=solve([[pow(r[0],j,p) for j in range(4)] for r in R],[r[1] for r in R],p);assert F
c=[(a,b) for a in range(p) for b in [(o['first_relabel']-a*R[0][0])%p] if all(peval(F,(a*x+b)%p,p)==z for x,_,z in R)]
print(c);submit(30,[c[0][0],c[0][1],F])
