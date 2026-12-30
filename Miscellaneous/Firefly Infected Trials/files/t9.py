from t0 import *
import itertools
x=data(9);print({k:(len(v) if isinstance(v,list) else v) for k,v in x.items()})
NAMES=['ADD','SUB','MUL','XOR','ROL','MIX']
OP={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:a*b&255,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
def ev(e,m):
    s=[]
    for t in e:
        if isinstance(t,str):b=s.pop();a=s.pop();s.append(OP[m[t]](a,b))
        else:s.append(t)
    assert len(s)==1;return s[0]
main=[v for k,v in x.items() if k not in('operators','faults','calibration') and isinstance(v,list)]
print([k for k in x])
S=[]
for p in itertools.permutations(NAMES):
    m=dict(zip(x['operators'],p))
    if sum(ev(c['expression'],m)!=c['result'] for c in x['calibration'])<=x['faults']:S.append(m)
print(len(S));m=S[0]
mk='program'
msg=bytes(ev(e['expression'] if isinstance(e,dict) else e,m) for e in x[mk]);assert zlib.crc32(msg)==x["crc32"];msg=msg.decode()
a1=msg+'|'+','.join(f'{t}:{m[t]}' for t in sorted(m));print(a1)
y=data(9,1);G=[0]*64
dom=[set(range(1,9)) for _ in range(64)]
for i,v in y['givens']:dom[i]={v}
peers=[{j for j in range(64) if j!=i and (j//8==i//8 or j%8==i%8)} for i in range(64)]
def prop(d):
    changed=True
    while changed:
        changed=False
        for i in range(64):
            if len(d[i])==1:
                v=next(iter(d[i]))
                for j in peers[i]:
                    if v in d[j]:
                        d[j]=d[j]-{v};changed=True
                        if not d[j]:return False
        for c in y['cages']:
            cells=c['cells'];sup=[set() for _ in cells]
            def go(k,s,chosen):
                if k==len(cells):
                    if s==c['sum']:
                        for q,v in enumerate(chosen):sup[q].add(v)
                    return
                for v in d[cells[k]]:
                    if s+v<=c['sum'] and not any(chosen[q]==v and cells[q] in peers[cells[k]] for q in range(k)):go(k+1,s+v,chosen+[v])
            go(0,0,[])
            for q,i in enumerate(cells):
                if d[i]-sup[q]:
                    d[i]=d[i]&sup[q];changed=True
                    if not d[i]:return False
    return True
sols=[]
def bt(d):
    if not prop(d):return
    if all(len(s)==1 for s in d):sols.append(''.join(str(next(iter(s))) for s in d));return
    i=min((i for i in range(64) if len(d[i])>1),key=lambda i:len(d[i]))
    for v in d[i]:
        e=list(d);e[i]={v};bt(e)
bt(dom);print(len(sols))
answer(9,[a1,sols[0]])
