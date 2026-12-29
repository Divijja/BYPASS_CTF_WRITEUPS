import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(35)
D=P[0][2];c=D['card.json'];w=int(c['width']);cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in c['calibration']]
T=[]
for j in range(w):
    n,i,m=max((collections.Counter(a[i]^b[j] for a,b in cal).most_common(1)[0][1],i,collections.Counter(a[i]^b[j] for a,b in cal).most_common(1)[0][0]) for i in range(w));T.append((i,m));assert n>=len(cal)-4
L={int(k.split('/')[-1].split('.')[0]):v for k,v in D.items() if k.endswith('.bin')}
out=bytearray()
for p in range(len(L[0])):
    o=[0]*w
    for j,(i,m) in enumerate(T): o[i]=L[j][p]^m
    out+=bytes(o)
z=bytes(out[:int(c['size'])]);assert hashlib.sha256(z).hexdigest()==c['archive_sha256']
a1=z[256:304].decode()
d=P[1][2]['cages.json'];M=cp_model.CpModel();X=[M.NewIntVar(1,8,'') for _ in range(64)]
for i in range(8): M.AddAllDifferent(X[i*8:i*8+8]);M.AddAllDifferent(X[i::8])
for g in d['cages']: M.Add(sum(X[i] for i in g['cells'])==g['sum'])
for i,v in d['givens']: M.Add(X[i]==v)
S=cp_model.CpSolver();assert S.Solve(M) in(2,4)
a2=''.join(str(S.Value(x)) for x in X)
print(a1,a2);open('a35.txt','w').write(a1+'\n'+a2)
