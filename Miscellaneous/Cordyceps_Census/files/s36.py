import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
import numpy as np
P=load(36)
D=P[0][2];card=D['mural-card.json'];th=int(card['threshold']);n=int(card['size'])
T={}
for k,v in D.items():
    if k.endswith('.ppm'):
        parts=v.split(b'\n',3);w,h=map(int,parts[1].split())
        T[k.split('/')[-1][:-4]]=np.frombuffer(parts[3],np.uint8).reshape(h,w,3).astype(int)
ids=sorted(T);E={};dark={}
for i in ids:
    for k in range(4):
        a=np.rot90(T[i],-k)
        e=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
        E[i,k]=e;dark[i,k]=[bool(x.max()<=6) for x in e]
O=[(i,k) for i in ids for k in range(4)]
def match(d1,d2):
    A=np.array([E[o][d1] for o in O]);B=np.array([E[o][d2][::-1] for o in O])
    M=np.array([np.abs(a[None]-B).sum((1,2))<=th for a in A])
    return [(x,y) for x,y in zip(*np.nonzero(M)) if O[x][0]!=O[y][0] and not dark[O[x]][d1] and not dark[O[y]][d2]]
H=match(1,3);V=match(2,0);print(len(H),len(V))
M=cp_model.CpModel();X=[[M.NewIntVar(0,len(O)-1,'') for c in range(n)] for r in range(n)]
I=[[M.NewIntVar(0,len(ids)-1,'') for c in range(n)] for r in range(n)]
for r in range(n):
    for c in range(n):
        out=[r==0,c==n-1,r==n-1,c==0]
        M.AddAllowedAssignments([X[r][c],I[r][c]],[(x,x//4) for x,o in enumerate(O) if dark[o]==out])
        if c+1<n: M.AddAllowedAssignments([X[r][c],X[r][c+1]],H)
        if r+1<n: M.AddAllowedAssignments([X[r][c],X[r+1][c]],V)
M.AddAllDifferent([v for r in I for v in r]);M.Add(I[0][0]==ids.index(card['anchor']))
S=cp_model.CpSolver();S.parameters.num_workers=8;assert S.Solve(M) in(2,4)
sol=[O[S.Value(X[r][c])] for r in range(n) for c in range(n)]
a1=','.join('%s:%d'%o for o in sol)
open('a36.txt','w').write(a1+'\n'+open('a36_2.txt').read());print(a1[:100])
