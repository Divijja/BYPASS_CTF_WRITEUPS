from lib import *
E=load(7,open('a6').read())['experiments.json']
F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
def ev(e,M):
    s=[]
    for t in e:
        if isinstance(t,str): b=s.pop();a=s.pop();s.append(F[M[t]](a,b))
        else:s.append(t)
    assert len(s)==1;return s[0]
ops=E['operators'];res=[]
for p in itertools.permutations(F):
    M=dict(zip(ops,p));bad=sum(ev(c['expression'],M)!=c['result'] for c in E['calibration']);res.append((bad,p))
res.sort();print(res[:2])
M=dict(zip(ops,res[0][1]));msg=bytes(ev(e,M) for e in E['program'])
print(msg,zlib.crc32(msg)==int(E['crc32']))
a7=msg.decode()+'|'+','.join(f'{t}:{M[t]}' for t in sorted(M));open('a7','w').write(a7);show(8,a7)
