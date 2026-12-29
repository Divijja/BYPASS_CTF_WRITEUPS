from h import *; from itertools import product
from sympy.ntheory.modular import crt
from sympy.ntheory import sqrt_mod
o=get(6)['observations']
P=[r[0] for r in o['rows']]
roots=[sqrt_mod(v,p,True) for p,v in o['rows']]
from math import prod
for c in product(*roots):
    N=int(crt(P,list(c))[0])
    if N%o['check_modulus']==o['check']: print(N);submit(6,N);break
