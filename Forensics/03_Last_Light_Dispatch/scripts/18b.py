import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(18);a1=mirrors(A);a2=postfix(B['observations'][0]['json']);print(a1,a2);fin(18,a1,a2)
