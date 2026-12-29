from ac import *; from util import *; import zlib
C=folio(12)['cryptograms']
o=C[0]['observations'];d=o[0]['json'];cap=o[1]['json'];p=d['modulus'];n=6
L=d['channel_labels']
perms=[(sum(all(l['exported'][i]==l['canonical'][q[i]] for i in range(6)) for l in L),q) for q in itertools.permutations(range(6))]
cnt,q=max(perms);print('perm',q,cnt,len(L))
S=d['samples'];rows=[s['stimulus']+[1] for s in S]
while True:
    sm=random.sample(range(len(S)),7)
    M=[];ok=True
    for c in range(n):
        v=solve([rows[i] for i in sm],[S[i]['exported'][c] for i in sm],p)
        if v is None: ok=False;break
        M.append(v)
    if not ok: continue
    bad=[s['id'] for s,r in zip(S,rows) if any(sum(a*b for a,b in zip(M[c],r))%p!=s['exported'][c] for c in range(n))]
    if len(bad)<=d['sample_faults']: break
prev=cap['initial_feedback'];out=''
for e in cap['blocks']:
    s=solve([m[:n] for m in M],[(a-m[n])%p for a,m in zip(e,M)],p)
    out+=''.join(cap['alphabet'][(a-b)%p] for a,b in zip(s,prev))
    prev=[0]*6
    for i in range(6): prev[q[i]]=e[i]
print(out,zlib.crc32(out.encode())==cap['crc32'],len(bad))
check(12,0,out+'|'+j(sorted(bad)))
o=C[1]['observations'];b=o[0]['json'];m=o[1]['json']
from sympy import primerange
T=b['register_tests']
p,k=max(((p,sum((a*bb+c-r)%p==0 for a,bb,c,r in T)) for p in primerange(*b['prime_interval'])),key=lambda t:t[1]);print(p,k,len(T))
k,g,bi=afit(b['tag_calibration'],p);print('tag',k,len(b['tag_calibration']))
R=[((r['tag']-bi)*pow(g,-1,p)%p,r['pair']) for r in m['rows']]
A,B,bad=unpair(R,8,8,p);print(len(bad))
check(12,1,'%d,%d,%d|'%(p,g,bi)+j(A)+'|'+j(B)+'|'+j(bad))
