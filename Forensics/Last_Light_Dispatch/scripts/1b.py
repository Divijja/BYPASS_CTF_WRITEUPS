import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
from collections import Counter
import itertools
A,B=load(1);e=A['observations'][0]['json'];S=e['states'];T=e['transition_cost'];E=e['emission_cost'];O=e['observations'];n=len(S)
f={j:(T[e['start']][j]+E[j][O[0]],S[j]) for j in range(n)}
for o in O[1:]:
    f={j:min((c+T[i][j]+E[j][o],p+S[j]) for i,(c,p) in f.items()) for j in range(n)}
c,p=f[e['terminal']];a1=f'{c}|{p}'
e=B['observations'][0]['json'];P=e['probes'];mp=[]
for j in range(7):
    c=Counter((k,x[k]^y[j]) for x,y in P for k in range(7)).most_common(1)[0][0];mp.append(c)
print(mp);o=b''
for r in e['target']:
    w=[None]*7
    for j,(k,m) in enumerate(mp):
        if r[j] is not None:w[k]=r[j]^m
    i=w.index(None);x=0
    for v in w:
        if v is not None:x^=v
    w[i]=x;o+=bytes(w[:6])
print(o,hashlib.sha256(o).hexdigest()==e['answer_sha256'])
fin(1,a1,o.decode())
