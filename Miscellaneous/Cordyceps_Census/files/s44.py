import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np,random
from ortools.sat.python import cp_model
P=load(44)
D=P[0][2];c=D['calibration.json']
perm=[]
for i in range(8):
    cnt,j=max((sum(f['sensor_b'][i]==f['canonical'][j] for f in c['feature_pairs']),j) for j in range(8));assert cnt>=13;perm.append(j)
q=int(c['quantum']);bl,bh=[int(v) for v in c['bias_bounds']];GB=[]
for g in c['gain_options']:
    for b in range(bl,bh+1):
        if sum((g*x['level']+b)//q*q!=x['reading'] for x in c['gain_calibration'])==int(c['gain_faults']): GB.append((g,b))
print(GB)
A=D['instrument-a.json'];B=D['instrument-b.json']
XA=np.array([[1]+r['features'] for r in A['rows']]);yA=np.array([r['reading'] for r in A['rows']])
def canon(f):
    o=[0]*8
    for i,j in enumerate(perm): o[j]=f[i]
    return [1]+o
XB=np.array([canon(r['features']) for r in B['rows']]);yB=np.array([r['reading'] for r in B['rows']])
res={};seen=set()
for it in range(200000):
    I=random.sample(range(len(yA)),9)
    try: s=np.linalg.solve(XA[I].astype(float),yA[I])
    except: continue
    r=np.round(s).astype(int)
    if np.abs(s-r).max()>1e-6 or np.abs(r).max()>27: continue
    if tuple(r) in seen: continue
    seen.add(tuple(r))
    okA=XA@r==yA
    print('model',r,okA.sum())
    if (~okA).sum()!=int(A['bad_count']): continue
    for g,b in GB:
        okB=(g*(XB@r)+b)//q*q==yB
        if (~okB).sum()==int(B['bad_count']):
            res[g,b]=(r,sorted([x['id'] for x,o in zip(A['rows'],okA) if not o]+[x['id'] for x,o in zip(B['rows'],okB) if not o]))
    if len(seen)>=2 and res and it>50000: break
assert len(res)==1,list(res)
(g,b),(r,bad)=list(res.items())[0]
a1=','.join(map(str,r))+'|'+','.join(map(str,perm))+'|%d,%d|'%(g,b)+','.join(bad)
d=P[1][2]['compound-traces.json'];rec=P[1][2]['recording.json'];Q=d['states'];al=d['input_symbols'];n=len(Q)
out={}
for t in d['traces']:
    k=(Q.index(t['start']),al.index(t['inputs'][0]));assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
assert len(out)==n*len(al),len(out)
M=cp_model.CpModel();N=[[M.NewIntVar(0,n-1,'') for a in al] for s in range(n)]
flat=[N[s][a] for s in range(n) for a in range(len(al))];soft=[]
bytes_=sorted(set(out.values()))
cnt=collections.Counter((t['start'],t['inputs'],tuple(t['outputs']),t['end']) for t in d['traces'])
cache={}
for (st,inp,ou,end),w in cnt.items():
    s=M.NewConstant(Q.index(st))
    pre=(st,)
    for p,ch in enumerate(inp):
        a=al.index(ch)
        if p>0:
            cand=[x for x in range(n) if out[x,a]==ou[p]]
            m=M.NewBoolVar('')
            if cand:
                M.AddLinearExpressionInDomain(s,cp_model.Domain.FromValues(cand)).OnlyEnforceIf(m)
                M.AddLinearExpressionInDomain(s,cp_model.Domain.FromValues([x for x in range(n) if x not in cand])).OnlyEnforceIf(m.Not())
            else: M.Add(m==0)
            soft.append(w*m)
        pre+=(ch,)
        if pre not in cache:
            nx=M.NewIntVar(0,n-1,'');idx=M.NewIntVar(0,n*len(al)-1,'');M.Add(idx==s*len(al)+a);M.AddElement(idx,flat,nx);cache[pre]=nx
        s=cache[pre]
    M.Add(s==Q.index(end))
M.Maximize(sum(soft))
S=cp_model.CpSolver();S.parameters.num_workers=8;S.parameters.max_time_in_seconds=400
st_=S.Solve(M);print(S.StatusName(st_),S.ObjectiveValue(),sum(w*(len(k[1])-1) for k,w in cnt.items()))
T=[[S.Value(N[s][a]) for a in range(len(al))] for s in range(n)]
# decode
s=Q.index(rec['initial']);msg=''
for o in rec['encoded']:
    a=next(a for a in range(len(al)) if out[s,a]==o);msg+=al[a];s=T[s][a]
assert Q[s]==rec['terminal'] and zlib.crc32(msg.encode())==int(rec['crc32'])
tbl='\n'.join('%s,%s,%d,%s'%(Q[s],al[a],out[s,a],Q[T[s][a]]) for s in sorted(range(n),key=lambda i:Q[i]) for a in range(len(al)))
a2=msg+'|'+hashlib.sha256(tbl.encode()).hexdigest()
open('a44.txt','w').write(a1+'\n'+a2);print(a1[:100],a2[:60])
