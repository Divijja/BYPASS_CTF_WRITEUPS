from lib import *
import itertools
from math import isqrt
from collections import Counter,defaultdict
e=json.load(open('n16.txt'))['evidence'][0]['json'];F={};false=[]
for fr in range(4):
    C=[c for c in e['calibration'] if c[1]==fr];c=Counter()
    for t in itertools.combinations(C,3):
        (x1,y1),(x2,y2),(x3,y3)=[q[2:4] for q in t]
        a,b,p,q=x2-x1,y2-y1,x3-x1,y3-y1;d=a*q-b*p
        if not d:continue
        m=[]
        for k in(4,5):
            u,v=t[1][k]-t[0][k],t[2][k]-t[0][k];A,B=u*q-b*v,a*v-u*p
            if A%d or B%d:break
            A//=d;B//=d;m.append((A,B,t[0][k]-A*x1-B*y1))
        else:c[tuple(m)]+=1
    f=lambda m,x,y:tuple(r[0]*x+r[1]*y+r[2] for r in m)
    m=c.most_common(1)[0][0];F[fr]=m;bad=[q[0] for q in C if f(m,*q[2:4])!=tuple(q[4:])];false+=bad;print(m,c.most_common(2),len(bad))
H=defaultdict(set)
for i,fr,x,y,d in e['ranges']:
    X,Y=f(F[fr],x,y);R=isqrt(d)
    for dx in range(-R,R+1):
        s=d-dx*dx;r=isqrt(s)
        if r*r==s:H[X+dx,Y+r].add(i);H[X+dx,Y-r].add(i)
top=sorted(H.items(),key=lambda z:-len(z[1]))[:4];print([(k,len(v)) for k,v in top])
(x,y),g=top[0]
a=f'{x},{y}|'+','.join(sorted(false))+'|'+','.join(sorted(r[0] for r in e['ranges'] if r[0] not in g));print(a);t=unlock(17,a)
if t: open('a16','w').write(a);show(t,24000)
