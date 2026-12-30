from lib import *
import itertools
x=load(4)['data']
def g(v,o):
    k,a,b,c=o
    if k=='CNOT': v^=((v>>a)&1)<<c   # CNOT a,b,c XORs c with a
    elif k=='TOFFOLI': v^=(((v>>a)&(v>>b))&1)<<c
    elif (v>>a)&1 and ((v>>b)^(v>>c))&1: v^=(1<<b)|(1<<c)
    return v
I=lambda l:sum(b<<i for i,b in enumerate(l))
P=[(I(a),I(b)) for a,b in x['probes']]
best=(99,None);S=[]
for p in itertools.permutations(x['operations']):
    bad=0
    for a,b in P:
        for o in p:a=g(a,o)
        if a!=b:
            bad+=1
            if bad>len(P)//3:break
    else: S.append((bad,p))
S.sort(key=lambda t:t[0])
print(len(P),len(S),S[0][0] if S else None)
done=set()
for bad,p in S:
    v=I(x['terminal'])
    for o in p[::-1]:v=g(v,o)
    res=[(v>>i)&1 for i in range(12)]
    if v in done: continue
    done.add(v)
    if dec(3,res):submit(4,res);break
else:print('no')
