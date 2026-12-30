import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(27);a1=causal(A['observations'][0]['json']);a2=bitbus(B['observations'][0]['json']);print(a1,a2);fin(27,a1,a2)
