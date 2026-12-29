from ac import *; from lib import *
C=folio(5)['cryptograms']
d=C[0]['observations'][0]['json'];p=257
F=bw([(x,(y-pow(x,9,p))%p) for x,y in d['observations']],8,5,p)
F=(F+[0]*9)[:9]+[1]
check(5,0,','.join(str(x) for x in range(p) if peval(F,x,p)==0))
d=C[1]['observations'][0]['json']
inv={c:b for a,b,c in d['probes']}
check(5,1,','.join(str(inv[t]) for t in d['target']))
