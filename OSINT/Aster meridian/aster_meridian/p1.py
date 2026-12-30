import json,re,hashlib,sys
h=open(sys.argv[1],encoding='utf8').read()
J=[json.loads(x) for x in re.findall(r'<script type="application/json">(.*?)</script>',h,re.S)]
g=J[0][0]['json'];E=g['edges'];C=g['costs'];n=len(C);K=len(C[0])
adj=[set() for _ in range(n)]
for a,b in E:adj[a].add(b);adj[b].add(a)
mins=[min(c) for c in C];suf=[sum(mins[i:]) for i in range(n+1)]
best=[10**9,None];x=[0]*n
def dfs(i,cost):
    if cost+suf[i]>=best[0]:return
    if i==n:best[:]=[cost,x[:]];return
    for k in range(K):
        if all(x[j]!=k for j in adj[i] if j<i):x[i]=k;dfs(i+1,cost+C[i][k])
dfs(0,0);a1=f"{best[0]}|"+''.join(map(str,best[1]))
o=J[1][0]['json'];T={(s,i):(out,nx) for s,i,out,nx in o['probes']}
s=0;inp=''
for t in o['target']:
    i=[i for (ss,i),(out,nx) in T.items() if ss==s and out==t][0];inp+=str(i);s=T[(s,i)][1]
print(a1);print(hashlib.sha256(inp.encode()).hexdigest()==o['answer_sha256'])
open('ans1.txt','w').write(a1+'\n'+inp)
