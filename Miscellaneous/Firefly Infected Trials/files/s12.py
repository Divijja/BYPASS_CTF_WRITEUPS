from lib import *
x=load(12)['data'];v=list(x['terminal'])
for (a,b),s in list(zip(x['comparators'],x['swap_bits']))[::-1]:
    if str(s)=='1':v[a],v[b]=v[b],v[a]
submit(12,v)
