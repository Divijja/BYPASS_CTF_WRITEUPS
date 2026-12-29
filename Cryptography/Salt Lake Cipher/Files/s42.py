from h import *; from lib import *
o=get(42)['observations'];p=o['p'];R=o['rows']
F=solve([[pow(r[0],j,p) for j in range(7)] for r in R],[r[1] for r in R],p);assert F
(x1,u1),(x2,u2)=o['anchors'];b=(u2-u1)*pow(x2-x1,-1,p)%p;a=(u1-b*x1)%p
ok=sum(peval(F,(a+b*x)%p,p)==z for x,_,z in R);print(a,b,ok,len(R))
submit(42,[a,b,[peval(F,(a+b*q)%p,p) for q in o['query']]])
