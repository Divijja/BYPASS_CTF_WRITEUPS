import sys,json;sys.path.append('.');import L
from collections import Counter
P=L.load(11);F=P[0][1];S=json.loads(F['short-reads.json']);Br=json.loads(F['paired-reads.json'])['bridges']
rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'));can=lambda s:min(s,rc(s))
n=int(S['length']);k=17;dep=int(S['nominal_depth'])
cnt=Counter(can(r) for r in S['reads']);mult={x:int(c/dep+0.5) for x,c in cnt.items() if int(c/dep+0.5)}
print(sum(mult.values()),n,len(Br))
B=[[(b['left'],b['right'],b['start_distance']),(rc(b['right']),rc(b['left']),b['start_distance'])] for b in Br]
rem=dict(mult);path=[S['anchor']];rem[can(path[0])]-=1
from collections import defaultdict
watch=defaultdict(set)
for i,al in enumerate(B):
    for a,b,d in al:watch[can(a)].add(i);watch[can(b)].add(i)
where=defaultdict(list);where[path[0]].append(0)
def possible(i):
    for a,b,d in B[i]:
        ca,cb=can(a),can(b)
        if ca not in mult or cb not in mult:continue
        for p in where.get(a,()):
            q=(p+d)%n
            if q<len(path):
                if path[q]==b:return True
            elif rem[cb]>0:return True
        if rem[ca]>0:return True
    return False
steps=0;sols=set()
def nxt(x):
    return [y for c in 'ACGT' for y in [x[1:]+c] if rem.get(can(y),0)>0]
sys.setrecursionlimit(10000)
def dfs():
    global steps
    steps+=1
    if steps>20_000_000:raise SystemExit('limit')
    if len(path)==n:
        # closure and full circular check
        seq=''.join(p[0] for p in path)
        if all(path[i][1:]==path[(i+1)%n][:-1] for i in (n-1,)):
            W=[(seq+seq[:k])[i:i+k] for i in range(n)]
            if all(any(W[p]==a and W[(p+d)%n]==b for a,b,d in al for p in range(n)) for al in B):
                sols.add(seq);return len(sols)>1
        return False
    for y in nxt(path[-1]):
        c=can(y);rem[c]-=1;where[y].append(len(path));path.append(y)
        ok=all(possible(i) for i in watch[c])
        r=ok and dfs()
        path.pop();where[y].pop();rem[c]+=1
        if r:return True
    return False
dfs();print(len(sols),steps)
a0=next(iter(sols))
j=json.loads(P[1][1]['alignment.json']);A=j['first'];Bq=j['second'];s=j['substitution'];dl=j['deletion'];ins=j['insertion'];N,M=len(A),len(Bq)
D=[[0]*(M+1) for _ in range(N+1)]
for i in range(N,-1,-1):
    for q in range(M,-1,-1):
        o=[]
        if i<N:o.append(dl[A[i]]+D[i+1][q])
        if q<M:o.append(ins[Bq[q]]+D[i][q+1])
        if i<N and q<M:o.append(s[A[i]][Bq[q]]+D[i+1][q+1])
        D[i][q]=min(o) if o else 0
i=q=0;op=''
while i<N or q<M:
    if i<N and D[i][q]==dl[A[i]]+D[i+1][q]:op+='D';i+=1
    elif q<M and D[i][q]==ins[Bq[q]]+D[i][q+1]:op+='I';q+=1
    else:op+='M';i+=1;q+=1
L.save(11,a0+'\n'+f'{D[0][0]}|{op}')
