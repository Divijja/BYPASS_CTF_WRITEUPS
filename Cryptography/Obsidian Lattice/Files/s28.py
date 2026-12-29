from chain import *; from util import *
import io,numpy as np
from PIL import Image
from ortools.sat.python import cp_model
A,B=load(28)['cryptograms']
o=obs(A)['observations.json'];p=o['p']
ex=[]
for b,v in o['calibration']:
    ex.append(next(e for e in range(1,65536,2) if pow(b,e,p)==v))
a1=''.join(chr(pow(c,pow(ex[j%8],-1,65536),p)) for j,c in enumerate(o['target'])).rstrip('\0');print(a1,sha(a1)==o['answer_sha256'])
o=obs(B);card=o['mural-card.json'];n=card['size']
T={}
for k,v in o.items():
    if k.startswith('tiles/'): T[k[6:-4]]=np.array(Image.open(io.BytesIO(base64.b64decode(v))).convert('RGB')).astype(int)
ids=sorted(T);N=len(ids)
def edges(a):
    # top,right,bottom,left, clockwise order, corners excluded
    return [a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
opts=[(i,k,edges(np.rot90(T[i],-k))) for i in ids for k in range(4)]
M=len(opts);dark=[[bool((e<=6).all()) for e in o_[2]] for o_ in opts]
def compat(d1,d2):
    E1=np.array([o_[2][d1] for o_ in opts]);E2=np.array([o_[2][d2][::-1] for o_ in opts])
    D=np.array([np.abs(E2-e).sum(axis=(1,2)) for e in E1])
    return [(a,b) for a,b in zip(*map(lambda z:z.tolist(),np.nonzero(D<=card['threshold']))) if opts[a][0]!=opts[b][0] and not dark[a][d1] and not dark[b][d2]]
H=compat(1,3);V=compat(2,0);print(len(H),len(V))
m=cp_model.CpModel();X=[m.NewIntVar(0,M-1,f'c{c}') for c in range(n*n)];B_=[[m.NewBoolVar(f'{c}_{t}') for t in range(M)] for c in range(n*n)]
for c in range(n*n):
    r,cc=divmod(c,n);border=[r==0,cc==n-1,r==n-1,cc==0]
    m.AddExactlyOne(B_[c]);m.Add(X[c]==sum(t*B_[c][t] for t in range(M)))
    for t in range(M):
        if any(dark[t][d]!=border[d] for d in range(4)): m.Add(B_[c][t]==0)
    if cc<n-1: m.AddAllowedAssignments([X[c],X[c+1]],H)
    if r<n-1: m.AddAllowedAssignments([X[c],X[c+n]],V)
for i in range(N): m.AddExactlyOne(B_[c][t] for c in range(n*n) for t in range(M) if opts[t][0]==ids[i])
m.AddBoolOr([B_[0][t] for t in range(M) if opts[t][0]==card['anchor']])
s=cp_model.CpSolver();s.parameters.num_workers=8;s.parameters.max_time_in_seconds=500
st=s.Solve(m);print(st);assert st in(2,4)
a2=','.join(f'{opts[s.Value(x)][0]}:{opts[s.Value(x)][1]}' for x in X);print(a2[:100])
submit(28,[a1,a2])
