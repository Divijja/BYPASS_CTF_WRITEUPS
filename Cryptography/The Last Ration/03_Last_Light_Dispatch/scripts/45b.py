import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from fractions import Fraction as Fr
from math import isqrt
A,B=load(45);e=A['observations'][0]['json'];C={}
for ch in {t[0] for t in e['tie_points']}:
    T=[(u,l) for c,u,l in e['tie_points'] if c==ch];cnt=Counter()
    for (u1,l1),(u2,l2),(u3,l3) in itertools.combinations(T,3):
        try:
            d1=Fr(l2-l1,u2-u1);d2=Fr(l3-l2,u3-u2);a=(d2-d1)/(u3-u1);b=d1-a*(u1+u2);c=l1-a*u1*u1-b*u1
        except ZeroDivisionError:continue
        if a>0 and a.denominator==b.denominator==c.denominator==1:cnt[(int(a),int(b),int(c))]+=1
    C[ch]=cnt.most_common(1)[0][0]
out=[]
for ch,l in e['targets']:
    a,b,c=C[ch];D=b*b-4*a*(c-l);r=isqrt(D);s=[t for t in {(-b+r)//(2*a),(-b-r)//(2*a)} for t in range(t-2,t+3) if 0<=t<100000 and a*t*t+b*t+c==l]
    s=set(s);assert len(s)==1,s;out.append(s.pop())
a1=','.join(map(str,out));print(hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
fin(45,a1,press(B['observations'][0]['json']))
