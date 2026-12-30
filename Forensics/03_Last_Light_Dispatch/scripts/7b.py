import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(7);a1=residue(A['observations'][0]['json'],A['observations'][1]['json']);a2=timetable(B['observations'][0]['json'],B['observations'][1]['json']);print(a1,a2);fin(7,a1,a2)
