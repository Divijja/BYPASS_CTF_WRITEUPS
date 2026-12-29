from h import *; from lib import *
o=get(18)['observations'];p=o['p'];F=o['F'];N=19
def comp(G):
    r=[0]*N;pw=[1]+[0]*(N-1)
    for c in F:
        r=[(a+c*b)%p for a,b in zip(r,pw)];pw=pmul(pw,G,p)[:N]
    return r
G=[0]*N;inv=pow(F[1],-1,p)
for k in range(1,N):
    G[k]=(G[k]+((1 if k==1 else 0)-comp(G)[k])*inv)%p
assert comp(G)==[0,1]+[0]*17
submit(18,G)
