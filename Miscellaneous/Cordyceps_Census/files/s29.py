import sys;sys.path.insert(0,'.')
from lib import *
import random
P=load(29)
d=P[0][2]['observations.json'];p=int(d['p']);pr=d['probes'];N=6
# decrypt map: x = B*y + c, fitted from probes either direction
def fit(rows):
    R=[]
    for k in range(N):
        for it in range(20000):
            I=random.sample(range(len(rows)),N+1)
            s=solve_mod([rows[i][0]+[1] for i in I],[rows[i][1][k] for i in I],p)
            if s and sum((sum(a*b for a,b in zip(x+[1],s))-y[k])%p!=0 for x,y in rows)<=5: R.append(s);break
        else: raise Exception('nofit')
    return R
a1=None
for inv in(True,False):
    R=fit([(b,a) if inv else (a,b) for a,b in pr])
    out=[]
    for t in d['target']:
        if inv: out+=[sum(a*b for a,b in zip(t+[1],R[k]))%p for k in range(N)]
        else: out+=solve_mod([r[:N] for r in R],[(t[k]-R[k][N])%p for k in range(N)],p)
    if max(out)<256:
        s=bytes(out).rstrip(b'\0')
        if hashlib.sha256(s).hexdigest()==d['answer_sha256']: a1=s.decode();break
assert a1
c=P[1][2]['captures.json'];cal=P[1][2]['channel-calibration.json']['channels'];res={}
for ch in cal:
    m=ch['modulus'];V=ch['test_vectors'];f=None
    for (x0,y0),(x1,y1) in itertools.combinations(V,2):
        if (x1-x0)%m==0: continue
        g=(y1-y0)*pow(x1-x0,-1,m)%m;b=(y0-g*x0)%m
        if g and sum((g*x+b)%m==y%m for x,y in V)>=len(V)-2: f=(g,b);break
    cap=next(r['captured'] for r in c['records'] if r['channel']==ch['channel'])
    res[ch['channel']]=(m,(cap-f[1])*pow(f[0],-1,m)%m)
def check(x): return x<2**150 and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==c['sha256']
ids=sorted(res)
for bad in itertools.combinations(ids,5):
    x,M=0,1
    for i in ids:
        if i in bad: continue
        m,v=res[i];x+=M*((v-x)*pow(M,-1,m)%m);M*=m
    if check(x): a2='%d|'%x+','.join(bad);break
print(a1,a2);open('a29.txt','w').write(a1+'\n'+a2)
