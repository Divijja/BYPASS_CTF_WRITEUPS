from lib import *
import itertools
G=files(2);T=G[0][1]['calibration.json']['compound_traces'];P=G[0][1]['program.json']
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
rol=lambda x,n:((x<<n)|(x>>(8-n)))&255
def st(r,o,a,b):
    if o=='XOR':r[a]^=b
    elif o=='ADD':r[a]=r[a]+b&255
    elif o=='ROL':r[a]=rol(r[a],b&7)
    elif o=='SWAP':r[a],r[b]=r[b],r[a]
    elif o=='MIX':r[a]=r[a]+r[b]&255
    elif o=='MUL':r[a]=r[a]*(b|1)&255
    else:r[a]^=r[b]
def inv(r,o,a,b):
    if o=='ADD':r[a]=r[a]-b&255
    elif o=='ROL':r[a]=rol(r[a],-b&7)
    elif o=='MIX':r[a]=r[a]-r[b]&255
    elif o=='MUL':r[a]=r[a]*pow(b|1,-1,256)&255
    else:st(r,o,a,b)
cs=sorted({i[0] for t in T for i in t['instructions']});print(cs,len(T))
sol=[]
for p in itertools.permutations(N):
    M=dict(zip(cs,p));c=[set(range(20)) for _ in range(20)]
    for t in T:
        r=list(bytes.fromhex(t['before']))
        for o,a,b in t['instructions']:
            if M[o] in('SWAP','MIX','XORMIX') and (b>=20 or a==b):break
            st(r,M[o],a,b)
        else:
            e=bytes.fromhex(t['exported_after'])
            for s in range(20):c[s]={x for x in c[s] if r[x]==e[s]}
            if all(c):continue
        break
    else:sol.append((M,c))
print(sol)
M,c=sol[0];pm=[min(x) for x in c];r=[0]*20
for s,x in enumerate(bytes.fromhex(P['exported_terminal'])):r[pm[s]]=x
for o,a,b in reversed(P['instructions']):inv(r,M[o],a,b)
a1=bytes(r).hex()+'|'+','.join(map(str,pm))+'|'+','.join(f'{k}:{M[k]}' for k in cs);print(a1)
O=G[1][1]['observations.json'];D={(s,o):(i,n) for s,i,o,n in O['probes']};s=0;a2=''
for o in O['target']:i,s=D[s,o];a2+=str(i)
print(a2,hashlib.sha256(a2.encode()).hexdigest()==O['answer_sha256'])
nxt(2,[a1,a2])
