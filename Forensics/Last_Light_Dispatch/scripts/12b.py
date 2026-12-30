import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(12);a1=recur(A['observations'][0]['json']);a2=choirs(B['observations'][0]['json']);print(a1,a2);fin(12,a1,a2)
