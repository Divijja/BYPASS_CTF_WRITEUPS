import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
sys.setrecursionlimit(100000)
A,B=load(36);g={o['name']:o['json'] for o in A['observations']};S=g['short-reads.json'];K=S['k'];L=S['length']
rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
c=Counter(S['reads']);can=Counter()
for r,n in c.items():can[min(r,rc(r))]+=n
mult={k:round(v/S['nominal_depth']) for k,v in can.items() if round(v/S['nominal_depth'])>0}
print(sum(mult.values()),L,Counter(mult.values()))
# oriented multiplicity dict
M=Counter()
for k,m in mult.items():M[k]+=m
def take(km):
    k=min(km,rc(km));return k
anc=S['anchor'];assert take(anc) in mult
pref=defaultdict(list)
for k in mult:
    for o in {k,rc(k)}:pref[o[:-1]].append(o)
br=g['paired-reads.json']['bridges'];sols=[]
def check(seq):
    s2=seq+seq[:K+100]
    for b in br:
        d=b['start_distance'];ok=False
        for l,r in((b['left'],b['right']),(rc(b['right']),rc(b['left']))):
            for i in range(L):
                if s2[i:i+K]==l and s2[(i+d)%L:(i+d)%L+K]==r:ok=True;break
            if ok:break
        if not ok:return False
    return True
rem=dict(mult);seq=list(anc);rem[take(anc)]-=1;cnt=[0]
def dfs():
    if len(sols)>3 or cnt[0]>2000000:return
    cnt[0]+=1
    if len(seq)==L:
        s=''.join(seq)
        # closure: remaining windows wrapping
        s2=s+s[:K-1];need=Counter(take(s2[i:i+K]) for i in range(L))
        if all(need[k]==v for k,v in mult.items()) and len(need)==len(mult) and check(s):sols.append(s)
        return
    suf=''.join(seq[-(K-1):])
    for nx in sorted(set(pref[suf])):
        t=take(nx)
        if rem.get(t,0)>0:
            rem[t]-=1;seq.append(nx[-1]);dfs();seq.pop();rem[t]+=1
dfs();print(len(sols),cnt[0]);a1=sols[0]
e=B['observations'][0]['json'];I=e['impulses'];n=len(I)
import numpy as np
rg=lambda k:np.arange(e[k][0],e[k][1]+1)
X0,V0,D=[q.ravel() for q in np.meshgrid(rg('initial_x_bounds'),rg('initial_v_bounds'),rg('divisors'),indexing='ij')]
x,v=X0.copy(),V0.copy()
for t in range(n):v=v+I[t]-x//D;x=x+v
ok=(x==e['final_position'])&(v>=e['final_velocity_bounds'][0])&(v<=e['final_velocity_bounds'][1]);X0,V0,D,vf=X0[ok],V0[ok],D[ok],v[ok]
x,v=X0.copy(),V0.copy();H=[x]
for t in range(n):v=v+I[t]-x//D;x=x+v;H.append(x)
H=np.array(H).T;R=e['readings'];res=[]
for k in rg('clock_shifts'):
    q=[r for r in R if 0<=r["tick"]+k+1<=n];ix=[r["tick"]+k+1 for r in q];s=np.array([r['sensor'] for r in q])
    for gg in e['gain_options']:
        b=s-gg*H[:,ix];b.sort(1);w=len(R)-e['corrupt_count']-2
        hit=(b[:,w-1:]==b[:,:b.shape[1]-w+1])
        for i in np.nonzero(hit.any(1))[0]:
            bi=int(b[i][hit[i].argmax()]);bad=[r['tick'] for r in R if r not in q or r['sensor']!=gg*H[i,r["tick"]+k+1]+bi]
            res.append((len(bad),(int(X0[i]),int(V0[i]),int(D[i]),int(vf[i]),int(k),gg,bi),sorted(bad)))
res.sort();print(res[:3])
for r in res[:4]:
    a2=','.join(map(str,r[1]))+'|'+','.join(map(str,r[2]))
    if unlock(37,[a1,a2]):fin(36,a1,a2);break
else:print('fail',len(sols))
