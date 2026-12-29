from ac import *; from lib import *; import itertools,random,zlib
from fractions import Fraction
C=folio(10)['cryptograms']
d=C[1]['observations'][0]['json']
x=Fraction(int(d['tag_hex'],16),2**d['denominator_power']);tot=sum(d['weights']);out=''
for _ in range(d['length']):
    c=0
    for ch,w in zip(d['alphabet'],d['weights']):
        if x<Fraction(c+w,tot): break
        c+=w
    out+=ch;x=(x-Fraction(c,tot))*tot/w
print(zlib.crc32(out.encode())==d['crc32']);check(10,1,out)
d=C[0]['observations'][0]['json'];p=d['p'];P=d['probes'];N=len(P);print('probes',N)
pairs=list(itertools.combinations(range(7),2))
rows=[[1]+x+[x[i]*x[j]%p for i,j in pairs] for x,y in P];Y=[y for x,y in P]
for it in range(2000000):
    s=random.sample(range(N),29)
    v=solve([rows[i] for i in s],[Y[i] for i in s],p)
    if v and sum(sum(a*b for a,b in zip(r,v))%p==y for r,y in zip(rows,Y))>=N-18: break
print(it,sum(1 for c in v[8:] if c))
check(10,0,','.join(map(str,v)))
