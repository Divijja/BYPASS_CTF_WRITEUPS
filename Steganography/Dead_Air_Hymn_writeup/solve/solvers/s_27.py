import ast
from functools import lru_cache
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def pend(j):
    d=j['observations'][0]['json'];imp=L(d['impulses']);fp=int(d['final_position'])
    vlo,vhi=L(d['final_velocity_bounds']);xl,xh=L(d['initial_x_bounds']);a,b=L(d['initial_v_bounds']);dl,dh=L(d['divisors']);kl,kh=L(d['clock_shifts'])
    gains=L(d['gain_options']);bl,bh=L(d['bias_bounds']);nc=int(d['corrupt_count']);rd=L(d['readings'])
    t=np.array([r['tick'] for r in rd]);s=np.array([r['sensor'] for r in rd],np.int64)
    X0,V0=[g.ravel() for g in np.meshgrid(np.arange(xl,xh+1),np.arange(a,b+1),indexing='ij')]
    sols=[]
    for dv in range(dl,dh+1):
        x=X0.astype(np.int64);v=V0.astype(np.int64);H=np.empty((len(imp),len(x)),np.int64)
        for i,u in enumerate(imp):
            v=v+u-x//dv;x=x+v;H[i]=x
        for c in np.nonzero((x==fp)&(v>=vlo)&(v<=vhi))[0]:
            for k in range(kl,kh+1):
                idx=t+k
                ok=(idx>=0)&(idx<len(imp))
                for g in gains:
                    res=s[ok]-g*H[idx[ok],c]
                    u,n=np.unique(res,return_counts=True);m=n.argmax()
                    if n[m]==len(rd)-nc and bl<=u[m]<=bh:
                        good=np.zeros(len(rd),bool);good[np.nonzero(ok)[0]]=res==u[m]
                        sols.append(f"{X0[c]},{V0[c]},{dv},{v[c]},{k},{g},{u[m]}|"+','.join(map(str,sorted(t[~good].tolist()))))
    assert len(sols)==1,sols[:5]
    return sols[0]
def cargo(j):
    d=j['observations'][0]['json'];w=L(d['weights']);C=int(d['capacity']);n=len(w)
    bad=[set() for _ in w]
    for a,b in L(d['incompatibilities']): bad[a].add(b);bad[b].add(a)
    def bins(rem):
        first=min(rem);r=sorted(rem)
        def rec(cur,load,start):
            yield cur
            for p in range(start,len(r)):
                i=r[p]
                if load+w[i]<=C and not bad[i]&set(cur): yield from rec(cur+[i],load+w[i],p+1)
        yield from rec([first],w[first],1)
    @lru_cache(None)
    def mn(rem):
        return 0 if not rem else 1+min(mn(rem-frozenset(b)) for b in bins(rem))
    rem=frozenset(range(n));total=mn(rem);out=[]
    while rem:
        for b in bins(rem):
            if mn(rem-frozenset(b))==mn(rem)-1: break
        out.append(b);rem-=frozenset(b)
    return f"{total}|"+';'.join(','.join(map(str,b)) for b in out)
SOLVERS={'Black Pendulum: Phantom Clock':pend,'Sealed Cargo':cargo}
