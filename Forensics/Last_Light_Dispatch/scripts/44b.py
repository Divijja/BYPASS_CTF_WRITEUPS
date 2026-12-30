import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(44);a1=steg8(A['observations'][0]['json']);e=B['observations'][0]['json']
for fmt in('{X}({t})','{X}(0)','{X}'):
    a2=cyk(e,fmt)
    if unlock(45,[a1,a2]):print(fmt);fin(44,a1,a2);break
else:print('fail',a1,a2)
