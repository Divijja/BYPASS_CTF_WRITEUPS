import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(52);fin(52,ghost_int(A['observations'][0]['json']),fragpool(B['observations'][0]['json']))
