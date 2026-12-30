import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from fractions import Fraction as Fr
import sympy
A,B=load(15);e=A['observations'][0]['json'];C=[(x,y,Fr(u),Fr(v)) for x,y,u,v in e['control']];random.seed(1)
def eqs(x,y,u,v):
    return [[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]],[101*u,101*v]
while True:
    s=random.sample(C,4);M=[];b=[]
    for c in s:m,r=eqs(*c);M+=m;b+=r
    Mx=sympy.Matrix(M)
    if Mx.det()==0:continue
    w=list(Mx.LUsolve(sympy.Matrix(b)))
    H=lambda x,y:((w[0]*x+w[1]*y+w[2])/(w[6]*x+w[7]*y+101),(w[3]*x+w[4]*y+w[5])/(w[6]*x+w[7]*y+101))
    good=sum(H(x,y)==(u,v) for x,y,u,v in C)
    if good>=len(C)-5:break
ph=tuple(sympy.Rational(t) for t in e['photograph']);a1=[f'{x},{y}' for x in range(1,12) for y in range(1,12) if H(x,y)==ph];print(a1,hashlib.sha256(a1[0].encode()).hexdigest()==e['answer_sha256'])
a2=scarred(B['observations'][0]['json']);fin(15,a1[0],a2)
