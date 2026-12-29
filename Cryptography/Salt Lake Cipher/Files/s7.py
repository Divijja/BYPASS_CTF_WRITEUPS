from h import *; from sympy.ntheory import discrete_log
o=get(7)['observations'];p=o['p']
r=[int(discrete_log(p,w,o['g'])) for w in o['witnesses']];print(r);submit(7,r)
