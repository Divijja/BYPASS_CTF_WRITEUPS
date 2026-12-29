import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(20)
d=P[0][2]['observations.json'];p=int(d['p'])
E=[]
for b,y in d['calibration']:
    s=[e for e in range(1,65536,2) if pow(b,e,p)==y];assert len(s)==1;E+=s
a1=''.join(chr(pow(t,pow(E[j%8],-1,65536),p)) for j,t in enumerate(d['target']))
assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['observations.json'];W=d['weights'];S=int(d['sum']);C=int(d['check'])
half={}
def subsets(rng):
    for r in range(len(rng)+1):
        for c in itertools.combinations(rng,r): yield r,sum(W[i] for i in c),sum((i+1)**3 for i in c),c
for r,s,q,c in subsets(range(17)): half.setdefault((r,s,q),c)
for r,s,q,c in subsets(range(17,34)):
    k=(15-r,S-s,C-q)
    if k in half:
        a2=','.join(map(str,half[k]+c))
        if hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']: break
else: raise Exception
print(a1,a2);open('a20.txt','w').write(a1+'\n'+a2)
