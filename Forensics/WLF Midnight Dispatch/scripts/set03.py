from common import *
ans=[]
R=load(3);J=obs(R[0],'automaton.json');print({k:(v if k not in('transition_cost','emission_cost','observations') else len(v)) for k,v in J.items()})
T,E,O,S_=J['transition_cost'],J['emission_cost'],J['observations'],J['states'];n=len(S_)
ix=lambda v:S_.index(v) if isinstance(v,str) else v
start,term=ix(J['start']),ix(J['terminal'])
V=[None]*(len(O)+1);V[-1]=[0 if j==term else 10**18 for j in range(n)]
for t in range(len(O)-1,-1,-1):
    V[t]=[min(T[i][j]+E[j][O[t]]+V[t+1][j] for j in range(n)) for i in range(n)]
h=start;path=''
for t in range(len(O)):
    h=min(j for j in range(n) if T[h][j]+E[j][O[t]]+V[t+1][j]==V[t][h]);path+=S_[h]
ans.append(f'{V[0][start]}|{path}')
J=obs(R[1],'observations.json');G=collections.defaultdict(list)
for r in J['rows']: G[r[0]].append(r)
out=b''
for s in sorted(G):
    found=set()
    for k,st,crc in {(r[1],r[2],r[4]) for r in G[s]}:
        for c in itertools.product(*[{r[3][i] for r in G[s]} for i in range(8)]):
            prev=st;p=bytearray()
            for x in c: prev=x^prev^k;p.append(prev)
            if zlib.crc32(p)==crc: found.add(bytes(p))
    assert len(found)==1,(s,found);out+=found.pop()
ans.append(out.decode());print(ans)
advance(3,ans)
