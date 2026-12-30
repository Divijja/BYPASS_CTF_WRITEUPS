from lib import *
import itertools
G=files(9);O=G[0][1]['observations.json']
P=permmask([(x+[__import__('functools').reduce(lambda a,b:a^b,x)] if len(x)==6 else x,y) for x,y in O['probes']],7);b=b''
for t in O['target']:
    x=unpm(P,t);i=x.index(None);s=0
    for v in x:s^=v or 0
    x[i]=s;b+=bytes(x[:6])
a1=b.decode();print(a1,chk(a1,O))
O=G[1][1]['observations.json'];print(O.keys())
P=permmask(O['assembly'],4)
def st(r,o,a,b,c,s=1):
    if o==0:r[a]^=r[b]^r[c]
    elif o==1:r[a]=r[a]+s*(r[b]-r[c])&255
    elif o==2:
        n=s*(r[b]&7)&7;r[a]=((r[a]<<n)|(r[a]>>(8-n)))&255
    else:r[a],r[b]=r[b],r[a]
T=[(b,[unpm(P,i) for i in I],e) for b,I,e in O['traces']];cs=sorted({i[0] for t in T for i in t[1]});print(cs)
for q in itertools.permutations(range(4)):
    M=dict(zip(cs,q))
    for b,I,e in T:
        r=list(b)
        for o,x,y,z in I:st(r,M[o],x,y,z)
        if r!=e:break
    else:
        r=list(O['terminal'])
        for i in reversed(O['program']):
            o,x,y,z=unpm(P,i);st(r,M[o],x,y,z,-1)
        a2=bytes(r).hex();print(M,a2,chk(a2,O))
nxt(9,[a1,a2])
