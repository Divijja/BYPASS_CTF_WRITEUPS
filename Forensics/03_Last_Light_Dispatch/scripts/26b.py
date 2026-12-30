import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(26);a1=align(A['observations'][0]['json']);a2=tsp(B['observations'][0]['json']);print(a1,a2);fin(26,a1,a2)
