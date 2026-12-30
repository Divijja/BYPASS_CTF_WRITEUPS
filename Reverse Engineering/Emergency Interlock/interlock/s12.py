import random
exec(open('nx.py').read())
e=json.load(open('n12.json'))['evidence'][0]['json'];p=e['prime'];R=e['rows'];nn=e['numerator_degree'];nd=e['denominator_degree']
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
ev=lambda c,x:sum(a*pow(x,i,p) for i,a in enumerate(c))%p
random.seed(1)
for it in range(20000):
    s=random.sample(R,nn+1+nd)
    w=solve([[pow(x,i,p) for i in range(nn+1)]+[-y*pow(x,i,p)%p for i in range(nd)]+[y*pow(x,nd,p)%p] for x,y in s])
    if not w:continue
    P=w[:nn+1];Q=w[nn+1:]+[1]
    bad=[x for x,y in R if ev(P,x)!=y*ev(Q,x)%p]
    if len(bad)==e['faults']:break
j=lambda a:','.join(map(str,a))
submit(13,f'{j(P)}|{j(Q)}|{j(sorted(bad))}')
