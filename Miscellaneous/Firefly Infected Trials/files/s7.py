from lib import *
from fractions import Fraction
x=load(7)['data'];p=x['input_true_numerators'];n=len(p);tot=0
for m in range(1<<n):
    w=[(m>>i)&1 for i in range(n)];wt=1
    for i in range(n):wt*=p[i] if w[i] else 10-p[i]
    for (a,b),o in zip(x['edges'],x['operations']):w.append(F[o](w[a],w[b]))
    tot+=w[-1]*wt
f=Fraction(tot,10**n);submit(7,[f.numerator,f.denominator])
