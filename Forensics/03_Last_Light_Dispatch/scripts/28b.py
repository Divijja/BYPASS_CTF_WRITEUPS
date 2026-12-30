import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(28);a1=colcipher(A['observations'][0]['json']);a2=textile(B['observations']);print(a1,a2);fin(28,a1,a2)
