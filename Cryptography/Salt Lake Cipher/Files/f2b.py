from ac import *; from collections import Counter
d=folio(2)['cryptograms'][1]['observations'][0]['json']
F=[Counter() for _ in range(16)];G=[Counter() for _ in range(16)]
for x,y in d['probes']:
    F[x&15][(x>>4)^(y>>4)]+=1; G[y>>4][(x&15)^(y&15)]+=1
print([dict(c) for c in F]);
f=[c.most_common(1)[0][0] for c in F];g=[c.most_common(1)[0][0] for c in G]
out=[]
for y in d['target']:
    L,R=y>>4,y&15; r=R^g[L]; l=L^f[r]; out.append(l<<4|r)
print(bytes(out))
check(2,1,bytes(out).rstrip(b'\0').decode())
