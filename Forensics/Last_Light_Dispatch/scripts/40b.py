import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(40);a1=spectrum(A['observations']);a2=quadrature(B['observations'][0]['json']);print(a1,a2);fin(40,a1,a2)
