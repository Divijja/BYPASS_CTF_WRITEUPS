import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(23);a1=ghost_int(A['observations'][0]['json'])
g={o['name']:o['json'] for o in B['observations']};rc=g['relative-control.json'];br=g['beacon-ranges.json']
print(Counter((t['a'],t['b']) for t in rc['ties']))
RT=[(pm,sg) for pm in itertools.permutations(range(3)) for sg in itertools.product((1,-1),repeat=3)]
def ap(T,p):(pm,sg),s,t=T;return tuple(sg[i]*s*p[pm[i]]+t[i] for i in range(3))
TF={'F0':(((0,1,2),(1,1,1)),1,(0,0,0))}
while len(TF)<5:
    for t0 in rc['ties']:pass
    prog=False
    for fa in rc['frames']:
        if fa in TF:continue
        C=Counter()
        for t in rc['ties']:
            for x,y,lx,ly in((t['a'],t['b'],'a_local','b_local'),(t['b'],t['a'],'b_local','a_local')):
                if x==fa and y in TF:
                    G=ap(TF[y],t[ly])
                    for r in RT:
                        for s in rc['scales']:
                            q=ap((r,s,(0,0,0)),t[lx]);C[(r,s,tuple(G[i]-q[i] for i in range(3)))]+=1
        if C:
            k,v=C.most_common(1)[0];print(fa,v,C.most_common(2)[1][1]);TF[fa]=k;prog=True
    assert prog
badT=sorted(t['id'] for t in rc['ties'] if ap(TF[t['a']],t['a_local'])!=ap(TF[t['b']],t['b_local']))
S=[(s['id'],np.array(ap(TF[s['frame']],s['local']),float),s['squared_range']) for s in br['stations']];best=None
lo,hi=br['bounds']
for c in itertools.combinations(range(len(S)),4):
    P=[S[i] for i in c];p0,d0=P[0][1],P[0][2]
    M=np.array([2*(p[1]-p0) for p in P[1:]]);y=np.array([d0-p[2]+p[1]@p[1]-p0@p0 for p in P[1:]])
    try:x=np.linalg.solve(M,y)
    except np.linalg.LinAlgError:continue
    if abs(x-x.round()).max()>1e-6:continue
    x=x.round()
    if not all(lo<=v<=hi for v in x):continue
    g_=[s[0] for s in S if ((s[1]-x)**2).sum()==s[2]]
    if len(g_)==br['genuine_ranges']:best=(x,g_);break
x,g_=best;a2=','.join(str(int(v)) for v in x)+'|'+','.join(badT)+'|'+','.join(sorted(s[0] for s in S if s[0] not in g_))
print(a1,a2);fin(23,a1,a2)
