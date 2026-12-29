from h import *; from lib import *
o=get(15)['observations'];p=o['p'];A,B=o['A'],o['B'];n=17
mod=[-1%p,-1%p]+[0]*15+[1]
cols=[pdiv(pmul(A,[0]*k+[1],p)+[0]*(n-k),mod,p)[1] for k in range(n)]
submit(15,solve([[cols[k][i] for k in range(n)] for i in range(n)],B,p))
