from ac import *; from lib import *; import itertools
C=folio(7)['cryptograms']
d=C[1]['observations'][0]['json'];T=d['terminals'];S=d['symbols'];L=len(T)
best={}
for i in range(L):
    for a in S: best[i,i+1,a]=(d['leaf_costs'][a][T[i]],'%s(%d)'%(a,T[i]))
for w in range(2,L+1):
    for i in range(L-w+1):
        for a,b,c,cost in d['rules']:
            for k in range(i+1,i+w):
                x=best.get((i,k,b));y=best.get((k,i+w,c))
                if x and y:
                    v=(x[0]+y[0]+cost,'%s(%s,%s)'%(a,x[1],y[1]))
                    if (i,i+w,a) not in best or v<best[i,i+w,a]: best[i,i+w,a]=v
v=best[0,L,d['root']]
check(7,1,'%d|%s'%v)
d=C[0]['observations'][0]['json'];p=d['p']
print({k:(len(v),str(v)[:200]) if isinstance(v,list) else v for k,v in d.items()})
P=d['probes'];term=d['terminal']
for i,j in itertools.combinations(range(15),2):
    rows=[];rhs=[]
    for s in (P[i],P[j]):
        for t in range(len(s)-9): rows.append(s[t:t+9]);rhs.append(s[t+9])
    c=solve(rows,rhs,p)
    if c: break
ok=sum(all(sum(a*b for a,b in zip(c,s[t:t+9]))%p==s[t+9] for t in range(len(s)-9)) for s in P);print('authentic',ok,c)
# run backwards from terminal to the start of the length-120 stream
seq=term[:]
while len(seq)<120:
    nxt=seq[:9];v=(nxt[8]-sum(c[k]*nxt[k-1] for k in range(1,9)))*pow(c[0],-1,p)%p
    seq=[v]+seq
for cand in (seq[:9],term[:9],seq[-24:][:9]):
    if check(7,0,','.join(map(str,cand))): break
