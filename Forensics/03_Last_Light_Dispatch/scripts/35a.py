import sys;sys.path.insert(0,'.')
from el import *;from lib import *
A,B=load(35);e=B['observations'][0]['json']
T={'um':'present','ak':'past','es':'future'}
def parse(u):
    w=u.split();roles={}
    for x in w:
        if x.startswith('qu'):roles['s']=x[2:]
        elif x.startswith('za'):roles['o']=x[2:]
        else:roles['v']=x[:-2];roles['t']=T[x[-2:]]
    return roles
N=defaultdict(Counter);Vb=defaultdict(Counter);bad=0
for x in e['examples']:
    r=parse(x['utterance']);g=x['gloss']
    if r['t']!=g[5]:bad+=1
    for form,(n,num) in((r['s'],(g[0],g[1])),(r['o'],(g[3],g[4]))):
        N[form][(n,num)]+=1
    Vb[r['v']][g[2]]+=1
print('tense mismatch',bad)
amb={k:v for k,v in N.items() if len(v)>1};print(len(N),len(amb),list(amb.items())[:10])
print({k:v for k,v in Vb.items() if len(v)>1 or True})
for q in e['queries']:
    r=parse(q);print(q,r, N.get(r['s']),N.get(r['o']),Vb.get(r['v']))
def best(c):return [k for k,_ in c.most_common() if '?' not in k][0]
out=[]
for q in e['queries']:
    r=parse(q);s=best(N[r['s']]);o=best(N[r['o']]);v=[k for k,_ in Vb[r['v']].most_common() if k!='?'][0]
    out.append('-'.join([s[0],s[1],v,o[0],o[1],r['t']]))
a2='|'.join(out)
rows=A['observations'][0]['json']['rows'];R=[]
for p,S,P,a,b,qt,ct in rows:
    c=[v for v in range(p) if (v*v-S*v+P)%p==0 and (a*v*v+b*v)%p==qt and (v**3+3*v+5)%p==ct];assert len(c)==1;R.append((p,c[0]))
M=prod(p for p,_ in R);x=sum(v*(M//p)*pow(M//p,-1,p) for p,v in R)%M;print(x<2**105,hashlib.sha256(str(x).encode()).hexdigest()==A['observations'][0]['json']['answer_sha256'])
from fin import fin;fin(35,str(x),a2)
