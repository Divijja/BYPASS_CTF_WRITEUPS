import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(49);fin(49,trellis(A),projective(B['observations'][0]['json']))
