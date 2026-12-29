from chain import *; from util import *
import heapq,hashlib
A,B=load(48)['cryptograms']
o=obs(A)['observations.json']
T={(s,i,o_):n for s,i,o_,n in o['probes']}; inv={(s,o_):(i,n) for s,i,o_,n in o['probes']}
s=0;r=[]
for y in o['target']: i,s=inv[s,y]; r.append(str(i))
a1=''.join(r); print(a1, hashlib.sha256(a1.encode()).hexdigest()==o['answer_sha256'])
o=obs(B)['labyrinth.json'];G=o['rows'];lim=o['time_limit']
start=next((r,cc) for r,row in enumerate(G) for cc,ch in enumerate(row) if ch=='S')
D={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
pq=[(0,'',start[0],start[1],0,0,0)];seen=set()
while pq:
    t,s,r,cc,keys,doors,sw=heapq.heappop(pq)
    if G[r][cc]=='X': break
    st=(r,cc,keys,doors,sw,t%5)
    if st in seen: continue
    seen.add(st)
    for m,(dr,dc) in D.items():
        a,b=r+dr,cc+dc;ch=G[a][b];nk,nd,ns=keys,doors,sw;nt=t+1
        if m!='W':
            if ch=='#': continue
            if ch=='~': nt=t+3
            if ch in 'abc': nk|=1<<'abc'.index(ch)
            if ch in 'ABC':
                j='ABC'.index(ch)
                if not nd>>j&1:
                    if not nk>>j&1: continue
                    nd|=1<<j   # picked-key bit stays set; door bit records consumption
            if ch in '1234': ns^=1<<(int(ch)-1)
            if ch=='!' and ns!=15: continue
            if ch=='%' and ns&5!=5: continue
            if ch=='?' and nt%5 not in (0,1): continue
            if ch=='X' and not (nk==7 and nd==7 and ns==15): continue
        if nt<=lim: heapq.heappush(pq,(nt,s+m,a,b,nk,nd,ns))
a2=f'{t}|{s}';print(a2,G[r][cc])
submit(48,[a1,a2])
