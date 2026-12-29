import sys,json,zlib,hashlib,itertools,random;sys.path.append('.');import L
from fractions import Fraction as Fr
P=L.load(4);j=json.loads(P[0][1]['observations.json']);ob=[(x,y,Fr(u),Fr(v)) for x,y,u,v in j['control']]
def rows(x,y,u,v):return [[x,y,1,0,0,0,-u*x,-u*y,101*u],[0,0,0,x,y,1,-v*x,-v*y,101*v]]
def solve(M):
    M=[list(map(Fr,r)) for r in M]
    for c in range(8):
        p=next((i for i in range(c,8) if M[i][c]),None)
        if p is None:return None
        M[c],M[p]=M[p],M[c];M[c]=[v/M[c][c] for v in M[c]]
        for i in range(8):
            if i!=c and M[i][c]:M[i]=[a-M[i][c]*b for a,b in zip(M[i],M[c])]
    return [M[i][8] for i in range(8)]
def app(h,x,y):
    d=h[6]*x+h[7]*y+101
    return ((h[0]*x+h[1]*y+h[2])/d,(h[3]*x+h[4]*y+h[5])/d) if d else None
for s in itertools.combinations(range(len(ob)),4):
    h=solve([r for i in s for r in rows(*ob[i])])
    if h and sum(app(h,x,y)==(u,v) for x,y,u,v in ob)>=len(ob)-5:break
ph=tuple(map(Fr,j['photograph']))
sol=[(x,y) for x in range(1,12) for y in range(1,12) if app(h,x,y)==ph];assert len(sol)==1
a0=f'{sol[0][0]},{sol[0][1]}';assert hashlib.sha256(a0.encode()).hexdigest()==j['answer_sha256']
F=P[1][1];ex=json.loads(F['compound-lexicon.json']);E=[(e['gloss'],e['encoded']) for e in ex['examples']];li=json.loads(F['long-inscription.json']);print(len(E))
def ok(w,d,s):
    if s in d:return d[s]==w
    return all(not(w.startswith(v) or v.startswith(w)) for v in d.values())
def options(g,e,d):
    res=[]
    def rec(i,pos,d2,new):
        if i==3:
            if pos==len(e):res.append(new)
            return
        s=g[i]
        for l in ([len(d2[s])] if s in d2 else (2,3,4)):
            w=e[pos:pos+l]
            if len(w)==l and ok(w,d2,s):rec(i+1,pos+l,{**d2,s:w},{**new,s:w})
    rec(0,0,d,{})
    return res
def bt(d,rem):
    if not rem:return d
    best=None
    for k in rem:
        o=options(*E[k],d)
        if not o:return None
        if best is None or len(o)<len(best[1]):best=(k,o)
        if len(o)==1:break
    k,o=best
    for n in o:
        r=bt({**d,**n},rem-{k})
        if r:return r
sys.setrecursionlimit(5000)
d=bt({},frozenset(range(len(E))));assert d
inv={v:k for k,v in d.items()};x=li['encoded'];msg='';i=0
while i<len(x):
    w=next(x[i:i+l] for l in (2,3,4) if x[i:i+l] in inv);msg+=inv[w];i+=len(w)
print(len(msg),li['symbol_count'],zlib.crc32(msg.encode()),li['crc32'])
assert zlib.crc32(msg.encode())==int(li['crc32'])
L.save(4,a0+'\n'+msg+'|'+','.join(d[s] for s in ex['symbols']))
