from lib import *
from collections import Counter
import random
G=files(8);O=G[0][1]['loom.json'];w=O['width'];MK=(1<<w)-1
rr=lambda x,k:((x>>k)|(x<<(w-k)))&MK if k else x
def F(R,b):
    l=rr(b,w-1);r=rr(b,1);o=0 # left neighbour = bit i-1
    for q in range(8):
        if R>>q&1:o|=(l if q&4 else ~l)&(b if q&2 else ~b)&(r if q&1 else ~r)
    return o&MK
S1=[]
for R in range(256):
    ks=set(range(w))
    for c in O['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']):a,b=b,a^F(R,b)
        e=c['exported'];ks={k for k in ks if rr(a,k)==e[0] and rr(b,k)==e[1]}
        if not ks:break
    for k in ks:S1.append((R,k))
print(S1);alts=[]
for R,k in S1:
    a,b=[rr(x,(w-k)%w) for x in O['exported_terminal']]
    for _ in range(O['main_steps']):a,b=b^F(R,a),a
    alts+=[f'{R},{k},{a},{b}',f'{R},{(w-k)%w},{a},{b}']
O=G[1][1]['calibration.json'];Q=G[1][1]['capture.json'];p=31
C=[Counter(c['canonical'].index(c['exported'][j]) for c in O['channel_labels'] if c['exported'][j] in c['canonical']).most_common(1)[0][0] for j in range(6)]
print(C)
def can(e):
    r=[0]*6
    for j in range(6):r[C[j]]=e[j]
    return r
sm=[(s['id'],s['stimulus'],can(s['exported'])) for s in O['samples']]
while 1:
    s=random.sample(sm,7);X=solvep([a[1]+[1] for a in s],[a[2] for a in s],p)
    if not X:continue
    bad=[i for i,a,b in sm if [sum(u*X[k][j] for k,u in enumerate(a+[1]))%p for j in range(6)]!=b]
    if len(bad)<=9:break
At=[[X[k][j] for k in range(6)] for j in range(6)];pv=Q['initial_feedback'];m=''
for t in Q['blocks']:
    t=can(t);x=[q[0] for q in solvep(At,[[(t[j]-X[6][j])%p] for j in range(6)],p)]
    m+=''.join((Q['alphabet']+'?')[(u-v)%p] for u,v in zip(x,pv));pv=t
print(m,bad)
c=[m]+[m.rstrip('A')]
print([zlib.crc32(x.encode())==Q['crc32'] for x in c])
nxtalt(8,[alts,[m+'|'+','.join(sorted(bad))]])
