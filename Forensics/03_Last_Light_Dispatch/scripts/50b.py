import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(50);fin(50,ghostcoupled(A),logbook(B))
