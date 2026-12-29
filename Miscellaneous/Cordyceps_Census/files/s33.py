import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
import heapq
P=load(33)
d=P[0][2]['budgets.json'];I=sorted(d['items'],key=lambda i:i['id']);B=d['budgets']
def solve(fix,target=None):
    M=cp_model.CpModel();X=[M.NewBoolVar('') for _ in I]
    for k in range(len(B)): M.Add(sum(x*i['costs'][k] for x,i in zip(X,I))<=B[k])
    for j,v in fix.items(): M.Add(X[j]==v)
    obj=sum(x*i['value'] for x,i in zip(X,I))
    if target is None: M.Maximize(obj)
    else: M.Add(obj==target)
    S=cp_model.CpSolver();r=S.Solve(M)
    return None if r not in(2,4) else S.Value(obj)
best=solve({});fix={}
for j in range(len(I)):
    fix[j]=1
    if solve(fix,best) is None: fix[j]=0
a1='%d|'%best+','.join(I[j]['id'] for j in fix if fix[j])
n=P[1][2]['network.json']
for k in ('energy','risk','deadline','permit_color','permit_discount','change_fee'): n[k]=int(n[k])
adj=collections.defaultdict(list)
for e in n['edges']: adj[e[1]].append(e)
start,end=n['nodes'][0],n['nodes'][-1];c0,c1=n['checkpoints'];full=0
for e in n['edges']: full|=1<<e[7]
h=[(0,0,(start,),'',0,0,-1,0,0)];seen=collections.defaultdict(list)
while h:
    cost,t,path,vid,en,rk,col,mask,fl=heapq.heappop(h);u=path[-1]
    if fl==0 and u==c0: fl=1
    if fl==1 and u==c1: fl=2
    if u==end and fl==2 and mask==full and vid: break
    L=seen[(u,mask,fl,col,vid)]
    if any(a<=t and b<=en and c<=rk and (dd<cost or q<=path) for dd,a,b,c,q in L): continue
    L.append((cost,t,en,rk,path))
    for eid,_,v,toll,dur,ee,r,color,per,ph,sp in adj[u]:
        dep=t
        while (dep-ph)%per>=sp: dep+=1
        arr=dep+dur
        if arr>n['deadline'] or en+ee>n['energy'] or rk+r>n['risk']: continue
        fee=n['change_fee'] if col>=0 and col!=color else 0
        opts=[(toll,vid)]
        if fl>=1 and not vid and color==n['permit_color']: opts.append((max(0,toll-n['permit_discount']),eid))
        for tl,vv in opts: heapq.heappush(h,(cost+tl+fee,arr,path+(v,),vv,en+ee,rk+r,color,mask|1<<color,fl))
a2='>'.join(path)+'|%s|%d|%d'%(vid,cost,t)
print(a1,a2);open('a33.txt','w').write(a1+'\n'+a2)
