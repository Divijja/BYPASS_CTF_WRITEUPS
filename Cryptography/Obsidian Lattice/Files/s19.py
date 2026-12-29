from chain import *; from util import *; from vm import *
A,B=load(19)['cryptograms']
o=obs(A)['observations.json'];x=0;M=1
for t in o['tables']:
    p=t['p'];R=t['rows']
    while True:
        S=random.sample(R,5);s=solve([r[:5] for r in S],[r[5] for r in S],p)
        if s and len(kernel([r[:5] for r in S],p))==0 and sum((sum(a*b for a,b in zip(r,s))-r[5])%p!=0 for r in R)==3: break
    if M==1: x=s;M=p
    else: x=[a+M*((b-a)*pow(M,-1,p)%p) for a,b in zip(x,s)];M*=p
a1=','.join(map(str,x));print(a1,sha(a1)==o['answer_sha256'])
o=obs(B);F=o['assembler-fixtures.json']['fixtures'];order=[];mask=[]
for j in range(3):
    c=[(f,m) for f in range(3) for m in range(256) if sum(x['logical'][f]^m==bytes.fromhex(x['packed'])[j] for x in F)>=28];assert len(c)==1,c
    order.append(c[0][0]);mask.append(c[0][1])
def unpack(b):
    out=[]
    for i in range(0,len(b),3):
        l=[0,0,0]
        for j in range(3): l[order[j]]=b[i+j]^mask[j]
        out.append(l)
    return out
T=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in o['compound-traces.json']['traces']]
prog=unpack(base64.b64decode(o['program.bin']))
ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in prog});assert len(ops)==7,ops
f,perm=solve_vm(T,ops,16)
init=reverse(f,perm,bytes.fromhex(o['terminal.json']['exported']),prog,16)
j=lambda v:','.join(map(str,v))
a2=f"{init.hex()}|{j(order)}|{j(mask)}|{j(perm)}|"+','.join(f'{k}:{f[k]}' for k in ops);print(a2)
submit(19,[a1,a2])
