from h import *; from lib import *
o=get(24)['observations'];p=o['p'];R=o['rows'];i,v=o['B_anchor']
A=solve([[pow(x,j,p) for j in range(8)] for x,_,_ in R],[a for _,a,_ in R],p)
C=bw([(x,c) for x,_,c in R],7,6,p)
C=(C+[0]*8)[:8]
k=(C[i]-v)*pow(A[i],-1,p)%p
B=[(c-k*a)%p for c,a in zip(C,A)]
submit(24,[k,A,B])
