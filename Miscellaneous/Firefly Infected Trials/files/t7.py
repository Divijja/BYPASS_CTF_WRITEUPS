from t0 import *
import itertools,base64
y=data(7);obs={o['name']:o['json'] for o in cases(7)[0]['observations']}
cap=obs['captures.json'];cal=obs['channel-calibration.json']['channels']
par={}
for c in cal:
    p=c['modulus'];v=c['test_vectors'];best=None
    for (x1,y1),(x2,y2) in itertools.combinations(v,2):
        if (x1-x2)%p==0:continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        n=sum((g*x+b)%p==z for x,z in v)
        if n>=len(v)-2:best=(g,b,n);break
    par[c['channel']]=(p,best[0],best[1])
res=[]
for r in cap['records']:
    p,g,b=par[r['channel']];res.append((r['channel'],p,(r['captured']-b)*pow(g,-1,p)%p))
for bad in itertools.combinations(range(len(res)),cap['faults']):
    x,M=0,1
    for i,(ch,p,a) in enumerate(res):
        if i in bad:continue
        x+=M*((a-x)*pow(M,-1,p)%p);M*=p
        if M>>152 and x>>cap['bit_limit']:break
    else:
        if hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']:
            a1=f"{x}|{','.join(sorted(res[i][0] for i in bad))}";break
print(a1);open('ans7a','w').write(a1)
o2={o['name']:o.get('json',o) for o in cases(7)[1]['observations']}
fx=o2['assembler-fixtures.json']['fixtures'];fields=[];masks=[]
for k in range(3):
    n,f,m=max((sum(bytes.fromhex(x['packed'])[k]==x['logical'][f]^m for x in fx),f,m) for f in range(3) for m in range(256))
    print(n,len(fx),f,m);fields.append(f);masks.append(m)
def unpack(b):
    out=[]
    for i in range(0,len(b),3):
        l=[0]*3
        for k in range(3):l[fields[k]]=b[i+k]^masks[k]
        out.append(tuple(l))
    return out
ct=o2['compound-traces.json']
T=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in ct['traces']]
pb=o2['program.bin'];prog=unpack(base64.b64decode(pb['base64']))
term=bytes.fromhex(o2['terminal.json']['exported'])
ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in prog});print(ops)
S=vm(T,prog,term,ct['registers'],ops);print(len(S))
m,perm,init=S[0]
j_=lambda l:','.join(map(str,l))
a2=f"{init.hex()}|{j_(fields)}|{j_(masks)}|{j_(perm)}|{','.join(f'{o}:{m[o]}' for o in ops)}"
answer(7,[a1,a2])
