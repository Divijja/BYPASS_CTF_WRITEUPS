import random
def solve_mod(M,n,p):
    M=[[v%p for v in r] for r in M];row=0
    for c in range(n):
        piv=next((i for i in range(row,len(M)) if M[i][c]),None)
        if piv is None:return None
        M[row],M[piv]=M[piv],M[row];iv=pow(M[row][c],-1,p);M[row]=[v*iv%p for v in M[row]]
        for i in range(len(M)):
            if i!=row and M[i][c]:f=M[i][c];M[i]=[(a-f*b)%p for a,b in zip(M[i],M[row])]
        row+=1
    if any(r[n] for r in M[n:]):return None
    return [M[i][n] for i in range(n)]
def ransac(eqs,n,p,maxbad,seed=1,tries=100000):
    rng=random.Random(seed)
    for _ in range(tries):
        h=solve_mod(rng.sample(eqs,n),n,p)
        if h and sum((sum(a*b for a,b in zip(e,h))-e[n])%p!=0 for e in eqs)<=maxbad:return h
    raise Exception('ransac')
