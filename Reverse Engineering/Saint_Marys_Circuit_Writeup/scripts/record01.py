from lib import *
import itertools,random,numpy as np
G=files(1)
X=G[0][1]['experiments.json']
ops={'ADD':lambda a,b:a+b&255,'SUB':lambda a,b:a-b&255,'MUL':lambda a,b:a*b&255,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b&7))|(a>>(8-(b&7))))&255,'MIX':lambda a,b:3*a+5*b&255}
def ev(e,M):
    s=[]
    for t in e:
        if isinstance(t,str):b=s.pop();a=s.pop();s.append(ops[M[t]](a,b))
        else:s.append(t)
    return s[0]
R=[]
for p in itertools.permutations(ops):
    M=dict(zip(X['operators'],p));R.append((sum(ev(c['expression'],M)!=c['result'] for c in X['calibration']),sorted(M.items())))
R.sort();print(R[:2]);M=dict(R[0][1])
m=bytes(ev(e,M) for e in X['program']);print(m,zlib.crc32(m)==X['crc32'])
a1=m.decode()+'|'+','.join(f'{k}:{v}' for k,v in sorted(M.items()))
I=G[1][1]['impulse-calibration.json'];Q=G[1][1]['shuffled-ring.json']
A=np.array([t[0]+[1] for t in I['trials']],float);y=np.array([t[1] for t in I['trials']],float)-A[:,0];A=A[:,1:]
best=(99,)
for _ in range(5000):
    i=random.sample(range(len(y)),9)
    try:s=np.rint(np.linalg.solve(A[i],y[i]))
    except Exception:continue
    e=int((A@s!=y).sum())
    if e<best[0]:best=(e,[1]+[int(v) for v in s])
print(best);K=best[1];h=Q['history_oldest_first'];s=Q['samples'];n=len(s);a2=None
for r in range(n):
    z=list(h)
    for v in s[r:]+s[:r]:
        c=v-K[9]-sum(K[j]*z[-j] for j in range(1,9))
        if not 0<=c<256:break
        z.append(c)
    else:
        q=bytes(z[8:]);print(r,q,zlib.crc32(q)==Q['message_crc32'])
        if zlib.crc32(q)==Q['message_crc32']:a2=q.decode()+'|'+','.join(map(str,K))
nxt(1,[a1,a2])
