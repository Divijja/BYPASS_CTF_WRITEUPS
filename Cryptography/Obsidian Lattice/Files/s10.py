from chain import *; from util import *
import zlib,collections
A,B=load(10)['cryptograms']
o=obs(A);c=o['compound-traces.json'];r=o['recording.json']
out={}
for t in c['traces']:
    k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
print(len(out))
V=collections.defaultdict(collections.Counter)
for t in c['traces']:
    k=(t['start'],t['inputs'][0])
    for s in c['states']:
        V[k][s]+= out[s,t['inputs'][1]]==t['outputs'][1] if len(t['inputs'])>1 else 0
nxt={k:v.most_common(1)[0][0] for k,v in V.items()}
for k,v in V.items(): assert v.most_common(2)[0][1]>v.most_common(2)[1][1],(k,v.most_common(3))
s=r['initial'];res=''
inv={(q,y):a for (q,a),y in out.items()}
for y in r['encoded']:
    a=inv[s,y];res+=a;s=nxt[s,a]
print(s==r['terminal'],zlib.crc32(res.encode())==r['crc32'])
tab='\n'.join(f'{q},{a},{out[q,a]},{nxt[q,a]}' for q in sorted(c['states']) for a in c['input_symbols'])
a1=res+'|'+sha(tab);print(a1)
o=obs(B)['observations.json'];p=257;P=o['probes'];T=o['terminal']
def eqs(s): return [s[i:i+9] for i in range(len(s)-9)],[s[i+9] for i in range(len(s)-9)]
rec=None
for comb in itertools.combinations(range(15),2):
    R=[];v=[]
    for i in comb: a,b=eqs(P[i]);R+=a;v+=b
    x=solve(R,v,p)
    if x and sum(all(sum(a*b for a,b in zip(row,x))%p==y for row,y in zip(*eqs(s))) for s in P)>=11: rec=x;break
assert rec[0]
seq=T[:]
iv=pow(rec[0],-1,p)
while len(seq)<120:
    # seq[8] = sum rec[i]*prev[i], prev[0] unknown
    w=seq[:9];seq.insert(0,(w[8]-sum(rec[i]*w[i-1] for i in range(1,9)))*iv%p)
for name,cand in (('first',seq[:9]),('tail',T[:9])):
    a2=','.join(map(str,cand));print(name,a2,sha(a2)==o['answer_sha256'])
    if sha(a2)==o['answer_sha256']: break
submit(10,[a1,a2])
