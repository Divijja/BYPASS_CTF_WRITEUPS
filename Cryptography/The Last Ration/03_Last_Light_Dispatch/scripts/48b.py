import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(48);fin(48,phasemesh(A['observations'][0]['json']),serpentine(B['observations'][0]['json']))
