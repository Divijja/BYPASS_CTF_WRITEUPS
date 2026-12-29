from chain import *; from util import *
A,B=load(23)['cryptograms']
o=obs(A)['observations.json'];p=257;n=17
R=[];v=[]
for x,y in o['probes']:
    for i in range(n): R.append([x[(i-j)%n] for j in range(n)]);v.append(y[i])
k=solve(R,v,p)
bad=0
if k is None:
    while True:
        I=random.sample(range(len(R)),17);k=solve([R[i] for i in I],[v[i] for i in I],p)
        if k and sum(sum(a*b for a,b in zip(r,k))%p==t for r,t in zip(R,v))>len(R)*.7: break
C=[[k[(i-j)%n] for j in range(n)] for i in range(n)]
out=[]
for t in o['target']: out+=solve(C,t,p)
a1=bytes(out).rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['parse.json'];T=o['terminals'];L=len(T);D={}
for i in range(L):
    for s in o['symbols']: D[i,i+1,s]=(o['leaf_costs'][s][T[i]],f'{s}({T[i]})')
for w in range(2,L+1):
    for i in range(L-w+1):
        for a,b,c,cost in o['rules']:
            for m in range(i+1,i+w):
                if (i,m,b) in D and (m,i+w,c) in D:
                    l=D[i,m,b];r=D[m,i+w,c];cand=(l[0]+r[0]+cost,f'{a}({l[1]},{r[1]})')
                    if (i,i+w,a) not in D or cand<D[i,i+w,a]: D[i,i+w,a]=cand
c,s=D[0,L,o['root']];a2=f'{c}|{s}';print(a2[:100])
submit(23,[a1,a2])
