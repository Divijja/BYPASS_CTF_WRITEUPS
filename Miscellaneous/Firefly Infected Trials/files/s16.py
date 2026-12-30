from lib import *
import heapq
x=load(16)['data'];n=x['input_count'];E=x['edges'];O=x['operations'];D=x['delays']
v=[0]*n
for (a,b),o in zip(E,O):v.append(F[o](v[a],v[b]))
q=[];s=0
for t,w,val in x['input_events']:heapq.heappush(q,(t,s,w,val));s+=1
out=[];last=n+len(E)-1
while q:
    t=q[0][0];aff=set()
    while q and q[0][0]==t:
        _,_,w,val=heapq.heappop(q)
        if v[w]!=val:
            v[w]=val
            if w==last:out.append([t,w,val])
            aff|={i for i,e in enumerate(E) if w in e}
    for i in sorted(aff):
        a,b=E[i];heapq.heappush(q,(t+D[i],s,n+i,F[O[i]](v[a],v[b])));s+=1
print(len(out));submit(16,out)
