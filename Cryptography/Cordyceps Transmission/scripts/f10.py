from lib import *
import collections,random
c=load(10);d=ob(c[0]);P=257
x=dict((a,b) for a,b in d['lane_calibration'])
st=collections.defaultdict(list)
for s,l,v in d['packets']:st[s].append((x[l],v))
def interp(pts,k):
    A=[[pow(a,j,P) for j in range(k)]+[v] for a,v in pts];r=0
    for col in range(k):
        p=next(i for i in range(r,len(A)) if A[i][col]);A[r],A[p]=A[p],A[r];inv=pow(A[r][col],-1,P);A[r]=[t*inv%P for t in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][col]:
                f=A[i][col];A[i]=[(a-f*b)%P for a,b in zip(A[i],A[r])]
        r+=1
    assert all(A[i][k]==0 for i in range(k,len(A)))
    return [A[i][k] for i in range(k)]
o=b''.join(bytes(interp(st[s],6)) for s in sorted(st))
a=o.rstrip(b'\0').decode();print(a,hashlib.sha256(a.encode()).hexdigest()==d['answer_sha256'])
g=ob(c[1]);P=g['modulus'];N=g['nodes'];R=g['readings']
adj=collections.defaultdict(list)
for e in R:adj[e['a']].append((e['b'],e['delta']));adj[e['b']].append((e['a'],-e['delta']%P))
an,av=g['anchor'];ph={an:av}
for v,dl in adj[an]:ph[v]=(av+dl)%P
for it in range(100):
    for n in N:
        if n==an:continue
        ph[n]=collections.Counter((ph[m]-dl)%P for m,dl in adj[n] if m in ph).most_common(1)[0][0]
bad=sorted(e['id'] for e in R if (ph[e['b']]-ph[e['a']])%P!=e['delta'])
print(len(bad),g['faults'])
assert len(bad)==g['faults']
b=','.join(str(ph[n]) for n in N)+'|'+','.join(bad)
nxt(10,a,b)
