from h import *; from lib import *
o=get(43)['observations'];p=o['p'];R=o['rows'];n=o['positions']
v=solve([[int(k in (i,j)) for k in range(n)] for i,j,s in R],[s for _,_,s in R],p);submit(43,v)
