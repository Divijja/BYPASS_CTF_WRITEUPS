import random,zlib
exec(open('nx.py').read())
ev={e['name']:e['json'] for e in json.load(open('n17.json',encoding='utf-8'))['evidence']}
C=ev['calibration.json'];K=ev['capture.json'];p=31
lab=[max(range(6),key=lambda j:sum(l['exported'][k]==l['canonical'][j] for l in C['channel_labels'])) for k in range(6)]
assert len(set(lab))==6
def solve(M):
    n=len(M)
    for c in range(n):
        r=next((r for r in range(c,n) if M[r][c]),None)
        if r is None:return None
        M[c],M[r]=M[r],M[c];iv=pow(M[c][c],-1,p);M[c]=[v*iv%p for v in M[c]]
        for r in range(n):
            if r!=c and M[r][c]:
                f=M[r][c];M[r]=[(a-f*b)%p for a,b in zip(M[r],M[c])]
    return [M[i][n] for i in range(n)]
S=C['samples'];random.seed(1);M=[None]*6;bad=set()
for k in range(6):
    rows=[s['stimulus']+[1,s['exported'][k]] for s in S]
    for it in range(100000):
        w=solve([r[:] for r in random.sample(rows,7)])
        if not w:continue
        b=[S[i]['id'] for i,r in enumerate(rows) if sum(a*c for a,c in zip(r,w))%p!=r[-1]]
        if len(b)<=9:break
    M[lab[k]]=w;bad|=set(b)
print(lab,len(bad))
mat=[r[:6] for r in M];v=[r[6] for r in M];prev=K['initial_feedback'];out=''
for blk in K['blocks']:
    c=[0]*6
    for k in range(6):c[lab[k]]=blk[k]
    u=solve([mat[i]+[(c[i]-v[i])%p] for i in range(6)])
    out+=''.join(K['alphabet'][(u[i]-prev[i])%p] for i in range(6));prev=c
print(out,zlib.crc32(out.encode())==K['crc32'])
submit(18,out+'|'+','.join(sorted(bad)))
