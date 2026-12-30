import json,itertools,random,collections
exec(open('chain.py').read())
ev={e['name']:e['json'] for e in json.load(open('note17.json'))['evidence']}
cp=ev['control-points.json'];sv=ev['surveys.json']
T={};bad=[]
for f in sorted({t['frame'] for t in cp['ties']}):
    ts=[t for t in cp['ties'] if t['frame']==f];sols=[]
    for p in ((0,1),(1,0)):
     for s in itertools.product((1,-1),repeat=2):
      for k in cp['scales']:
        g=lambda l,k=k,s=s,p=p:(k*s[0]*l[p[0]],k*s[1]*l[p[1]])
        c=collections.Counter((t['global'][0]-g(t['local'])[0],t['global'][1]-g(t['local'])[1]) for t in ts)
        o,n=c.most_common(1)[0]
        if n>=cp['valid_per_frame']:
            F=lambda l,g=g,o=o:(g(l)[0]+o[0],g(l)[1]+o[1])
            sols.append((F,[t['id'] for t in ts if F(t['local'])!=tuple(t['global'])]))
    assert len(sols)==1,(f,len(sols));T[f]=sols[0][0];bad+=sols[0][1]
G=[(s['id'],T[s['frame']](s['local']),s['square_range']) for s in sv['stations']]
found={}
random.seed(0)
for it in range(60000):
    (_,a,ra),(_,b,rb),(_,c,rc)=random.sample(G,3)
    a11,a12=2*(b[0]-a[0]),2*(b[1]-a[1]);a21,a22=2*(c[0]-a[0]),2*(c[1]-a[1])
    r1=b[0]**2+b[1]**2-a[0]**2-a[1]**2-rb+ra;r2=c[0]**2+c[1]**2-a[0]**2-a[1]**2-rc+ra
    d=a11*a22-a12*a21
    if not d:continue
    x=round((r1*a22-r2*a12)/d);y=round((a11*r2-a21*r1)/d)
    if (x,y) not in found:
        found[x,y]=[i for i,p,r in G if (p[0]-x)**2+(p[1]-y)**2==r]
print(len(G),len(cp["ties"]),collections.Counter(t["frame"] for t in cp["ties"]),collections.Counter(len(v) for v in found.values()),bad)
(t,ok),=[(k,v) for k,v in found.items() if len(v)==19]
a='%d,%d|'%t+','.join(sorted(bad))+'|'+','.join(sorted(i for i,p,r in G if i not in ok));print(a)
json.dump(a,open('a17.json','w'))
unlock(18,a)
