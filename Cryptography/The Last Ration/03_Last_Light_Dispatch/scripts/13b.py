import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(13);a1=rational(A['observations'][0]['json']);a2=stable(B['observations'][0]['json']);print(a1,a2);fin(13,a1,a2)
