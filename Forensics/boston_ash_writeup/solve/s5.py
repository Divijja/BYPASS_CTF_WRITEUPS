import sys,json,zlib;sys.path.append('.');import L
from functools import lru_cache
P=L.load(5);j=json.loads(P[0][1]['schedule.json']);J=j['jobs'];C=j['crews'];n=len(J);tc=int(j['travel_charge'])
ids=[x['id'] for x in J];assert ids==sorted(ids)
opt=[]
for c,cr in enumerate(C):
    o=[]
    for a in range(n):
        for b in range(n):
            if a==b or j['fees'][c][a] is None or j['fees'][c][b] is None:continue
            s=max(J[a]['earliest'],cr['ready']+j['initial_travel'][c][a]);f=s+J[a]['duration']
            s2=max(J[b]['earliest'],f+j['transfer_time'][a][b]);f2=s2+J[b]['duration']
            if f>J[a]['latest_finish'] or f2>J[b]['latest_finish']:continue
            r1=sum(1<<t for t in range(s,f)) if J[a]['equipment'] else 0
            r2=sum(1<<t for t in range(s2,f2)) if J[b]['equipment'] else 0
            if r1&r2:continue
            cost=j['fees'][c][a]+j['fees'][c][b]+j['transfer_fee'][a][b]+j['initial_travel'][c][a]*tc
            o.append((a,b,1<<a|1<<b,r1|r2,cost))
    opt.append(o)
@lru_cache(None)
def lb(i,m):
    if i==7:return 0 if m==0 else 10**9
    return min((cost+lb(i+1,m&~jm) for a,b,jm,r,cost in opt[i] if jm&m==jm),default=10**9)
best=[10**9,None]
def dfs(i,m,rig,cost,path):
    if i==7:
        if cost<best[0]:best[:]=[cost,path]
        return
    for a,b,jm,r,c in opt[i]:
        if jm&m==jm and not r&rig and cost+c+lb(i+1,m&~jm)<best[0]:dfs(i+1,m&~jm,rig|r,cost+c,path+[(a,b)])
dfs(0,(1<<n)-1,0,0,[])
a0='|'.join(f"{C[i]['id']}:{ids[a]}>{ids[b]}" for i,(a,b) in enumerate(best[1]))+f'|{best[0]}';print(a0)
F=P[1][1];cap=json.loads(F['capture.json']);K=json.loads(F['known-experiments.json']);print({k:str(v)[:100] for k,v in K['training'][0].items()},cap['tail_bits'])
T=K['training'];outk=next(k for k in T[0] if k!='input')
def bits(v):return [int(x) for x in (''.join(v) if isinstance(v,list) else v)]
M=[]
for ch in range(3):
    sc=[]
    for mask in range(1,32):
        for pol in (0,1):
            err=0
            for t in T:
                h=0;o=bits(t[outk])
                for i,b in enumerate(bits(t['input'])):
                    x=h<<1|b;err+=(bin(x&mask).count('1')&1)^pol!=o[3*i+ch];h=x&15
            sc.append((err,mask,pol))
    sc.sort();print(ch,sc[:2]);M.append(sc[0][1:])
r=bits(cap['encoded']);cur={0:(0,[])};N=len(r)//3
for i in range(N):
    nx={}
    for h,(e,p) in cur.items():
        for b in ((0,) if i>=N-4 else (0,1)):
            x=h<<1|b;d=e+sum(((bin(x&m).count('1')&1)^q)!=r[3*i+c] for c,(m,q) in enumerate(M))
            if x&15 not in nx or d<nx[x&15][0]:nx[x&15]=(d,p+[b])
    cur=nx
e,p=cur[0];p=p[:-4];by=bytes(int(''.join(map(str,p[i:i+8])),2) for i in range(0,len(p),8))
print(e,len(by),by,zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'))
assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
L.save(5,a0+'\n'+by[:-4].decode()+'|'+','.join(str(m) for m,q in M)+'|'+''.join(str(q) for m,q in M))
