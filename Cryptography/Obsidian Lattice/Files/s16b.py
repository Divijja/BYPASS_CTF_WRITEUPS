from chain import *; from util import *
o=obs(load(16)['cryptograms'][1])['fractional.json']
N,D,bad=rational(o['rows'],5,4,12,o['prime']);print(len(bad))
j=lambda v:','.join(map(str,v))
a2=j(N)+'|'+j(D)+'|'+j(bad);print(a2)
submit(16,[open('a16p').read(),a2])
