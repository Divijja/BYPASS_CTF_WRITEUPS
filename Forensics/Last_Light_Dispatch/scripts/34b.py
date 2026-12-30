import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(34);g={o['name']:o['json'] for o in A['observations']};H=g['headers.json']
off={m:Counter(c['trusted']-c['raw'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0] for m in('amber','obsidian')};print(off)
am=[(f['raw_time']+off['amber'],f['fragment']) for f in g['amber.json']['fragments']];ob=[(f['raw_time']+off['obsidian'],f['fragment']) for f in g['obsidian.json']['fragments']]
V=[]
for h in H['headers']:
    A1=[f for t,f in am if abs(t-h['time'])<=2];O1=[f for t,f in ob if abs(t-h['time'])<=2]
    for a in A1:
        for o in O1:
            pl=a+o
            if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{pl}|{h['parent']}".encode()).hexdigest()==h['digest']:V.append((h,pl))
print(len(V));by=defaultdict(list)
for h,pl in V:by[h['parent'],h['sequence']].append((h,pl))
sols=[]
def rec(par,seq,acc):
    if seq==H['records']:
        if par==H['terminal']:sols.append(acc)
        return
    for h,pl in by.get((par,seq),[]):rec(h['digest'],seq+1,acc+[(h['id'],pl)])
rec(H['genesis'],0,[]);print(len(sols));s=sols[0]
a1=','.join(i for i,_ in s)+'|'+hashlib.sha256(''.join(p for _,p in s).encode()).hexdigest()
e=B['observations'][0]['json'];p=e['p'];Pr=e['probes'];random.seed(1);W=[]
for k in range(6):
    while True:
        t=random.sample(Pr,7);w,N=solve([x+[1] for x,y in t],[y[k] for x,y in t],p)
        if w is None or N:continue
        if sum((sum(a*b for a,b in zip(w,x+[1]))-y[k])%p!=0 for x,y in Pr)<=5:W.append(w);break
o=[]
for y in e['target']:
    z,N=solve([w[:6] for w in W],[v-w[6] for v,w in zip(y,W)],p);o+=z
a2=bytes(o).rstrip(b'\0');print(a2,hashlib.sha256(a2).hexdigest()==e['answer_sha256']);fin(34,a1,a2.decode())
