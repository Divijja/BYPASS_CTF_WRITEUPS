import random
def solve2(rows,rhs,n):
    piv={}
    for r,b in zip(rows,rhs):
        v=r|(b<<n)
        while v&((1<<n)-1):
            h=(v&((1<<n)-1)).bit_length()-1
            if h in piv: v^=piv[h]
            else: piv[h]=v;break
        else:
            if v: return None
    x=0
    for h in sorted(piv):
        v=piv[h]
        bit=((v>>n)&1) ^ (bin(v & x & ((1<<h)-1)).count('1')&1)
        x|=bit<<h
    return x
def affine_fit(X,Y,n,maxbad,tries=200000):
    rows=[x|(1<<n) for x in X]
    for _ in range(tries):
        s=random.sample(range(len(X)),min(len(X),n+1))
        v=solve2([rows[i] for i in s],[Y[i] for i in s],n+1)
        if v is None: continue
        bad=sum((bin(rows[i]&v).count('1')&1)!=Y[i] for i in range(len(X)))
        if bad<=maxbad: return v,bad
    raise Exception('no fit')
def invert(masks,consts,y,n):
    return solve2(masks,[((y>>i)&1)^consts[i] for i in range(n)],n)
