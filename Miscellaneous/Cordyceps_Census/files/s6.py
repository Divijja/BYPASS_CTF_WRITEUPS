import sys;sys.path.insert(0,'.')
from lib import *
P=load(6)
d=P[0][2]['reservoir.json']; N=d['nodes']; D=d['demand']
g=[[] for _ in range(N)]; fw=[]
for eid,u,v,c,w in d['edges']:
    a=[v,c,w,None]; b=[u,0,-w,a]; a[3]=b; g[u].append(a); g[v].append(b); fw.append((eid,a,b))
left=D; cost=0
while left:
    dist=[1e30]*N; dist[0]=0; par=[None]*N
    for _ in range(N):
        for u in range(N):
            for e in g[u]:
                if e[1] and dist[u]+e[2]<dist[e[0]]: dist[e[0]]=dist[u]+e[2]; par[e[0]]=(u,e)
    f=left; v=N-1
    while v: u,e=par[v]; f=min(f,e[1]); v=u
    v=N-1
    while v: u,e=par[v]; e[1]-=f; e[3][1]+=f; cost+=f*e[2]; v=u
    left-=f
a1='%d|'%cost+','.join('%s:%d'%(i,b[1]) for i,a,b in sorted(fw,key=lambda t:t[0]) if b[1])
d=P[1][2]['observations.json']; p=257; a2=None
for x_i,y_i in ((0,1),(1,0)):
    A=[];b=[]
    for pr in d['probes']:
        x,y=pr[x_i],pr[y_i]
        for i in range(17): A.append([y[(i-j)%17] for j in range(17)]); b.append(x[i])
    h=solve_mod(A,b,p)
    if h is None: continue
    out=[]
    for t in d['target']:
        out+=[sum(h[j]*t[(i-j)%17] for j in range(17))%p for i in range(17)]
    if max(out)<256:
        s=bytes(out).rstrip(b'\0')
        if hashlib.sha256(s).hexdigest()==d['answer_sha256']: a2=s.decode()
assert a2
print(a1[:60],a2); open('a6.txt','w').write(a1+'\n'+a2)
