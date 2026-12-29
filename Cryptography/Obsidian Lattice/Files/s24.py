from chain import *; from util import *
import zlib,heapq
A,B=load(24)['cryptograms']
o=obs(A);c=o['capture.json'];k=o['known-experiments.json']
par=lambda v:bin(v).count('1')&1
outs=[[],[],[]];xs=[]
for t in k['training']:
    h=0
    for i,b in enumerate(t['input']):
        x=(h<<1)|int(b);h=x&15;xs.append(x)
        for ch in range(3): outs[ch].append(int(t['output'][3*i+ch]))
M=[];Q=[]
for ch in range(3):
    e,m,q=min((sum(par(x&m)^q!=y for x,y in zip(xs,outs[ch])),m,q) for m in range(1,32) for q in (0,1));M.append(m);Q.append(q);print(e,len(xs))
enc=[int(b) for b in c['encoded']];n=len(enc)//3
best={0:(0,[])}
for i in range(n):
    nx={}
    for h,(d,path) in best.items():
        for b in ((0,) if i>=n-c['tail_bits'] else (0,1)):
            x=(h<<1)|b;s=x&15;cost=d+sum((par(x&M[ch])^Q[ch])!=enc[3*i+ch] for ch in range(3))
            if s not in nx or cost<nx[s][0]: nx[s]=(cost,path+[b])
    best=nx
bits=best[0][1][:-4];by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
msg=by[:-4];print(len(msg),zlib.crc32(msg)==int.from_bytes(by[-4:],'big'))
a1=msg.decode()+'|'+','.join(map(str,M))+'|'+''.join(map(str,Q));print(a1)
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
submit(24,[a1,a2])
