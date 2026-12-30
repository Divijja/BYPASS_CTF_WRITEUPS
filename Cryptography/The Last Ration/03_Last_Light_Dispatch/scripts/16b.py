import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(16);a1=congr(A['observations'][0]['json']);a2=prism(B);print(a1,a2);fin(16,a1,a2)
