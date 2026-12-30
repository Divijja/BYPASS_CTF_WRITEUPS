import random
exec(open('nx.py').read())
e=json.load(open('n18.json',encoding='utf-8'))['evidence'][0]['json'];p=e['modulus'];m=e['order'];T=e['traces']
print(len(T),[k for k in e])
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
def ext(seed,w,k):
    s=list(seed)
    for _ in range(k):s.append(sum(w[i]*s[-1-i] for i in range(m))%p)
    return s
random.seed(1)
eq=[t[:m][::-1]+[t[m]] for t in T]
for it in range(100000):
    w=solve([r[:] for r in random.sample(eq,m)])
    if w and sum(sum(a!=b for a,b in zip(ext(t[:m],w,7),t))==1 for t in T)>=len(T)*.9:break
else:raise SystemExit('none')
print(it,[sum(a!=b for a,b in zip(ext(t[:m],w,7),t)) for t in T])
new=[v for k,v in e.items() if k not in('modulus','order','traces')];print([k for k in e])
ans=','.join(map(str,w))+'|'+','.join(map(str,ext(new[0],w,32)[m:]));submit(19,ans)
