from lib import *
import heapq
G=files(14);O=G[0][1]['labyrinth.json'];g=O['rows'];H=len(g);print({ch:sum(r.count(ch) for r in g) for ch in 'abcABC1234!?%~SX'})
for r in range(H):
    if 'S' in g[r]:st0=(r,g[r].index('S'),0,0,0,0)
mv=[('D',1,0),('L',0,-1),('R',0,1),('U',-1,0)]
def step(s,m):
    r,c=s[0]+m[1],s[1]+m[2]
    if not(0<=r<H and 0<=c<len(g[r])):return
    ch=g[r][c];k=list(s[2:5]);b=s[5]
    if ch=='#':return
    if ch in 'abc':
        i='abc'.index(ch);k[i]=max(k[i],1)
    elif ch in 'ABC':
        i='ABC'.index(ch)
        if not k[i]:return
        k[i]=2
    elif ch in '1234':b^=1<<int(ch)-1
    elif ch=='!' and b!=15:return
    elif ch=='%' and b&5!=5:return
    elif ch=='X' and (b!=15 or k!=[2,2,2]):return
    return (r,c,*k,b),3 if ch=='~' else 1,ch=='?',ch=='X'
d={st0:0};q=[(0,st0)];rev={};goal=None
while q:
    t,s=heapq.heappop(q)
    if t>d[s]:continue
    if g[s[0]][s[1]]=='X':
        if goal is None:goal=(t,s)
        continue
    for m in mv:
        x=step(s,m)
        if not x:continue
        n,c,gt,_=x;a=t+c
        if gt:
            while a%5>1:a+=1
        rev.setdefault(n,[]).append((s,c,gt))
        if a<d.get(n,1<<30):d[n]=a;heapq.heappush(q,(a,n))
print(goal,len(d));T,gs=goal
late={gs:T};q=[(-T,gs)]
while q:
    t,s=heapq.heappop(q);t=-t
    if t<late[s]:continue
    for p,c,gt in rev.get(s,[]):
        a=t
        if gt:
            while a%5>1:a-=1
        a-=c
        if a>=0 and a>late.get(p,-1):late[p]=a;heapq.heappush(q,(-a,p))
s=st0;t=0;path=''
while s!=gs:
    for m in mv:
        x=step(s,m)
        if x and t+x[1]<=late.get(x[0],-1) and not(x[2] and (t+x[1])%5>1):s=x[0];t+=x[1];path+=m[0];break
    else:t+=1;path+='W';assert t<=late[s]
a1=f'{T}|{path}';print(t,a1)
O=G[1][1]['parity-card.json'];N=169;A=[]
for k,v in O['known'].items():A.append(1<<int(k)|v<<N)
for q in O['parities']:A.append(sum(1<<c for c in q['cells'])|q['parity']<<N)
r=0
for c in range(N):
    i=next((i for i in range(r,len(A)) if A[i]>>c&1),None)
    if i is None:print('free',c);continue
    A[r],A[i]=A[i],A[r];A=[a^A[r] if j!=r and a>>c&1 else a for j,a in enumerate(A)];r+=1
a2=''.join(str(A[i]>>N&1) for i in range(N));print(zlib.crc32(a2.encode())==O['checksum'])
nxt(14,[a1,a2])
