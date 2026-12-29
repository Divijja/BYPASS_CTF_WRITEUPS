from h import *; from sympy.ntheory import discrete_log; from sympy.ntheory.modular import crt
R=get(22)['observations']['rows']
N=int(crt([q for p,q,g,w in R],[int(discrete_log(p,w,g,q)) for p,q,g,w in R])[0]);print(N);submit(22,N)
