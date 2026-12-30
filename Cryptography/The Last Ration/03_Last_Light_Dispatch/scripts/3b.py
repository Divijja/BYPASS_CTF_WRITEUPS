import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from tele import tele
import itertools
from math import isqrt
from collections import defaultdict,Counter
A,B=load(3);c=A['observations'][0]['json'];s=A['observations'][1]['json'];F={};bad=[]
def ap(t,p):
    pm,sg,k,tx,ty=t;return (sg[0]*k*p[pm[0]]+tx,sg[1]*k*p[pm[1]]+ty)
for fr in sorted({t['frame'] for t in c['ties']}):
    T=[t for t in c['ties'] if t['frame']==fr];C=Counter()
    for pm in((0,1),(1,0)):
        for sg in itertools.product((1,-1),repeat=2):
            for k in c['scales']:
                for t in T:
                    g=ap((pm,sg,k,0,0),t['local']);C[(pm,sg,k,t['global'][0]-g[0],t['global'][1]-g[1])]+=1
    print(fr,C.most_common(3));F[fr]=C.most_common(1)[0][0];bad+=[t['id'] for t in T if list(ap(F[fr],t['local']))!=t['global']]
H=defaultdict(set);lim=s['limit']
for st in s['stations']:
    X,Y=ap(F[st['frame']],st['local']);d=st['square_range'];R=isqrt(d)
    for dx in range(-R,R+1):
        x=X+dx
        if abs(x)>lim:continue
        q=d-dx*dx;r=isqrt(q)
        if r*r==q:
            for y in{Y+r,Y-r}:
                if abs(y)<=lim:H[x,y].add(st['id'])
top=sorted(H.items(),key=lambda z:-len(z[1]))[:3];print([(k,len(v)) for k,v in top])
(x,y),g=top[0];a1=f'{x},{y}|'+','.join(sorted(bad))+'|'+','.join(sorted(t['id'] for t in s['stations'] if t['id'] not in g))
S=tele(B['observations'][0]['json']);print(a1,S);a2,=S
fin(3,a1,a2)
