from chain import *; from util import *
import zlib
from ortools.sat.python import cp_model
A,B=load(40)['cryptograms']
o=obs(A)['inscriptions.json'];al=o['alphabet'];L=o['original_length'];out={}
for r in o['records']:
    found=None
    for cp in sorted(r['copies'],key=len,reverse=True):
        if len(cp)>L: bases=[cp[:i]+cp[i+1:] for i in range(len(cp))]
        else: bases=[cp[:i]+c+cp[i:] for i in range(len(cp)+1) for c in al]
        for b in set(bases):
            for i in range(L):
                for c in al:
                    s=b[:i]+c+b[i+1:]
                    if zlib.crc32(s.encode())==r['crc32']: found=s;break
                if found: break
            if found: break
        if found: break
    out[r['index']]=found
a1=''.join(out[i] for i in sorted(out));print(a1[:60])
o=obs(B)['cages.json'];m=cp_model.CpModel();X=[m.NewIntVar(1,8,str(i)) for i in range(64)]
for i in range(8): m.AddAllDifferent(X[8*i:8*i+8]);m.AddAllDifferent(X[i::8])
for c in o['cages']: m.Add(sum(X[i] for i in c['cells'])==c['sum'])
for i,d in o['givens']: m.Add(X[i]==d)
s=cp_model.CpSolver();assert s.Solve(m) in(2,4);a2=''.join(str(s.Value(x)) for x in X);print(a2)
submit(40,[a1,a2])
