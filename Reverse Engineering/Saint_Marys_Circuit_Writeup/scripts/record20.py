from lib import *
import random,itertools,base64
G=files(20);O=G[0][1]['bench.json'];Q=G[0][1]['mirrors.json']
best=max((sum((a*b+c-r)%q==0 for a,b,c,r in O['register_tests']),q) for q in range(65000,66001) if all(q%d for d in range(2,257)));print(best,len(O['register_tests']));p=best[1]
T=O['tag_calibration'];bb=(99,)
for (x,y),(u,v) in itertools.combinations(T,2):
    a=(y-v)*pow(x-u,-1,p)%p;b=(y-a*x)%p;bb=min(bb,(sum((a*x+b-y)%p!=0 for x,y in T),a,b))
print(bb);_,ga,bi=bb;dg=Q['degree']
D=[((q['tag']-bi)*pow(ga,-1,p)%p,*q['pair']) for q in Q['rows']]
def interp(P):return [q[0] for q in solvep([[pow(x,i,p) for i in range(len(P))] for x,_ in P],[[v] for _,v in P],p)]
ev=lambda c,x:sum(a*pow(x,i,p) for i,a in enumerate(c))%p
while 1:
    s=random.sample(D,dg+1);S=interp([(x,(a+b)%p) for x,a,b in s]);bad=[x for x,a,b in D if ev(S,x)!=(a+b)%p]
    if len(bad)<=Q['corrupted_pairs']:break
good=[q for q in D if q[0] not in bad];K=interp([(x,a*b%p) for x,a,b in good[:2*dg+1]]);print(len(bad),all(ev(K,x)==a*b%p for x,a,b in good))
d=[(sum(S[i]*S[k-i] for i in range(dg+1) if 0<=k-i<=dg)-4*K[k])%p for k in range(2*dg+1)]
l=next(v for v in range(p) if v*v%p==d[2*dg]);R=[0]*dg+[l]
for k in range(dg-1,-1,-1):R[k]=(d[k+dg]-sum(R[i]*R[k+dg-i] for i in range(k+1,dg)))*pow(2*l,-1,p)%p
h=pow(2,-1,p);f,g=sorted([[(a+b)*h%p for a,b in zip(S,R)],[(a-b)*h%p for a,b in zip(S,R)]])
print(all({ev(f,x),ev(g,x)}=={a,b} for x,a,b in good))
a1=f'{p},{ga},{bi}|'+'|'.join(','.join(map(str,z)) for z in(f,g,sorted(bad)))
F=G[1][1];P=permmask([(q['logical'],list(bytes.fromhex(q['packed']))) for q in F['assembler-fixtures.json']['fixtures']],3)
dec=lambda b:[unpm(P,b[i:i+3]) for i in range(0,len(b),3)]
C=F['compound-traces.json'];n=C['registers'];T=[(bytes.fromhex(t['before']),dec(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in C['traces']]
prog=dec(base64.b64decode(F['program.bin']['base64']));cs=sorted({i[0] for t in T for i in t[1]});print(cs,{i[0] for i in prog},len(prog))
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX'];rol=lambda x,n:((x<<n)|(x>>(8-n)))&255
def st(r,o,a,b,s=1):
    if o=='XOR':r[a]^=b
    elif o=='ADD':r[a]=r[a]+s*b&255
    elif o=='ROL':r[a]=rol(r[a],s*b&7)
    elif o=='SWAP':r[a],r[b]=r[b],r[a]
    elif o=='MIX':r[a]=r[a]+s*r[b]&255
    elif o=='MUL':r[a]=r[a]*pow(b|1,s,256)&255
    else:r[a]^=r[b]
sol=[]
for q in itertools.permutations(N):
    M=dict(zip(cs,q));c=[set(range(n))]*n
    try:
        for b,I,e in T:
            r=list(b)
            for o,x,y in I:st(r,M[o],x,y)
            c=[{x for x in c[s] if r[x]==e[s]} for s in range(n)]
            if not all(c):break
        else:sol.append((M,c))
    except IndexError:pass
print(sol);M,c=sol[0];pm=[min(x) for x in c];r=[0]*n
for s,x in enumerate(bytes.fromhex(F['terminal.json']['exported'])):r[pm[s]]=x
for o,x,y in reversed(prog):st(r,M[o],x,y,-1)
a2='|'.join([bytes(r).hex(),','.join(str(i) for i,_ in P),','.join(str(m) for _,m in P),','.join(map(str,pm)),','.join(f'{k}:{M[k]}' for k in cs)])
nxt(20,[a1,a2])
