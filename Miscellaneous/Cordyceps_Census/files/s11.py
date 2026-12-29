import sys;sys.path.insert(0,'.')
from lib import *
P=load(11)
d=P[0][2]['observations.json']
X=''.join(a for a,b in d['probes']);Y=''.join(b for a,b in d['probes'])
def ok(i,j,S,Si):
    for k in range(0,len(X),7):
        a,b=X[k+i],Y[k+j]
        if S.setdefault(a,b)!=b or Si.setdefault(b,a)!=a: return False
    return True
res=[]
def rec(j,used,S,Si,perm):
    if j==7: res.append((perm,Si));return
    for i in range(7):
        if i not in used:
            s,si=dict(S),dict(Si)
            if ok(i,j,s,si): rec(j+1,used|{i},s,si,perm+[i])
rec(0,set(),{},{},[])
assert len(res)==1,len(res)
perm,Si=res[0];t=d['target'];out=''
for k in range(0,len(t),7):
    blk=['']*7
    for j in range(7): blk[perm[j]]=Si[t[k+j]]
    out+=''.join(blk)
a1=out[:d['length']];assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
c=P[1][2]['clouds.json'];G={tuple(p) for p in c['global']};o=[]
for sc in sorted(c['scans'],key=lambda s:s['id']):
    sols=[]
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1,-1),repeat=3):
            Q=[tuple(sg[k]*p[perm[k]] for k in range(3)) for p in sc['points']]
            V=collections.Counter(tuple(g[k]-q[k] for k in range(3)) for q in Q for g in G)
            sols+=[(perm,sg,t) for t,n in V.items() if n>=21]
    assert len(sols)==1,len(sols)
    perm,sg,t=sols[0];o.append(sc['id']+':'+','.join(map(str,perm+sg+t)))
a2=';'.join(o)
print(a1,a2[:80]);open('a11.txt','w').write(a1+'\n'+a2)
