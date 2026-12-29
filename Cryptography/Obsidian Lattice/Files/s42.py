from chain import *; from util import *
import zlib
A,B=load(42)['cryptograms']
o=obs(A)['experiments.json'];tags=o['operators']
F=[lambda a,b:(a+b)&255,lambda a,b:(a-b)&255,lambda a,b:(a*b)&255,lambda a,b:a^b,lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,lambda a,b:(3*a+5*b)&255]
N=['ADD','SUB','MUL','XOR','ROL','MIX']
def ev(e,m):
    s=[]
    for t in e:
        if isinstance(t,str): b=s.pop();a=s.pop();s.append(F[m[t]](a,b))
        else: s.append(t)
    assert len(s)==1;return s[0]
for p in itertools.permutations(range(6)):
    m=dict(zip(tags,p))
    if sum(ev(c['expression'],m)!=c['result'] for c in o['calibration'])<=5:
        out=bytes(ev(e,m) for e in o['program'])
        if zlib.crc32(out)==o['crc32']: break
a1=out.decode()+'|'+','.join(f'{t}:{N[m[t]]}' for t in sorted(tags));print(a1)
o=obs(B)['placement.json'];D=o['distance'];P=o['placement'];I=o['interaction'];n=11
minD=min(D[i][j] for i in range(n) for j in range(n) if i!=j)
best=[10**9,[]]
def rec(k,a,used,cost):
    if k==n:
        if cost<best[0]: best[0]=cost;best[1]=[a[:]]
        elif cost==best[0]: best[1].append(a[:])
        return
    lb=cost
    for u in range(k,n):
        v=min((P[u][s]+sum(I[u][j]*D[s][a[j]] for j in range(k)) for s in range(n) if not used>>s&1 and P[u][s] is not None),default=None)
        if v is None: return
        lb+=v
    lb+=minD*sum(I[i][j] for i in range(k,n) for j in range(i+1,n))
    if lb>best[0]: return
    c=sorted((P[k][s]+sum(I[k][j]*D[s][a[j]] for j in range(k)),s) for s in range(n) if not used>>s&1 and P[k][s] is not None)
    for v,s in c: a.append(s);rec(k+1,a,used|1<<s,cost+v);a.pop()
rec(0,[],0,0);print(len(best[1]))
a2=','.join(map(str,best[1][0]))+f'|{best[0]}';print(a2)
submit(42,[a1,a2])
