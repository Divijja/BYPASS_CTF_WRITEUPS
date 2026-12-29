from chain import *; from util import *
A,B=load(38)['cryptograms']
o=obs(A)['observations.json'];x=0;M=1
for p,s,pr,a,b,q,c in o['rows']:
    cand=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v)%p==q and (v**3+3*v+5)%p==c]
    assert len(cand)==1,cand
    x+=M*((cand[0]-x)*pow(M,-1,p)%p);M*=p
a1=str(x);print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json']
for hi in (True,False):
    F={};G={};ok=True
    split=lambda w:(w>>4,w&15) if hi else (w&15,w>>4)
    for i,y in o['probes']:
        L,R=split(i);L2,R2=split(y)
        if F.setdefault(R,L^L2)!=L^L2 or G.setdefault(L2,R^R2)!=R^R2: ok=False;break
    if not ok: continue
    out=[]
    for y in o['target']:
        L2,R2=split(y);R=R2^G[L2];L=L2^F[R];out.append((L<<4|R) if hi else (R<<4|L))
    a2=bytes(out).rstrip(b'\0').decode('latin1');print(a2,sha(a2)==o['answer_sha256'])
    if sha(a2)==o['answer_sha256']: break
submit(38,[a1,a2])
