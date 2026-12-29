from h import *
o=get(23)['observations'];p=o['p'];c=o['polynomial']
from lib import *
r=sorted([b0,b1,1] for b0 in range(p) for b1 in range(p)
  if all((x*x+b1*x+b0)%p for x in range(p)) and not any(pdiv(c,[b0,b1,1],p)[1]))
print(r);submit(23,r)
