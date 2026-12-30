from common import *
R=load(11);J=obs(R[0],'experiments.json')
F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:a*b&255,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
def ev(e,m):
    s=[]
    for t in e:
        if isinstance(t,str): b=s.pop();a=s.pop();s.append(F[m[t]](a,b))
        else:s.append(t)
    return s[0]
sols=[]
for p in itertools.permutations(F):
    m=dict(zip(J['operators'],p))
    if sum(ev(c['expression'],m)!=c['result'] for c in J['calibration'])<=5: sols.append(m)
print(len(sols),[k for k in J])
m=sols[0];main=next(v for k,v in J.items() if k not in('operators','faults','calibration','answer_sha256'))
a1=bytes(ev(e['expression'] if isinstance(e,dict) else e,m) for e in main).decode()+'|'+','.join(f'{k}:{m[k]}' for k in sorted(m));print(a1)
J=obs(R[1],'observations.json');print(list(J))
p={}
for x,a,b in J['probes']: assert p.get(a,b)==b;p[a]=b
inv={v:k for k,v in p.items()};print(len(p),len(inv))
a2=','.join(str(inv[t]) for t in J['target']);print(a2,hashlib.sha256(a2.encode()).hexdigest()==J['answer_sha256'])
advance(11,[a1,a2])
