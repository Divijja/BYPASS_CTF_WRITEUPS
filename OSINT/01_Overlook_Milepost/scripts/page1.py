import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np
sys.setrecursionlimit(10000)
j=json.load(open('n1.txt'));ev=j['evidence']
print([e['name'] for e in ev if not e['name'].startswith('tiles')])
T={}
for e in ev:
    if e['name'].startswith('tiles'):
        b=base64.b64decode(e['base64']);a=np.frombuffer(b[-1728:],np.uint8).reshape(24,24,3).astype(int)
        T[e['name'][6:-4]]=a
ids=list(T);print(len(ids))
def edges(a): return [a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
O=[(t,k,edges(np.rot90(T[t],-k))) for t in ids for k in range(4)]
dark=[[bool((x<=6).all()) for x in o[2]] for o in O]
E=np.array([o[2] for o in O]) # n,4,22,3
R=E[:,:,::-1]
H=np.array([[abs(E[i,1]-R[k,3]).sum() for k in range(len(O))] for i in range(len(O))])<=228
V=np.array([[abs(E[i,2]-R[k,0]).sum() for k in range(len(O))] for i in range(len(O))])<=228
N=7;sols=[];g=[]
def rec():
    p=len(g)
    if p==49: sols.append(list(g));return
    r,c=divmod(p,7);want=[r==0,c==6,r==6,c==0]
    used={O[i][0] for i in g}
    for i,o in enumerate(O):
        if o[0] in used or dark[i]!=want: continue
        if p==0 and o[0]!='U2YHRCFB':continue
        if c and not H[g[-1],i]:continue
        if r and not V[g[p-7],i]:continue
        g.append(i);rec();g.pop()
rec();print(len(sols))
for s in sols:
    a=','.join(f'{O[i][0]}:{O[i][1]}' for i in s);t=unlock(2,a)
    if t: open('a1','w').write(a);show(t);break
