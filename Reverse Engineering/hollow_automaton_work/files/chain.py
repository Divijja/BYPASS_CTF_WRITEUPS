import json,sys,heapq,itertools
exec(open('a.py').read())
SOLVERS={}
def blackout(D,spec):
    g=D['gate-experiments.json'];net=D['network.json']
    lo,hi=g['period_range'];S={}
    for x in g['gates']:
        c=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p)
           if sum(((t-a)%p<s)!=bool(v) for t,v in x['observations'])==x['faults']]
        assert len(c)==1,(x['gate'],c[:5]);S[x['gate']]=c[0]
    E={}
    for e in net['edges']:E.setdefault(e[1],[]).append(e)
    nodes=net['nodes'];cps=net['checkpoints'];out=[]
    for mode in ('listed','any'):
        h=[(0,0,(nodes[0],),'',0,0,0,None,0,0)];seen={};res=None
        while h:
            cost,t,path,vid,en,rk,cm,last,cp,_=heapq.heappop(h);n=path[-1]
            if n==nodes[-1] and cm==15 and cp==3 and vid: res=(cost,t,path,vid);break
            key=(n,cm,last,cp,bool(vid));L=seen.setdefault(key,[])
            if any(a<=t and b<=en and c<=rk for a,b,c in L):continue
            L.append((t,en,rk))
            for i,o,d,toll,dur,ee,r,col,gate in E.get(n,[]):
                p,a,s=S[gate];dep=t
                while (dep-a)%p>=s:dep+=1
                nt=dep+dur;ne=en+ee;nr=rk+r
                if nt>net['deadline'] or ne>net['energy'] or nr>net['risk']:continue
                base=cost+toll+(net['change_fee'] if last is not None and last!=col else 0)
                ncp=cp|sum(1<<k for k,c in enumerate(cps) if c==d)
                opts=[(base,vid)]
                if not vid and (cp&1 if mode=='listed' else cp) and col==net['permit_color']:
                    opts.append((base-min(toll,net['permit_discount']),i))
                cols=sorted({x[7] for x in net['edges']})
                for c2,v2 in opts:
                    heapq.heappush(h,(c2,nt,path+(d,),v2,ne,nr,cm|1<<cols.index(col),col,ncp,0))
        out.append(res)
    print('modes',out)
    cost,t,path,vid=out[0]
    return ';'.join('%s:%d,%d,%d'%((k,)+S[k]) for k in sorted(S))+'|'+'>'.join(path)+'|%s|%d|%d'%(vid,cost,t)
SOLVERS['Blackout Timetable']=blackout
def run():
    prev="DISPATCH-152035707A662EA746BBDF89044EC6E2688DB81D7845FC40"
    try: cache=json.load(open('ans.json'))
    except Exception: cache={}
    for seq in range(1,len(R)):   # the last record is the flag itself
        answers=[];missing=False
        for idx,(spec,raw) in enumerate(op(seq,prev)):
            title=spec.split('\n')[0];key='%d.%d'%(seq,idx)
            if key in cache: answers.append(cache[key]);continue
            data=json.loads(raw);D={x['name']:x.get('json',x) for x in data} if isinstance(data,list) else data
            if title not in SOLVERS:
                print('== record',key,'==');print(spec)
                for x in data:
                    print('--',x['name'],list(x));print(json.dumps(x.get('json',x))[:1500])
                json.dump(data,open('cur_%s.json'%key,'w'));missing=True;continue
            a=SOLVERS[title](D,spec);print(key,title,a[-150:]);answers.append(a);cache[key]=a;json.dump(cache,open('ans.json','w'))
        if missing: return
        prev='\n'.join(answers)
    ct=R[-1];k=hashlib.shake_256(b'HA'+len(R).to_bytes(4,'big')+prev.encode()).digest(len(ct))
    print('FLAG',zlib.decompress(bytes(x^y for x,y in zip(ct,k))).decode())
