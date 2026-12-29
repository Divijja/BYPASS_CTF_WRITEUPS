import sys;sys.path.insert(0,'.')
from lib import *
P=load(53)
d=P[0][2]['seating.json'];N=d['names'];K=d['constraints'];sols=[]
def ok(pos):
    for c in K:
        if c['a'] in pos and c['b'] in pos:
            x,y=pos[c['a']],pos[c['b']];v=int(c.get('value',0));k=c['kind']
            if k=='distance' and abs(x-y)!=v: return False
            if k=='before' and not x<y: return False
            if k=='parity' and abs(x-y)%2!=v: return False
            if k=='gap' and abs(x-y)<v: return False
    return True
def rec(s,pos):
    if s==10: sols.append(','.join(sorted(pos,key=pos.get)));return
    for n in N:
        if n not in pos:
            pos[n]=s
            if ok(pos): rec(s+1,pos)
            del pos[n]
rec(0,{});assert len(sols)==1,len(sols);a1=sols[0]
d=P[1][2]['observations.json'];p=int(d['p']);A=[];B=[]
for x,y in d['probes']:
    S=0;m=1
    for u,v in zip(x,y):
        A.append([u,1,m]);B.append((v-S)%p);S=(3*S+5*u+v)%p;m=m*3%p
a,b,s0=solve_mod(A,B,p);S=s0;m=[]
for v in d['target']:
    u=(v-b-S)*pow(a,-1,p)%p;m.append(u);S=(3*S+5*u+v)%p
z=bytes(m).rstrip(b'\0');assert hashlib.sha256(z).hexdigest()==d['answer_sha256']
a2=z.decode()
open('a53.txt','w').write(a1+'\n'+a2);print(a1,a2)
