import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(2)
d=P[0][2]['observations.json']
for p in range(5,11):
  for a in range(251):
    k=[collections.Counter() for _ in range(p)]
    n=0
    for m,c in d['probes']:
        for i in range(1,len(m)): k[i%p][(c[i]-m[i]-a*c[i-1])%251]+=1; n+=1
    good=sum(x.most_common(1)[0][1] for x in k)
    if good>=n-2:
        K=[x.most_common(1)[0][0] for x in k]; t=d['target']
        tail=[(t[i]-K[i%p]-a*t[i-1])%251 for i in range(1,len(t))]
        for f in range(256):
            s=bytes([f]+tail)
            if hashlib.sha256(s).hexdigest()==d['answer_sha256']: a1=s.decode()
        print(p,a,bytes(tail))
d=P[1][2]['damaged-clues.json']; N=24
M=cp_model.CpModel(); X=[[M.NewBoolVar('') for j in range(N)] for i in range(N)]
def line(v,cl):
    M.Add(sum(v)==cl['total'])
    tr=[];st=0;nx=1
    tr.append((0,0,0))
    for idx,r in enumerate(cl['runs']):
        first=nx; tr.append((st,1,first)); nx+=1; cur=first
        if r is None: tr.append((cur,1,cur))
        else:
            for _ in range(r-1): tr.append((cur,1,nx)); cur=nx; nx+=1
        gap=nx; nx+=1; tr.append((cur,0,gap)); tr.append((gap,0,gap)); st=gap; last=cur
    M.AddAutomaton(v,0,[last,st],tr)
for i in range(N): line(X[i],d['rows'][i]); line([X[r][i] for r in range(N)],d['columns'][i])
h=N//2
for q,(ri,ci) in enumerate([(0,0),(0,1),(1,0),(1,1)]):
    M.Add(sum(X[i][j] for i in range(ri*h,ri*h+h) for j in range(ci*h,ci*h+h))==d['quadrants'][q])
M.Add(sum(X[i][i] for i in range(N))==d['diagonals'][0]); M.Add(sum(X[i][N-1-i] for i in range(N))==d['diagonals'][1])
S=cp_model.CpSolver(); S.parameters.num_workers=8
assert S.Solve(M) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
a2=''.join(str(S.Value(X[i][j])) for i in range(N) for j in range(N))
open('a2.txt','w').write(a1+'\n'+a2); print(a1)
