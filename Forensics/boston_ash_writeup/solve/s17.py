import sys,json,hashlib;sys.path.append('.');import L,lib
P=L.load(17);j=json.loads(P[0][1]['fractional.json']);p=int(j['prime']);n=int(j['numerator_degree']);d=int(j['denominator_degree']);R=j['rows']
eq=[[pow(x,k,p) for k in range(n+1)]+[(-y*pow(x,k,p))%p for k in range(d)]+[y*pow(x,d,p)%p] for x,y in R]
h=lib.ransac(eq,n+d+1,p,int(j['faults']),tries=10**6);N=h[:n+1];D=h[n+1:]+[1]
ev=lambda c,x:sum(v*pow(x,k,p) for k,v in enumerate(c))%p
bad=sorted(x for x,y in R if ev(N,x)!=y*ev(D,x)%p);print(len(bad),len(R))
a0=','.join(map(str,N))+'|'+','.join(map(str,D))+'|'+','.join(map(str,bad))
j=json.loads(P[1][1]['cargo.json']);w=j['weights'];C=int(j['capacity']);inc={frozenset(x) for x in j['incompatibilities']};M=len(w);best=[99,None]
def go(i,bins,load):
    if len(bins)>best[0]:return
    if i==M:
        key=(len(bins),[b[:] for b in bins])
        if best[1] is None or key<(best[0],best[1]):best[:]=[key[0],key[1]]
        return
    for k,b in enumerate(bins):
        if load[k]+w[i]<=C and not any(frozenset((i,q)) in inc for q in b):
            b.append(i);load[k]+=w[i];go(i+1,bins,load);b.pop();load[k]-=w[i]
    bins.append([i]);load.append(w[i]);go(i+1,bins,load);bins.pop();load.pop()
go(0,[],[])
L.save(17,a0+'\n'+f'{best[0]}|'+';'.join(','.join(map(str,b)) for b in best[1]))
