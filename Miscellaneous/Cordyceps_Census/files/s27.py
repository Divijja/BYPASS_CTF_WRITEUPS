import sys;sys.path.insert(0,'.')
from lib import *
P=load(27)
D=P[0][2];cal=D['right-register.json']['calibration'];T=[]
for j in range(5):
    c=[]
    for i in range(5):
        for sg in(1,-1):
            o,n=collections.Counter(r[j]-sg*l[i] for l,r in cal).most_common(1)[0]
            if n>=len(cal)-2: c.append((i,sg,o))
    assert len(c)==1,c;T+=c
R=D['right-register.json']['records'];o=[]
for l in D['left-register.json']['records']:
    v=[sg*l['signature'][i]+of for i,sg,of in T]
    m=[r['id'] for r in R if sum(a==b for a,b in zip(v,r['signature']))>=4];assert len(m)==1,m
    o.append((l['id'],m[0]))
a1=','.join('%s:%s'%x for x in sorted(o))
d=P[1][2]['inscriptions.json'];al=d['alphabet'];n=int(d['original_length'])
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        c=[i]
        for j,y in enumerate(b,1): c.append(min(p[j]+1,c[j-1]+1,p[j-1]+(x!=y)))
        p=c
    return p[-1]
def nbr(s):
    for i in range(len(s)):
        for c in al:
            if c!=s[i]: yield s[:i]+c+s[i+1:]
    for i in range(len(s)):
        t=s[:i]+s[i+1:]
        for j in range(len(s)):
            for c in al: yield t[:j]+c+t[j:]
out=''
for r in sorted(d['records'],key=lambda r:r['index']):
    cp=r['copies'];crc=int(r['crc32'])
    score=lambda s:sum(max(0,ed(s,c)-2)*100+ed(s,c) for c in cp)
    found=None
    for st in sorted([c for c in cp if len(c)==n-1 or len(c)==n+1],key=score):
        cur=st[:n] if len(st)>n else st+'A';sc=score(cur)
        while True:
            if zlib.crc32(cur.encode())==crc: found=cur;break
            better=None
            for t in nbr(cur):
                if zlib.crc32(t.encode())==crc: found=t;break
            if found: break
            for i in range(n):
                for c in al:
                    for t in (cur[:i]+c+cur[i+1:],(cur[:i]+c+cur[i:])[:n],cur[:i]+cur[i+1:]+c):
                        s=score(t)
                        if s<sc: sc,better=s,t
            if not better: break
            cur=better
        if found: break
    assert found and all(ed(found,c)<=2 for c in cp),(r['index'],found)
    out+=found
open('a27.txt','w').write(a1+'\n'+out);print('ok')
