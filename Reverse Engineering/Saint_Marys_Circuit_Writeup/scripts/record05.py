from lib import *
G=files(5);cap=G[0][1]['capture.json'];cb=G[0][1]['codebook-calibration.json'];T=cb['training']
print(cap.keys(),cb.keys())
def cw(n):
    a,b,c,d=[n>>i&1 for i in(3,2,1,0)];return [a^b^d,a^c^d,a,b^c^d,b,c,d]
P=[];Q=[]
for j in range(7):
    e,i,x=min((sum(o[j]!=cw(n)[i]^x for n,o in T),i,x) for i in range(7) for x in(0,1));P.append(i);Q.append(x);print(e,end=' ')
print(P,Q,max(sum(o[j]!=cw(n)[P[j]]^Q[j] for j in range(7)) for n,o in T))
tg={d['tag']:d['actual_plane'] for d in cb['plane_tags']};W=cap['word_count'];pl={tg[t]:cap['bits'][k*W:(k+1)*W] for k,t in enumerate(cap['planes'])}
ns=[]
for w in range(W):
    c=[0]*7
    for j in range(7):c[P[j]]=int(pl[j][w])^Q[j]
    s=0
    for i in range(7):
        if c[i]:s^=i+1
    if s:c[s-1]^=1
    ns.append(c[2]*8+c[4]*4+c[5]*2+c[6])
b=bytes(ns[i]*16+ns[i+1] for i in range(0,W,2));print(b,zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big'))
a1=b[:-4].decode()+'|'+','.join(map(str,P))+'|'+''.join(map(str,Q))
A=G[1][1]['automaton.json'];t=A['transition_cost'];e=A['emission_cost'];o=A['observations'];n=len(o)
inf=1<<40;V=[[0]*8 for _ in range(n)]
V[-1]=[0 if s==A['terminal'] else inf for s in range(8)]
for i in range(n-2,-1,-1):V[i]=[min(t[s][q]+e[q][o[i+1]]+V[i+1][q] for q in range(8)) for s in range(8)]
s=A['start'];path='';tot=0
for i in range(n):
    c,q=min((t[s][q]+e[q][o[i]]+V[i][q],q) for q in range(8))
    if i==0:tot=c
    path+=A['states'][q];s=q
a2=f'{tot}|{path}';print(a2)
nxt(5,[a1,a2])
