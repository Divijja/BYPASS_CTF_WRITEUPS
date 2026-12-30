import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(6);a1=cargo(A['observations'][0]['json']);a2=parity(B['observations'][0]['json']);print(a1);fin(6,a1,a2)
