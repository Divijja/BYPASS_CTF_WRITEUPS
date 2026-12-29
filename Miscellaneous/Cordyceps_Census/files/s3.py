import sys;sys.path.insert(0,'.')
from lib import *
import heapq
P=load(3)
g=P[0][2]['gate-experiments.json'];n=P[0][2]['network.json']
G={};txt=[]
for x in sorted(g['gates'],key=lambda x:x['gate']):
    sols=[(p,a,s) for p in range(3,10) for a in range(p) for s in range(1,p) if sum(int((t-a)%p<s)!=o for t,o in x['observations'])==x['faults']]
    assert len(sols)==1,(x['gate'],sols)
    G[x['gate']]=sols[0]; txt.append('%s:%d,%d,%d'%(x['gate'],*sols[0]))
adj=collections.defaultdict(list)
for e in n['edges']: adj[e[1]].append(e)
start,end=n['nodes'][0],n['nodes'][-1]; c0,c1=n['checkpoints']
allc=len({e[7] for e in n['edges']}); full=(1<<allc)-1
h=[(0,0,(start,),'',0,0,None,0,0)]
seen=collections.defaultdict(list)
while h:
    cost,t,path,vid,en,rk,col,mask,fl=heapq.heappop(h)
    u=path[-1]
    if u==c0: fl|=1
    if u==c1: fl|=2
    if u==end and fl==3 and mask==full and vid: break
    L=seen[(u,mask,fl,col,vid)]
    if any(a<=t and b<=en and c<=rk and (d<cost or q<=path) for d,a,b,c,q in L): continue
    L.append((cost,t,en,rk,path))
    for eid,_,v,toll,dur,ee,r,color,gate in adj[u]:
        p,a,s=G[gate]; dep=t
        while (dep-a)%p>=s: dep+=1
        arr=dep+dur
        if arr>n['deadline'] or en+ee>n['energy'] or rk+r>n['risk']: continue
        fee=n['change_fee'] if col is not None and col!=color else 0
        opts=[(toll,vid)]
        if fl&1 and not vid and color==n['permit_color']: opts.append((max(0,toll-n['permit_discount']),eid))
        for tl,vv in opts:
            heapq.heappush(h,(cost+tl+fee,arr,path+(v,),vv,en+ee,rk+r,color,mask|1<<color,fl))
a1=';'.join(txt)+'|'+'>'.join(path)+'|%s|%d|%d'%(vid,cost,t)
t=P[1][2]['tracks.json']; X0,Y0=t['anchored_position']
F=t['frames']; sets=[(f['tick'],set(map(tuple,f['points']))) for f in F]
T=lambda k:k*(k-1)//2
(t1,s1),(t2,s2)=sets[1],sets[2]
def axis(i,c0):
    r={}
    for v in range(-20,21):
        for a in range(-3,4):
            r[(v,a)]=1
    return r
res=[]
vals=range(-20,21);acc=range(-3,4)
for vx in vals:
  for ax in acc:
    cand=[(tk,{p[1] for p in s if p[0]==X0+vx*tk+ax*T(tk)}) for tk,s in sets[1:]]
    if all(c for _,c in cand):
      for vy in vals:
        for ay in acc:
          if all(Y0+vy*tk+ay*T(tk) in c for tk,c in cand): res.append((vx,vy,ax,ay))
assert len(res)==1,res
vx,vy,ax,ay=res[0]
a2='%d,%d,%d,%d,%d,%d|'%(X0,Y0,vx,vy,ax,ay)+';'.join('%d,%d'%(X0+vx*k+ax*T(k),Y0+vy*k+ay*T(k)) for k,_ in sets)
open('a3.txt','w').write(a1+'\n'+a2); print(a1[-200:]); print(a2[:80])
