import sys;sys.path.insert(0,'.')
from lib import *
P=load(13)
D=P[0][2];H=D['headers.json']
off={}
for m in('amber','obsidian'):
    off[m]=collections.Counter(s['raw']-s['trusted'] for s in H['clock_calibration'] if s['medium']==m).most_common(1)[0][0]
F={m:D[m+'.json']['fragments'] for m in off}
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
valid={}
for h in H['headers']:
    A=[f['fragment'] for f in F['amber'] if abs(f['raw_time']-off['amber']-h['time'])<=2]
    B=[f['fragment'] for f in F['obsidian'] if abs(f['raw_time']-off['obsidian']-h['time'])<=2]
    for a in A:
        for b in B:
            if sha('%s|%d|%d|%s|%s'%(h['id'],h['sequence'],h['time'],a+b,h['parent']))==h['digest']:
                valid[h['digest']]=(h,a+b)
chain=[];d=H['terminal']
while d!=H['genesis']:
    h,p=valid[d];chain.append((h,p));d=h['parent']
chain.reverse();assert [h['sequence'] for h,p in chain]==list(range(42))
a1=','.join(h['id'] for h,p in chain)+'|'+sha(''.join(p for h,p in chain))
a=P[1][2]['automaton.json'];T,E,O=a['transition_cost'],a['emission_cost'],a['observations'];n=len(T)
nxt={a['terminal']:(E[a['terminal']][O[-1]],(a['terminal'],))}
for t in range(len(O)-2,-1,-1):
    nxt={i:min((E[i][O[t]]+T[i][j]+c,(i,)+path) for j,(c,path) in nxt.items()) for i in range(n)}
c,path=min((T[a['start']][j]+c,p) for j,(c,p) in nxt.items())
a2='%d|'%c+''.join(a['states'][i] for i in path)
open('a13.txt','w').write(a1+'\n'+a2)
