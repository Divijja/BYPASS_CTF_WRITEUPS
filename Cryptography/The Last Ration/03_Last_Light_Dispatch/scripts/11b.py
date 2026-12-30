import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(11);a1=foundry(A['observations'][0]['json']);a2=shares(B['observations'][0]['json']);print(a1,a2);fin(11,a1,a2)
