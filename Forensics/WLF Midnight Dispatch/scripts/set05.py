from common import *
R=load(5);o={x['name']:x['json'] for x in R[0]['observations']};H=o['headers.json']
off={m:collections.Counter(c['raw']-c['trusted'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0] for m in('amber','obsidian')}
F={m:[(f['raw_time']-off[m],f['fragment']) for f in o[m+'.json']['fragments']] for m in off}
V=collections.defaultdict(list)
for h in H['headers']:
    A=[f for t,f in F['amber'] if abs(t-h['time'])<=2];B=[f for t,f in F['obsidian'] if abs(t-h['time'])<=2]
    for a in A:
        for b in B:
            if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{a+b}|{h['parent']}".encode()).hexdigest()==h['digest']: V[h['digest']].append((h,a+b))
chain=[];d=H['terminal']
while d!=H['genesis']:
    h,p=V[d][0];chain.append((h,p));d=h['parent']
chain=chain[::-1];assert [h['sequence'] for h,p in chain]==list(range(42))
a1=','.join(h['id'] for h,p in chain)+'|'+hashlib.sha256(''.join(p for h,p in chain).encode()).hexdigest()
J=obs(R[1],'observations.json');p=J['p'];X={l:x for l,x in J['lane_calibration']};print({k:(len(v) if isinstance(v,list) else v) for k,v in J.items()})
def solve(M,n):
    for c in range(n):
        i=next(i for i in range(c,n) if M[i][c]);M[c],M[i]=M[i],M[c];iv=pow(M[c][c],-1,p);M[c]=[v*iv%p for v in M[c]]
        for j in range(n):
            if j!=c: f=M[j][c];M[j]=[(u-f*v)%p for u,v in zip(M[j],M[c])]
    return [M[i][n] for i in range(n)]
G=collections.defaultdict(list)
for s,l,v in J['packets']: G[s].append((X[l],v))
out=[]
for s in sorted(G):
    pts=G[s];q=solve([[pow(x,j,p) for j in range(6)]+[y] for x,y in pts[:6]],6)
    assert all(sum(c*x**j for j,c in enumerate(q))%p==y for x,y in pts);out+=q
a2=bytes(out).rstrip(b'\0').decode();print(a2)
advance(5,[a1,a2])
