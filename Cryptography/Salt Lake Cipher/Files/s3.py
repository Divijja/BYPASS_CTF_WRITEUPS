from h import *; from lib import *
o=get(3)['observations'];p=o['p']
F=bw(o['samples'],15,7,p)
assert F
l=F[15];i=pow(l,-1,p)
a=F[14]*i*pow(5,-1,p)%p
b=(F[13]*i-10*a*a)*pow(5,-1,p)%p
h=[0,b,a,1];g=[];c=F
while any(c):
    q,r=pdiv(c,h,p);assert not any(r[1:]);g.append(r[0]);c=q
submit(3,[h,g[:6]])
