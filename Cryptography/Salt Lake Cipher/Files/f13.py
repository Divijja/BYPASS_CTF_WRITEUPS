from ac import *; from util import *; from sympy.ntheory import discrete_log
C=folio(13)['cryptograms']
d=C[0]['observations'][0]['json'];p=d['p']
m={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
F=bw([(m[a,b],c) for a,b,c in d['shares']],11,9,p)
check(13,0,j((F+[0]*12)[:12]))
d=C[1]['observations'][0]['json'];p=d['p']
E=[int(discrete_log(p,y,g)) for g,y in d['calibration']];print(E)
out=bytes(pow(c,pow(E[i%8],-1,p-1),p) for i,c in enumerate(d['target']))
print(out);check(13,1,out.rstrip(b'\0').decode())
