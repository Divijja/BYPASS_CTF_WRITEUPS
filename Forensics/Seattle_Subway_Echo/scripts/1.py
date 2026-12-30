import sys;sys.path.insert(0,'.')
from el import *
print([len(r) for r in recs()]);print(unlock(1,open('dispatch','rb').read()) is not None);show(1)
