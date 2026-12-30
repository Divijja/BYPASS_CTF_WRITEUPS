from chain import *
import itertools
B=rec(9)
j=B[1]['observations'][0]['json'];print([ (k,str(v)[:200]) for k,v in j.items() if k!='probes'],len(j['probes']))
P=j['probes'];W=j['width'];F=[]
def solve(rows,n):
    piv={}
    for m,p in rows:
        for b,(pm,pp) in piv.items():
            if m>>b&1:m^=pm;p^=pp
        if m:
            b=m.bit_length()-1
            for k,(pm,pp) in list(piv.items()):
                if pm>>b&1:piv[k]=(pm^m,pp^p)
            piv[b]=(m,p)
        elif p:return None
    assert len(piv)==n
    return [piv[i][1] for i in range(n)]
for i in range(W):
    sols=[]
    for pair in (itertools.combinations(range(i),2) if i>=2 else [None]):
        rows=[]
        for x,y in P:
            t=((y>>i)^(x>>i))&1
            if pair:t^=(x>>pair[0])&(x>>pair[1])&1
            rows.append(((x&((1<<i)-1))|(1<<i),t))
        s=solve(rows,i+1)
        if s:sols.append((pair,s))
    assert len(sols)==1,(i,len(sols));F.append(sols[0])
def inv(y):
    x=0
    for i,(pair,s) in enumerate(F):
        b=((y>>i)&1)^s[i]
        for k in range(i):b^=s[k]&(x>>k)&1
        if pair:b^=(x>>pair[0])&(x>>pair[1])&1
        x|=b<<i
    return x
for k,v in j.items():
    if k not in('probes','width'):print(k,str(v)[:100])
cap=[v for k,v in j.items() if isinstance(v,list) and k!='probes' and isinstance(v[0],int)]
words=[inv(v) for v in cap[0]]
for order in ('big','little'):
    by=b''.join(w.to_bytes(3,order) for w in words);print(order,by)
