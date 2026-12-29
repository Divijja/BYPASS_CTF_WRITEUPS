from h import *; from sympy import Poly,symbols,GF
o=get(11)['observations'];x=symbols('x')
P=lambda c:Poly(c[::-1],x,modulus=o['p'])
g=P(o['A']).gcd(P(o['B'])).monic()
submit(11,[int(c)%o['p'] for c in g.all_coeffs()[::-1]])
