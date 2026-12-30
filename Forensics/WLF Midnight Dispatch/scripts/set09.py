from common import *
import random
import random
random.seed(1)
R=load(9);o=R[0]['observations'];J=obs(R[0],'codec-calibration.json');C=obs(R[0],'archive-card.json')
init=[None]*95
for w in J['witnesses']: init[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
assert len(set(init))==95
G=collections.defaultdict(set)
for x in o:
    if 'base64' not in x: continue
    b=base64.b64decode(x['base64']);crc,size,par=struct.unpack('>IHB',b[:7]);st=b[7:]
    if size!=69 or len(st)%2: continue
    t=init[:];L=[]
    for i in range(0,len(st),2):
        n,ix=st[i],st[i+1]
        if n==0 or ix>=95: break
        for _ in range(n):
            c=t.pop(ix);t.insert(0,c);L.append(c)
    else:
        if len(L)!=size: continue
        order=sorted(range(size),key=lambda i:L[i])
        for row in range(size):
            p=order[row];out=bytearray()
            for _ in range(size): out.append(L[p]);p=order[p]
            if zlib.crc32(out)==crc and out[2:3]==b'|' and out[:2].isdigit(): G[(int(out[:2]),par)].add((crc,bytes(out[3:])))
base=min(k[0] for k in G)
def dfs(i,tag,acc,last):
    if i==C['parts']:
        return acc if last==C['terminal_crc32'] and hashlib.sha256(acc).hexdigest()==C['archive_sha256'] else None
    for crc,p in G.get((base+i,tag),()):
        r=dfs(i+1,crc&255,acc+p,crc)
        if r is not None: return r
a1=dfs(0,0,b'',0).decode();print(a1[:100],len(a1))
caps={r['channel']:r['captured'] for r in obs(R[1],'captures.json')['records']}
K=obs(R[1],'channel-calibration.json');print([k for k in K if k!='channels'],{k:str(v)[:80] for k,v in K.items() if k!='channels'},{k:v for k,v in obs(R[1],'captures.json').items() if k!='records'})
res={}
for ch in K['channels']:
    p=ch['modulus'];T=ch['test_vectors'];good=set()
    for (x1,y1),(x2,y2) in itertools.combinations(T,2):
        if (x1-x2)%p:
            g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
            if g and sum((g*x+b-y)%p==0 for x,y in T)>=len(T)-2: good.add((g,b))
    assert len(good)==1;g,b=good.pop();res[ch['channel']]=(p,(caps[ch['channel']]-b)*pow(g,-1,p)%p)
ids=sorted(res);print(len(ids))
sha=next((v for d in (K,obs(R[1],'captures.json')) for k,v in d.items() if 'sha' in k),None)
for trial in range(200000):
    S_=random.sample(ids,len(ids)-5)
    x,M=0,1
    for c in S_:
        p,r=res[c];x+=M*((r-x)*pow(M,-1,p)%p);M*=p
        if M>2**150 and x>=2**150: break
    if x<2**150:
        bad=sorted(c for c in ids if x%res[c][0]!=res[c][1])
        if len(bad)==5 and (not sha or hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==sha): break
a2=f"{x}|{','.join(bad)}";print(a2,trial,sha)
advance(9,[a1,a2])
