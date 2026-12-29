import sys,json,hashlib;sys.path.append('.');import L,lib
from collections import Counter,defaultdict
P=L.load(14);j=json.loads(P[0][1]['parallel-corpus.json']);D=defaultdict(Counter);num=defaultdict(Counter);ten=defaultdict(Counter)
def split(u):
    w=u.split();s=[x for x in w if x[:2]=='qu'];o=[x for x in w if x[:2]=='za'];v=[x for x in w if x[:2] not in('qu','za')]
    assert len(s)==len(o)==len(v)==1,u;return s[0],v[0],o[0]
for e in j['examples']:
    s,v,o=split(e['utterance']);g=e['gloss']
    for w,n,m in ((s,g[0],g[1]),(o,g[3],g[4])):
        if n!='?':D['n'+w[2:]][n]+=1
        num[w[-2:]][m]+=1
    if g[2]!='?':D['v'+v[:-2]][g[2]]+=1
    ten[v[-2:]][g[5]]+=1
print(dict(num),dict(ten),[ (k,dict(c)) for k,c in D.items() if len(c)>1])
out=[]
for q in j['queries']:
    s,v,o=split(q);f=lambda k:D[k].most_common(1)[0][0]
    for k in ('n'+s[2:],'n'+o[2:],'v'+v[:-2]):assert k in D,(q,k)
    out.append('-'.join([f('n'+s[2:]),num[s[-2:]].most_common(1)[0][0],f('v'+v[:-2]),f('n'+o[2:]),num[o[-2:]].most_common(1)[0][0],ten[v[-2:]].most_common(1)[0][0]]))
a0='|'.join(out)
j=json.loads(P[1][1]['observations.json']);p=int(j['p']);print(set(k for k in j))
pts=[]
X={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
for u,v,y in j['shares']:pts.append((X[u,v],y))
h=lib.ransac([[pow(x,k,p) for k in range(12)]+[y] for x,y in pts],12,p,9,tries=10**6)
a1=','.join(map(str,h));assert hashlib.sha256(a1.encode()).hexdigest()==j['answer_sha256']
L.save(14,a0+'\n'+a1)
