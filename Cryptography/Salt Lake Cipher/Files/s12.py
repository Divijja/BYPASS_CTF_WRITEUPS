from h import *; from lib import *
o=get(12)['observations'];p=o['p'];L,R=o['left'],o['right'];n=len(L[0])
rows=[[L[i][c] for i in range(len(L))]+[-R[i][c] for i in range(len(R))] for c in range(n)]
V=[[sum(v[i]*L[i][c] for i in range(len(L)))%p for c in range(n)] for v in null(rows,len(L)+len(R),p)]
r,piv=rref(V,n,p)
submit(12,r[:len(piv)])
