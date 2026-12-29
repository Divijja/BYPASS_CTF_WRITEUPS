def roots(D,spec):
    o=D['observations.json'];p=o['p'];x=np.arange(p,dtype=np.int64);v=np.zeros(p,dtype=np.int64)
    for c in reversed(o['coefficients']):v=(v*x+c)%p
    a=','.join(map(str,np.nonzero(v==0)[0]));assert H(a)==o['answer_sha256'];return a
SOLVERS['Root Register']=roots
def recur(D,spec):
    o=D['recurrence.json'];p=o['modulus'];n=o['order'];T=o['traces']
    random.seed(2)
    cand=[t[i:i+n][::-1]+[t[i+n]] for t in T for i in (0,1)]
    for it in range(20000):
        s=solve_mod(random.sample(cand[::2],n),p,n)
        if not s:continue
        good=sum(sum(a*b for a,b in zip(s,t[:n][::-1]))%p==t[n] for t in T)
        if good<len(T)*0.7:continue
        bad=[]
        for t in T:
            x=t[:n]
            while len(x)<len(t):x.append(sum(a*b for a,b in zip(s,x[::-1][:n]))%p)
            bad.append(sum(a!=b for a,b in zip(x,t)))
        if all(b==1 for b in bad):
            x=list(o['terminal_seed'])
            for _ in range(o['forecast_count']):x.append(sum(a*b for a,b in zip(s,x[::-1][:n]))%p)
            return ','.join(map(str,s))+'|'+','.join(map(str,x[n:]))
    raise Exception('recur')
SOLVERS['Frozen Recurrence']=recur
