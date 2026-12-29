def feedback(D,spec):
    o=D['observations.json'];p=o['p']
    a,b=gauss_any([[s,i,n] for s,i,n in o['probes']],p,2)
    s=int(o['terminal'])
    for i in reversed(o['inputs']):s=(s-b*i)*pow(a,-1,p)%p
    assert H(str(s))==o['answer_sha256'];return str(s)
SOLVERS['Feedback Cell']=feedback
def mutual(D,spec):
    o=D['preferences.json'];L=o['left_preferences'];R2=o['right_preferences'];C=o['costs'];n=len(L)
    lr=[{v:i for i,v in enumerate(l)} for l in L];rr=[{v:i for i,v in enumerate(l)} for l in R2];best=None
    for m in itertools.permutations(range(n)):
        inv=[0]*n
        for i,j in enumerate(m):inv[j]=i
        if any(lr[i][j]<lr[i][m[i]] and rr[j][i]<rr[j][inv[j]] for i in range(n) for j in range(n)):continue
        k=(sum(C[i][m[i]] for i in range(n)),m)
        if best is None or k<best:best=k
    return '%d|'%best[0]+','.join(map(str,best[1]))
SOLVERS['Mutual Preference']=mutual
