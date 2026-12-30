import sys;sys.path.insert(0,'.')
from el import *
from collections import Counter
A,B=load(15);e=A['observations'][0]['json'];p=257;C=Counter()
for i,(x,y) in enumerate(e['probes']):
    for u,v in e['probes'][i+1:]:
        if (x[0]-u[0])%p:C[(y[0]-v[0])*pow(x[0]-u[0],-1,p)%p]+=1
print(C.most_common(2));a=C.most_common(1)[0][0];C=Counter()
for x,y in e['probes']:
    r=(y[0]-a*x[0])%p;q=(y[1]-a*x[1]-5*x[0]-y[0])%p;S=(q-r)*pow(2,-1,p)%p;C[(r-S)%p,S]+=1
print(C.most_common(2));b,S0=C.most_common(1)[0][0]
S=S0;bad=0
for x,y in e['probes']:
    S=S0
    for u,v in zip(x,y):
        z=(a*u+b+S)%p;bad+=z!=v;S=(3*S+5*u+z)%p
S=S0;o=[]
for y in e['target']:
    x=(y-b-S)*pow(a,-1,p)%p;o.append(x);S=(3*S+5*x+y)%p
a1=bytes(o).decode();print(bad,a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
print(B['specification']);cap=B['observations'][0]['json'];K=B['observations'][1]['json']
def enc(n):
    c=[0]*8;c[3],c[5],c[6],c[7]=n>>3&1,n>>2&1,n>>1&1,n&1;c[1]=c[3]^c[5]^c[7];c[2]=c[3]^c[6]^c[7];c[4]=c[5]^c[6]^c[7];return c[1:]
mp=[]
for j in range(7):
    c=sorted((sum(enc(n)[k]^m!=o[j] for n,o in K['training']),k,m) for k in range(7) for m in(0,1));print(c[:2],end='');mp.append(c[0][1:])
w=cap['word_count'];tag={t['tag']:t['actual_plane'] for t in K['plane_tags']};pl={tag[t]:cap['bits'][i*w:(i+1)*w] for i,t in enumerate(cap['planes'])}
nb=[]
for i in range(w):
    c=[0]*7
    for j,(k,m) in enumerate(mp):c[k]=int(pl[j][i])^m
    s=0
    for q in range(7):
        if c[q]:s^=q+1
    if s:c[s-1]^=1
    nb.append(c[2]*8+c[4]*4+c[5]*2+c[6])
m=bytes(x<<4|y for x,y in zip(nb[::2],nb[1::2]));print(m,zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big'))
a2=m[:-4].decode()+'|'+','.join(str(x[0]) for x in mp)+'|'+''.join(str(x[1]) for x in mp)
json.dump([a1,a2],open('a15.json','w'));print(unlock(16,[a1,a2]) is not None);show(16)
