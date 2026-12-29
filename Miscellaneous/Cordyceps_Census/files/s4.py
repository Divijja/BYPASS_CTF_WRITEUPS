import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np
P=load(4)
d=P[0][2]['compound-lexicon.json']; L=d['long-inscription.json'] if False else P[0][2]['long-inscription.json']
ex=[(e['gloss'],e['encoded']) for e in d['examples']]
def segs(g,w,D):
    def rec(i,pos,new):
        if i==len(g):
            if pos==len(w): yield dict(new)
            return
        c=g[i]; cur=new.get(c,D.get(c))
        if cur:
            if w.startswith(cur,pos): yield from rec(i+1,pos+len(cur),new)
            return
        for l in (2,3,4):
            s=w[pos:pos+l]
            if len(s)<l: break
            if any(a.startswith(s) or s.startswith(a) for a in itertools.chain(D.values(),new.values())): continue
            new[c]=s; yield from rec(i+1,pos+l,new); del new[c]
    yield from rec(0,0,{})
sols=[]
def solve(D,rem):
    if len(sols)>20: return
    if not rem: sols.append(dict(D)); return
    best=None
    for k,(g,w) in enumerate(rem):
        o=list(segs(g,w,D))
        if best is None or len(o)<len(best[1]): best=(k,o)
        if len(o)<=1: break
    k,o=best; r=rem[:k]+rem[k+1:]
    for n in o:
        D.update(n); solve(D,r)
        for c in n: del D[c]
solve({},ex)
res=set()
for D in sols:
    inv={v:k for k,v in D.items()}; s=L['encoded'];i=0;o=''
    while i<len(s):
        for l in (2,3,4):
            if s[i:i+l] in inv: o+=inv[s[i:i+l]]; i+=l; break
        else: break
    if i==len(s) and len(o)==L['symbol_count'] and zlib.crc32(o.encode())==L['crc32']: res.add((o,tuple(sorted(D.items()))))
print(len(sols),len(res))
o,D=res.pop(); D=dict(D)
print({k:d[k] for k in d if k!='examples'}, list(P[0][2]))
extra=[v for k,v in P[0][2].items() if k not in('compound-lexicon.json','long-inscription.json')]; print(str(extra)[:600])
open('s4d.json','w').write(json.dumps([o,D]))
q=P[1][2]['observations.json']; p=q['p']; x=np.arange(p,dtype=np.int64); y=np.zeros(p,dtype=np.int64)
for c in q['coefficients'][::-1]: y=(y*x+c)%p
a2=','.join(map(str,np.nonzero(y==0)[0]))
assert hashlib.sha256(a2.encode()).hexdigest()==q['answer_sha256']
open('s4r.txt','w').write(a2)
a1=o+'|'+','.join(D[c] for c in d['symbols'])
open('a4.txt','w').write(a1+'\n'+a2)
