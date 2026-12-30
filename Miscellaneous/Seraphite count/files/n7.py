import json,itertools,heapq
exec(open('chain.py').read())
ev={e['name']:e['json'] for e in json.load(open('note7.json'))['evidence']}
ge=ev['gate-experiments.json'];N=ev['network.json']
S={}
for g in ge['gates']:
    c=[(p,a,s) for p in range(3,10) for a in range(p) for s in range(1,p) if sum(int((t-a)%p<s)!=b for t,b in g['observations'])==g['faults']]
    assert len(c)==1,(g['gate'],c)
    S[g['gate']]=c[0]
adj={}
for e in N['edges']: adj.setdefault(e[1],[]).append(e)
def solve(mode,ordered):
    start,end=N['nodes'][0],N['nodes'][-1];cps=N['checkpoints']
    q=[(0,0,(start,),'',0,0,0,0,-1,0)] # toll,time,path,vid,energy,risk,cpmask,colors,last,granted
    seen={}
    while q:
        toll,t,path,vid,en,rk,cm,col,last,gr=heapq.heappop(q)
        u=path[-1]
        if u==end and cm==3 and col==15 and vid: return path,vid,toll,t
        key=(u,cm,col,last,gr,bool(vid))
        L=seen.setdefault(key,[])
        if any(a<=en and b<=rk and c<=t and (d<toll or (d==toll and c==t and p<=(path,vid))) for a,b,c,d,p in L): continue
        L.append((en,rk,t,toll,(path,vid)))
        for eid,o,v,tl,du,e,r,c,g in adj.get(u,[]):
            p,a,s=S[g]
            d=t
            while (d-a)%p>=s: d+=1
            at=d+du; ne=en+e; nr=rk+r
            if at>N['deadline'] or ne>N['energy'] or nr>N['risk']: continue
            base=tl+(N['change_fee'] if last>=0 and c!=last else 0)
            m=cm|sum(1<<i for i,x in enumerate(cps) if x==v)
            if ordered and v==cps[1] and not cm&1: m=cm
            grant=gr or int(v==cps[0] if mode==0 else v in cps)
            opts=[(base,vid)]
            if gr and not vid and c==N['permit_color']:
                opts.append((max(0,tl-N['permit_discount'])+base-tl,eid))
            for cost,w in opts:
                heapq.heappush(q,(toll+cost,at,path+(v,),w,ne,nr,m,col|1<<c,c,grant))
gs=';'.join('%s:%d,%d,%d'%((k,)+S[k]) for k in sorted(S))
for mode,ordered in ((0,0),(1,0),(0,1),(1,1)):
    r=solve(mode,ordered)
    if not r: continue
    a=gs+'|'+'>'.join(r[0])+'|%s|%d|%d'%r[1:]
    print(mode,ordered,a)
    try: unlock(8,a); json.dump(a,open('a7.json','w')); break
    except Exception as e: print('fail',e)
