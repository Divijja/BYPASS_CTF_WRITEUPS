from h import *; from lib import *
o=get(5)['observations'];p=o['p'];t=o['traces'];e=[1]
for k in range(1,13):
    e.append(sum((-1)**(i-1)*e[k-i]*t[i-1] for i in range(1,k+1))*pow(k,-1,p)%p)
c=[(-1)**k*e[k]%p for k in range(12,-1,-1)]
r=[x for x in range(1,20000) if peval(c,x,p)==0];print(r)
submit(5,r)
