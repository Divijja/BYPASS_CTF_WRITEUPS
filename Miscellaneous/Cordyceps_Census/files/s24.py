import sys;sys.path.insert(0,'.')
from lib import *
P=load(24)
d=P[0][2]['observations.json'];B=d['bases']
def dig(v):
    o=[]
    for b in B: o.append(v%b);v//=b
    return o
pr=[(dig(a),b) for a,b in d['probes']]
perm=[]
for j in range(len(B)):
    c=[i for i in range(len(B)) if all(x[i]==y[j] for x,y in pr)];assert len(c)==1,c;perm+=c
x=[0]*len(B)
for j,i in enumerate(perm): x[i]=d['target'][j]
v,m=0,1
for b,g in zip(B,x): v+=g*m;m*=b
a1=str(v);assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['observations.json'];G=d['base'];n=len(G);mv=d['moves'];ob=d['observations'];res=[]
dirs=[(0,-1),(1,0),(0,1),(-1,0)]
for perm in itertools.permutations(dirs):
    for sx in range(n):
        for sy in range(n):
            x,y,bad=sx,sy,int(G[sy][sx]!=ob[0])
            for i,c in enumerate(mv):
                x+=perm[c][0];y+=perm[c][1]
                if not(0<=x<n and 0<=y<n): break
                bad+=G[y][x]!=ob[i+1]
                if bad>7: break
            else:
                if bad==7: res.append('%d,%d|%d,%d'%(sx,sy,x,y))
a2=[r for r in res if hashlib.sha256(r.encode()).hexdigest()==d['answer_sha256']]
assert a2;print(a1,a2);open('a24.txt','w').write(a1+'\n'+a2[0])
