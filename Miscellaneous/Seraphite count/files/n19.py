import json
exec(open('chain.py').read())
j=json.load(open('note19.json'))['evidence'][0]['json']
print({k:v for k,v in j.items() if k!='edges'})
N=j['nodes'];need=[v for k,v in j.items() if k not in('nodes','edges')][0]
E=j['edges'];g=[[] for _ in range(N)];arcs=[]
for i,(pid,u,v,c,w) in enumerate(E):
    g[u].append(len(arcs));arcs.append([v,c,w]);g[v].append(len(arcs));arcs.append([u,0,-w])
left=need;total=0
while left:
    d=[10**18]*N;d[0]=0;p=[None]*N
    for _ in range(N):
        for u in range(N):
            for a in g[u]:
                v,c,w=arcs[a]
                if c and d[u]+w<d[v]:d[v]=d[u]+w;p[v]=a
    v=N-1;path=[]
    while v:path.append(p[v]);v=arcs[p[v]^1][0]
    f=min([left]+[arcs[a][1] for a in path])
    for a in path:arcs[a][1]-=f;arcs[a^1][1]+=f
    left-=f;total+=f*d[N-1]
a='%d|'%total+','.join('%s:%d'%(E[i][0],arcs[2*i+1][1]) for i in sorted(range(len(E)),key=lambda i:E[i][0]) if arcs[2*i+1][1])
print(a[:100])
json.dump(a,open('a19.json','w'))
unlock(20,a)
