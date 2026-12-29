from chain import *; from util import *
import re
A,B=load(13)['cryptograms']
o=obs(A);card=o['card.json'];b=base64.b64decode(o['film.ppm'])
m=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',b);W,H=int(m[1]),int(m[2]);px=b[m.end():]
proto=[(c['samples'][1],c['nibble']) for c in card['calibration']]
sym=[]
for y in range(H):
    row=[min(proto,key=lambda p:abs(p[0]-px[3*(y*W+x)]))[1] for x in range(W)]
    s=card['row_left_shifts'][y]%W
    sym+=row[-s:]+row[:-s] if s else row
data=bytes(sym[i]*16+sym[i+1] for i in range(0,len(sym)-1,2))[:card['size']]
print(W,H,sha(data)==card['archive_sha256']);a1=data[256:304].decode();print(a1)
o=obs(B)['reservoir.json'];n=o['nodes'];G=[[] for _ in range(n)];ids={}
def add(u,v,c,w):
    G[u].append([v,c,w,len(G[v])]);G[v].append([u,0,-w,len(G[u])-1]);return G[u][-1]
for i,u,v,c,w in o['edges']: ids[i]=(add(u,v,c,w),c)
need=o['demand'];cost=0
while need:
    d=[float('inf')]*n;d[0]=0;par={}
    for _ in range(n):
        for u in range(n):
            for e in G[u]:
                if e[1]>0 and d[u]+e[2]<d[e[0]]: d[e[0]]=d[u]+e[2];par[e[0]]=(u,e)
    f=need;v=n-1
    while v: u,e=par[v];f=min(f,e[1]);v=u
    v=n-1
    while v:
        u,e=par[v];e[1]-=f;G[v][e[3]][1]+=f;v=u
    need-=f;cost+=f*d[n-1]
a2=f"{cost}|"+','.join(f"{i}:{c-e[1]}" for i,(e,c) in sorted(ids.items()) if c-e[1]>0);print(a2)
submit(13,[a1,a2])
