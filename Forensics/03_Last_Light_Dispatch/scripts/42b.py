import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(42);g={o['name']:o['json'] for o in A['observations']};bal=g['balances.json'];cl=g['clearing.json'];me=g['merchant.json']
def dedup(L):
    d={}
    for x in L:
        k=x['id']
        if k in d and d[k]!=x:print('conflict',k)
        d.setdefault(k,x)
    return list(d.values())
P=dedup(me['events']);C=dedup(cl['credits']);Rf=dedup(me['refunds']);print(len(P),len(C),len(Rf),len(me['events']),len(cl['credits']),len(me['refunds']))
off={t:Counter(c['raw']-c['trusted'] for c in cl['clock_calibration'] if c['terminal']==t).most_common(1)[0][0] for t in {c['terminal'] for c in cl['clock_calibration']}}
def conv(a,r):n,d=cl['rates'][r];return (2*n*a+d)//(2*d)
gp=defaultdict(list);gc=defaultdict(list)
for p in P:gp[(p['terminal'],p['auth'],p['rate'],conv(p['minor'],p['rate']))].append(p)
for c in C:gc[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append(c)
match={};miss=0
for k,ps in gp.items():
    cs=sorted(gc.get(k,[]),key=lambda c:(c['raw_time']-off[c['terminal']],c['id']));ps=sorted(ps,key=lambda p:(p['time'],p['id']))
    if len(cs)!=len(ps):miss+=1;print('count',k,len(ps),len(cs));continue
    for p,c in zip(ps,cs):
        if c['raw_time']-off[c['terminal']]-p['time'] not in(0,1):print('time',p,c)
        match[p['id']]=c
print(len(match),miss)
B_=dict(bal['opening']);Pd={p['id']:p for p in P}
for p in P:
    c=match[p['id']];B_[p['source']]-=p['minor'];B_[c['destination']]+=c['settled_minor']
for r in Rf:
    p=Pd[r['payment']];c=match[p['id']];B_[p['source']]+=r['minor'];B_[c['destination']]-=conv(r['minor'],p['rate'])
diff={k:bal['reported_close'][k]-B_[k] for k in B_ if bal['reported_close'][k]!=B_[k]};print(len(diff))
a1=','.join(f'{k}:{v}' for k,v in sorted(diff.items()));a2=echoes(B['observations']);print(a1);fin(42,a1,a2)
