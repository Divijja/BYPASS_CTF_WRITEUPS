import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(43);a1=unglossed(A);a2=phasemesh(B['observations'][0]['json']);fin(43,a1,a2)
