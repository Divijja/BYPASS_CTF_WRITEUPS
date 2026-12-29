from chain import *; from util import *
import struct,collections
A,B=load(36)['cryptograms']
o=obs(A)['observations.json'];P=o['probes'];perm=[];mask=0
for j in range(32):
    sc,i,s=max((sum(((x>>i)&1)^s==((y>>j)&1) for x,y in P),i,s) for i in range(32) for s in (0,1));assert sc>=len(P)-9;perm.append(i);mask|=s<<j
assert len(set(perm))==32
w=[]
for y in o['target']: w.append(sum((((y^mask)>>j)&1)<<perm[j] for j in range(32)))
a1=struct.pack(f'<{len(w)}I',*w).rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['automaton.json'];T=o['transition_cost'];E=o['emission_cost'];ob=o['observations'];n=8;L=len(ob)
# backward DP
V=[[None]*n for _ in range(L)]
V[L-1]=[0 if j==o['terminal'] else 10**9 for j in range(n)]
for t in range(L-2,-1,-1):
    V[t]=[min(T[i][j]+E[j][ob[t+1]]+V[t+1][j] for j in range(n)) for i in range(n)]
prev=o['start'];path='';tot=0
for t in range(L):
    c,j=min((T[prev][j]+E[j][ob[t]]+V[t][j],j) for j in range(n))
    if t==0: tot=c
    path+=o['states'][j];prev=j
a2=f'{tot}|{path}';print(a2[:80])
submit(36,[a1,a2])
