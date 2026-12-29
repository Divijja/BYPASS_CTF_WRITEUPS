from lib import *
import itertools,collections
c=load(8);s=ob(c[0]);pr=s['probes']
def other(s):
    return s['target']
best=None
for a in range(251):
  for p in range(5,11):
    cnt=[collections.Counter() for _ in range(p)];first=collections.Counter()
    for m,ct in pr:
        first[(ct[0]-m[0])%251]+=1
        for i in range(1,len(m)):cnt[i%p][(ct[i]-m[i]-a*ct[i-1])%251]+=1
    bad=sum(sum(x.values())-x.most_common(1)[0][1] for x in cnt)
    if best is None or bad<best[0]:best=(bad,a,p,[x.most_common(1)[0][0] for x in cnt],first.most_common(1)[0][0])
bad,a,p,k,f=best;print(bad,a,p)
t=other(s)
m=bytes([(t[0]-f)%251]+[(t[i]-k[i%p]-a*t[i-1])%251 for i in range(1,len(t))]).decode()
s=ob(c[1]);pr=s['probes']
for perm in itertools.permutations(range(7)):
    sub={};rev={};ok=True
    for pl,ct in pr:
        for i in range(len(pl)):
            x=pl[i-i%7+perm[i%7]];y=ct[i]
            if sub.setdefault(x,y)!=y or rev.setdefault(y,x)!=x:ok=False;break
        if not ok:break
    if ok:break
assert ok
t=other(s);o=['?']*len(t)
for i,y in enumerate(t):o[i-i%7+perm[i%7]]=rev[y]
b=''.join(o)[:s['length']];print(m,b,hashlib.sha256(b.encode()).hexdigest()==s['answer_sha256']);nxt(8,m,b)
