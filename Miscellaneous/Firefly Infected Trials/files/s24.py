from lib import *
x=load(24)['data'];A,B=x['A'],x['B'];seen=set();res=[]
for i in range(len(A)):
    n=0
    while i not in seen:seen.add(i);i=B[A[i]];n+=1
    if n:res.append(n)
submit(24,sorted(res))
