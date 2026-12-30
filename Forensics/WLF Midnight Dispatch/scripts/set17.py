from common import *
R=load(17);J=obs(R[0],'chronology.json');pre=J['precedence'];G=J['groups']
opt=[]
for g in G:
    o=[]
    for t in itertools.permutations(range(24),4):
        if sum(t)==g['slot_sum'] and sum((i+1)*v for i,v in enumerate(t))==g['weighted']:
            d=dict(zip(sorted(g['members']),t))
            if all(d[a]<d[b] for a,b in pre if a in d and b in d): o.append(d)
    opt.append(o);print(len(o),end=' ')
sols=set()
def bt(left,pos,used):
    if not left:
        s=','.join(sorted(pos,key=pos.get))
        if zlib.crc32(s.encode())==J['order_crc32']: sols.add(s)
        return
    best=None
    for g in left:
        c=[d for d in opt[g] if not used&set(d.values()) and all((a not in d or b not in pos or d[a]<pos[b]) and (b not in d or a not in pos or pos[a]<d[b]) for a,b in pre)]
        if best is None or len(c)<len(best[1]): best=(g,c)
    for d in best[1]: bt(left-{best[0]},{**pos,**d},used|set(d.values()))
bt(frozenset(range(6)),{},set());assert len(sols)==1;a1=sols.pop();print(a1)
J=obs(R[1],'observations.json');p=251;res=[]
for P in range(5,11):
    for a in range(251):
        V=[collections.Counter() for _ in range(P)];tot=0
        for m,c in J['probes']:
            for i in range(1,len(m)): V[i%P][(c[i]-m[i]-a*c[i-1])%p]+=1
        k=[v.most_common(1)[0][0] for v in V]
        err=sum(sum(v.values())-v.most_common(1)[0][1] for v in V)
        if err<=2:
            ivs=collections.Counter()
            if a: 
                for m,c in J['probes']: ivs[(c[0]-m[0]-k[0])*pow(a,-1,p)%p]+=1
            res.append((err,P,a,k,ivs.most_common(1)[0][0] if a else 0))
err,P,a,k,iv=min(res);prev=iv;out=[]
for i,c in enumerate(J['target']): out.append((c-k[i%P]-a*prev)%p);prev=c
a2=bytes(out).decode();print(a2,hashlib.sha256(a2.encode()).hexdigest()==J['answer_sha256'])
prevj=a1+'\n'+a2
c=S[18];ks=hashlib.shake_256(b'SR'+(18).to_bytes(4,'big')+prevj.encode()).digest(len(c))
z=bytes(x^y for x,y in zip(c,ks))
try: z=zlib.decompress(z)
except Exception as e: print(e)
flag=z.decode();print('\nFLAG:',flag)
