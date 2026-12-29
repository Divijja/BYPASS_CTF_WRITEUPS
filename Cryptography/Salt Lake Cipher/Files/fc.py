import json,random,zlib
from lib import *
from sympy.ntheory import sqrt_mod
p=65539
j=json.load(open('archive/restored.json'))
def fit(pairs):  # robust affine v = c*u+d
    best=(0,None)
    for i in range(len(pairs)):
        for k in range(i+1,len(pairs)):
            (u1,v1),(u2,v2)=pairs[i],pairs[k]
            if u1==u2: continue
            c=(v2-v1)*pow(u2-u1,-1,p)%p;d=(v1-c*u1)%p
            g=sum((c*u+d-v)%p==0 for u,v in pairs)
            if g>best[0]: best=(g,(c,d))
    return best
def bwmax(s,deg):
    for e in range((len(s)-deg-1)//2,-1,-1):
        f=bw(s,deg,e,p)
        if f is not None:
            bad=sum(peval(f,x,p)!=y for x,y in s)
            if bad<=e: return (f+[0]*(deg+1))[:deg+1],bad
    return None
streams=[]
for si,s in enumerate(j['streams']):
    R=s['calibration']
    gt,(al,be)=fit([(r[0],r[1]) for r in R]); ge,(c,d)=fit([(r[2],r[3]) for r in R])
    print('stream',si,'tag fit',gt,al,be,'export fit',ge,c,d)
    ia=pow(al,-1,p);ic=pow(c,-1,p)
    pts=[((t-be)*ia%p,(u-d)*ic%p,(v-d)*ic%p) for t,u,v in s['samples']]
    Sm=bwmax([(x,u) for x,u,v in pts],9);Pr=bwmax([(x,v) for x,u,v in pts],18)
    print(' sum',Sm and Sm[1],'prod',Pr and Pr[1])
    if not (Sm and Pr): continue
    S,P=Sm[0],Pr[0]
    Dl=[(a-4*b)%p for a,b in zip(pmul(S,S,p),P)]
    low=next(i for i,v in enumerate(Dl) if v);h2=low//2
    r0=min(sqrt_mod(Dl[low],p,True));D=[0]*10;D[h2]=r0
    for k in range(1,10-h2):
        acc=sum(D[h2+i]*D[h2+k-i] for i in range(1,k))
        D[h2+k]=(Dl[low+k]-acc)*pow(2*r0,-1,p)%p
    assert pmul(D,D,p)==Dl
    inv2=pow(2,-1,p)
    A=[(a+b)*inv2%p for a,b in zip(S,D)];B=[(a-b)*inv2%p for a,b in zip(S,D)]
    print(' A',A);print(' B',B)
    streams.append((A,B))
json.dump(streams,open('polys.json','w'))
