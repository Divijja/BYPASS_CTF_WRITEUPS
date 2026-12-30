from lib import *
G=files(13);O=G[0][1]['observations.json'];p=257;n=17
circ=lambda k:[[k[(i-j)%n] for j in range(n)] for i in range(n)]
ks=Counter()
for x,y in O['probes']:
    s=solvep(circ(x),[[v] for v in y],p)
    if s:ks[tuple(q[0] for q in s)]+=1
print(ks.most_common(3));k=ks.most_common(1)[0][0]
m=[]
for t in O['target']:m+=[q[0] for q in solvep(circ(k),[[v] for v in t],p)]
a1=bytes(m).rstrip(b'\0').decode();print(a1,chk(a1,O))
O=G[1][1]['observations.json'];pr=O['probes'];P=[]
for j in range(32):P.append(min((sum((x>>i&1)^(y>>j&1)^c for x,y in pr),i,c) for i in range(32) for c in(0,1)))
print(sum(q[0] for q in P),sorted(q[1] for q in P)==list(range(32)))
a2=b''.join(sum(((y>>j&1)^c)<<i for j,(_,i,c) in enumerate(P)).to_bytes(4,'little') for y in O['target']).rstrip(b'\0').decode();print(a2,chk(a2,O))
nxt(13,[a1,a2])
