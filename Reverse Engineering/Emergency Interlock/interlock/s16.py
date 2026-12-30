import itertools,random
exec(open('nx.py').read())
e=json.load(open('n16.json',encoding='utf-8'))['evidence'][0]['json'];p=e['p'];R=e['probes']
pairs=list(itertools.combinations(range(7),2))
rows=[[1]+x+[x[i]*x[j]%p for i,j in pairs]+[y] for x,y in R]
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
random.seed(1);print(len(R))
for it in range(300000):
    w=solve([r[:] for r in random.sample(rows,29)])
    if w and sum(sum(a*b for a,b in zip(r,w))%p!=r[-1] for r in rows)<=18:break
ans=','.join(map(str,w));print(it,ans);submit(17,ans)
