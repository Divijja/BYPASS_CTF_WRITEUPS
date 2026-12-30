from chain import *
import base64
B=rec(3)
o={x['name']:x for x in B[0]['observations']};c=o['card.json']['json']
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in c['calibration']]
cols=[base64.b64decode(o[f'lanes/{j}.bin']['base64']) for j in range(8)]
perm=[]
for j in range(8):
    sc=[]
    for i in range(8):
        v=[a[i]^b[j] for a,b in cal];m=max(set(v),key=v.count);sc.append((v.count(m),i,m))
    sc.sort(reverse=True);assert sc[0][0]>=len(cal)-4>sc[1][0];perm.append(sc[0][1:])
assert len({p for p,_ in perm})==8
n=len(cols[0]);raw=bytearray(8*n)
for j,(i,mk) in enumerate(perm):
    for w in range(n):raw[w*8+i]=cols[j][w]^mk
raw=bytes(raw[:c['size']]);assert hashlib.sha256(raw).hexdigest()==c['archive_sha256']
a1=raw[256:304].decode()
j=B[1]['observations'][0]['json'];T=j['transition_cost'];E=j['emission_cost'];ob=j['observations'];S=len(j['states'])
INF=10**9
V=[[INF]*S for _ in ob];V[-1][j['terminal']]=0
for t in range(len(ob)-2,-1,-1):
    V[t]=[min(T[s][q]+E[q][ob[t+1]]+V[t+1][q] for q in range(S)) for s in range(S)]
p=j['start'];path='';tot=0
for t in range(len(ob)):
    cands=[(T[p][q]+E[q][ob[t]]+V[t][q],q) for q in range(S)]
    best,q=min(cands)
    if t==0:tot=best
    path+=j['states'][q];p=q
a2=f'{tot}|{path}';print(a1,a2[:50])
save(3,[a1,a2]);show(rec(4),1500)
