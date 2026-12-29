from chain import *; from util import *
A,B=load(20)['cryptograms']
o=obs(A)['observations.json'];w=o['width'];P=o['probes'];bit=lambda x,i:(x>>i)&1
F=[]
for i in range(w):
    found=[]
    for pr in (itertools.combinations(range(i),2) if i>=2 else [None]):
        M=[[1]+[bit(x,t) for t in range(i)] for x,y in P]
        v=[bit(y,i)^bit(x,i)^((bit(x,pr[0])&bit(x,pr[1])) if pr else 0) for x,y in P]
        s=solve(M,v,2)
        if s: found.append((s,pr))
    assert len(found)==1,(i,len(found));F.append(found[0])
out=b''
for y in o['target']:
    x=0
    for i,(s,pr) in enumerate(F):
        v=bit(y,i)^s[0]^(sum(s[1+t]&bit(x,t) for t in range(i))&1)^((bit(x,pr[0])&bit(x,pr[1])) if pr else 0)
        x|=v<<i
    out+=x.to_bytes(3,'little')
a1=out.rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json'];p=257
def run(a,b,S,xs,ys=None,dec=False):
    out=[]
    for i,v in enumerate(xs):
        if dec: x=(v-b-S)*pow(a,-1,p)%p;y=v;out.append(x)
        else:
            x=v;y=(a*x+b+S)%p;out.append(y)
            if ys and y!=ys[i]: return None
        S=(3*S+5*x+y)%p
    return out
X0,Y0=o['probes'][0]
for a in range(1,p):
    for b in range(1,p):
        S=(Y0[0]-a*X0[0]-b)%p
        if S and run(a,b,S,X0,Y0) and all(run(a,b,S,x,y) for x,y in o['probes']): sol=(a,b,S)
pt=run(*sol,o['target'],dec=True)
a2=bytes(v for v in pt if v<256).rstrip(b'\0').decode();print(sol,a2,sha(a2)==o['answer_sha256'])
submit(20,[a1,a2])
