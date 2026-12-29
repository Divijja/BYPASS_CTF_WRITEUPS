from chain import *; from util import *
import collections
A,B=load(31)['cryptograms']
o=obs(A)['observations.json'];p=o['p']
for i,j in itertools.combinations(range(24),2):
    R=[o['probes'][i],o['probes'][j]]
    x=solve([r[:2] for r in R],[r[2] for r in R],p)
    if x and sum((x[0]*s+x[1]*b-t)%p==0 for s,b,t in o['probes'])>=9: break
a,b=x;S=o['terminal']
for v in reversed(o['inputs']): S=(S-b*v)*pow(a,-1,p)%p
a1=str(S);print(x,a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json'];p=251
best=None
for a in range(p):
    for P in range(5,11):
        C=[collections.Counter() for _ in range(P)]
        for m,c in o['probes']:
            for i in range(1,len(m)): C[i%P][(c[i]-m[i]-a*c[i-1])%p]+=1
        sc=sum(x.most_common(1)[0][1] for x in C);tot=sum(sum(x.values()) for x in C)
        if tot-sc<=3 and (best is None or P<best[1]): best=(a,P,[x.most_common(1)[0][0] for x in C],tot-sc)
a,P,k,e=best
iv=collections.Counter((c[0]-m[0]-k[0])*pow(a,-1,p)%p for m,c in o['probes']).most_common(1)[0][0]
prev=iv;out=[]
for i,c in enumerate(o['target']): out.append((c-k[i%P]-a*prev)%p);prev=c
a2=bytes(out).rstrip(b'\0').decode();print(a,P,e,a2,sha(a2)==o['answer_sha256'])
submit(31,[a1,a2])
