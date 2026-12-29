import sys,json,hashlib;sys.path.append('.');import L
from collections import Counter,defaultdict
P=L.load(16);j=json.loads(P[0][1]['observations.json']);pr=j['probes'];perm=[];mask=[]
for i in range(7):
    (p,m),n=Counter((p,e[i]^l[p]) for l,e in pr for p in range(7)).most_common(1)[0];perm.append(p);mask.append(m);print(n,len(pr),end='; ')
assert len(set(perm))==7;o=bytearray()
for t in j['target']:
    r=[None]*7
    for i,v in enumerate(t):
        if v is not None:r[perm[i]]=v^mask[i]
    x=0
    for v in r:
        if v is not None:x^=v
    r=[x if v is None else v for v in r];o+=bytes(r[:6])
while o and o[-1]==0:o.pop()
assert hashlib.sha256(o).hexdigest()==j['answer_sha256'];a0=o.decode()
j=json.loads(P[1][1]['clock-register.json']);G=defaultdict(list)
for c in j['calibration']:G[c['device']].append((c['reference'],c['raw']))
gains=j['gain_options'];lo,hi=j['bias_bounds'];plo,phi=j['step_period_bounds'];fit={}
for d,p in sorted(G.items()):
    c=Counter((g,y-g*t-t//q,q) for g in gains for q in range(plo,phi+1) for t,y in p)
    (g,b,q),n=max(((k,n) for k,n in c.items() if lo<=k[1]<=hi),key=lambda z:z[1]);print(d,g,b,q,n,len(p));fit[d]=(g,b,q)
ev=[]
for e in j['events']:
    g,b,q=fit[e['device']];r=e['raw'];t=int((r-b)/(g+1/q))
    s=[x for x in range(t-20,t+20) if g*x+b+x//q==r];assert len(s)==1,s;ev.append((s[0],e['id']))
ev.sort()
L.save(16,a0+'\n'+','.join(i for t,i in ev)+'|'+';'.join(f'{d}:{g},{b},{q}' for d,(g,b,q) in sorted(fit.items())))
