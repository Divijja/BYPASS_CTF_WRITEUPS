from lib import *
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
c=load(4)
def ham(n):
    w=[0]*7
    for p,s in zip((3,5,6,7),(3,2,1,0)):w[p-1]=n>>s&1
    for q in (1,2,4):w[q-1]=sum(w[i-1] for i in range(1,8) if i&q and i!=q)&1
    return w
cap=ob(c[0],0);cal=ob(c[0],1);tr=cal['training']
perm=[];pol=[]
for j in range(7):
    s=sorted((sum(ham(n)[i]^p!=o[j] for n,o in tr),i,p) for i in range(7) for p in (0,1));print(s[:2]);perm.append(s[0][1]);pol.append(s[0][2])
assert len(set(perm))==7
tag={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
N=cap['word_count'];words=[[0]*7 for _ in range(N)]
for k,t in enumerate(cap['planes']):
    for w in range(N):words[w][tag[t]]=int(cap['bits'][k*N+w])
nib=[]
for o in words:
    cw=[0]*7
    for j in range(7):cw[perm[j]]=o[j]^pol[j]
    syn=0
    for i in range(7):
        if cw[i]:syn^=i+1
    if syn:cw[syn-1]^=1
    nib.append(cw[2]<<3|cw[4]<<2|cw[5]<<1|cw[6])
m=bytes(nib[i]<<4|nib[i+1] for i in range(0,N,2));print(m,zlib.crc32(m[:-4]).to_bytes(4,'big')==m[-4:])
a=m[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))
d=ob(c[1]);M=d['measurements'];n=len(M);nv=36*3+n  # unary-binary cells
A=[];lo=[];hi=[]
def add(r,l,h):A.append(r);lo.append(l);hi.append(h)
def cellrow(coef):
    r=np.zeros(nv)
    for i,v in enumerate(coef):
        r[3*i:3*i+3]=v
    return r
for i in range(36):
    r=np.zeros(nv);r[3*i:3*i+3]=1;add(r,0,1)
def vrow(coef):
    r=np.zeros(nv)
    for i,v in enumerate(coef):
        for k in range(3):r[3*i+k]=v*(k+1)
    return r
for k in range(6):
    add(vrow([int(i//6==k) for i in range(36)]),d['row_totals'][k],d['row_totals'][k])
    add(vrow([int(i%6==k) for i in range(36)]),d['column_totals'][k],d['column_totals'][k])
for q,ms in enumerate(M):
    r=vrow(ms['mask']);B=250
    r1=r.copy();r1[108+q]=-B;add(r1,-np.inf,ms['reading'])
    r2=r.copy();r2[108+q]=B;add(r2,ms['reading'],np.inf)
r=np.zeros(nv);r[108:]=1;add(r,0,d['faults'])
res=milp(np.zeros(nv),constraints=LinearConstraint(np.array(A),lo,hi),integrality=np.ones(nv),bounds=Bounds(0,1),options={'time_limit':250})
x=np.rint(res.x)
g=[int(sum((k+1)*x[3*i+k] for k in range(3))) for i in range(36)]
bad=sorted(ms['id'] for ms in M if sum(p*q for p,q in zip(ms['mask'],g))!=ms['reading'])
b=''.join(map(str,g))+'|'+','.join(bad);print(a,b,len(bad))
nxt(4,a,b)
