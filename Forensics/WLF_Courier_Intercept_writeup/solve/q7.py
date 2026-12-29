exec(open('chain.py').read())
d=json.loads(open('page7.json').read())['evidence'][0]['json']
T,E,O=d['transition_cost'],d['emission_cost'],d['observations'];n=len(O);S=range(len(T))
INF=10**12
V=[[INF]*len(T) for _ in range(n+1)]
V[n]=[0 if s==d['terminal'] else INF for s in S]  # cost after state at n-1
for i in range(n-1,0,-1):
    V[i]=[min(T[s][j]+E[j][O[i]]+V[i+1][j] for j in S) for s in S] if i<n else V[i]
def step(prev,i): return min((T[prev][j]+E[j][O[i]]+(V[i+1][j] if i+1<=n else 0),j) for j in S)
p=d['start'];path=[];total=step(p,0)[0]
for i in range(n):
    _,p=step(p,i);path.append(p)
assert path[-1]==d['terminal']
ans=str(total)+'|'+''.join(d['states'][s] for s in path)
open('ans7.txt','w').write(ans);print(ans);r=page(8,ans);print(r[:5000],len(r))
