from ac import *; from util import *
C=folio(18)['cryptograms']
d=C[0]['observations'][0]['json'];v=[int(x) for x in d['terminal']]
for i,jj,c in reversed(d['operations']):
    assert i!=jj; v[i]-=c*v[jj]**2
check(18,0,j(v))
d=C[1]['observations'][0]['json'];S=d['states'];n=len(S);T=d['transition_cost'];E=d['emission_cost'];O=d['observations'];N=len(O)
F=[[None]*n for _ in range(N)]  # cost from state s at time t to end, incl emission
for s in range(n): F[N-1][s]=E[s][O[-1]] if s==d['terminal'] else 10**9
for t in range(N-2,-1,-1):
    for s in range(n): F[t][s]=E[s][O[t]]+min(T[s][u]+F[t+1][u] for u in range(n))
prev=d['start'];path='';total=min(T[prev][s]+F[0][s] for s in range(n))
for t in range(N):
    s=min(range(n),key=lambda s:(T[prev][s]+F[t][s],s));path+=S[s];prev=s
check(18,1,'%d|%s'%(total,path))
