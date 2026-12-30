from t0 import *
x=data(1,1);print(x.keys(),[k for k in x if k not in('known','parities')], {k:x[k] for k in x if k not in('known','parities')})
eqs=[(1<<int(i),v) for i,v in x['known'].items()]+[(sum(1<<c for c in p['cells']),p['parity']) for p in x['parities']]
x0,null=gf2(169,eqs);print(len(null))
s=''.join(str(x0>>i&1) for i in range(169))
print([zlib.crc32(s.encode())])
a1=open('ans01.txt').read().split('\n')[0]  # written by loom.py
answer(1,[a1,s])
