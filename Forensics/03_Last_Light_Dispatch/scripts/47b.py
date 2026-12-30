import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(47);e=A['observations'][0]['json'];a1=None
for hi in(1,0):
    sp=(lambda w:(w>>4,w&15)) if hi else (lambda w:(w&15,w>>4))
    jn=(lambda L,R:L<<4|R) if hi else (lambda L,R:R<<4|L)
    F={};G={};ok=True
    for x,y in e['probes']:
        L,R=sp(x);L2,R2=sp(y)
        if F.setdefault(R,L^L2)!=L^L2 or G.setdefault(L2,R^R2)!=R^R2:ok=False
    if not ok:continue
    try:
        m=bytes(jn(L2^F[R2^G[L2]],R2^G[L2]) for L2,R2 in map(sp,e['target']))
    except KeyError as k:print('missing',k);continue
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a1=m.decode()
print(a1);fin(47,a1,knap3(B['observations'][0]['json']))
