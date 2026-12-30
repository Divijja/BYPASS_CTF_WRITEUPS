import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter
A,B=load(9);e=A['observations'][0]['json'];mp=[]
for j in range(8):
    c=sorted((sum((a>>k&1)^(b>>j&1)^m for a,b in e['probes']),k,m) for k in range(8) for m in(0,1));mp.append(c[0]);print(c[:2],end=' ')
nb=[]
for w in e['channel']:
    l=sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp));s=0
    for i in range(1,8):
        if l>>(i-1)&1:s^=i
    if s:l^=1<<(s-1)
    nb.append(sum((l>>(q-1)&1)<<(3-z) for z,q in enumerate((3,5,6,7))))
a1=''
for t in (bytes(a<<4|b for a,b in zip(nb[::2],nb[1::2])),bytes(b<<4|a for a,b in zip(nb[::2],nb[1::2]))):
    if hashlib.sha256(t).hexdigest()==e['answer_sha256']:a1=t.decode()
print(a1)
e=B['observations'][0]['json'];p=257;n=17;K=Counter()
circ=lambda v:[[v[(i-j)%n] for j in range(n)] for i in range(n)]
for x,y in e['probes']:
    s,N=solve(circ(x),y,p)
    if s and not N:K[tuple(s)]+=1
print(K.most_common(2));k=K.most_common(1)[0][0];o=[]
for t in e['target']:o+=solve(circ(k),t,p)[0]
a2=bytes(o).rstrip(b'\0');print(a2,hashlib.sha256(a2).hexdigest()==e['answer_sha256']);a2=a2.decode()
json.dump([a1,a2],open('a9.json','w'));print(unlock(10,[a1,a2]) is not None);show(10)
