def datum(D,spec):
    o=D['relative-control.json'];br=D['beacon-ranges.json'];ties=o['ties']
    I=(1,(0,1,2),(1,1,1),(0,0,0));T={o['global_frame']:I}
    def app(t,v):
        s,ax,sg,off=t;return tuple(s*sg[i]*v[ax[i]]+off[i] for i in range(3))
    pairs=collections.defaultdict(list)
    for t in ties:pairs[frozenset((t['a'],t['b']))].append(t)
    changed=True
    while changed:
        changed=False
        for pr,l in pairs.items():
            known=[f for f in pr if f in T]
            if len(known)!=1:continue
            k=known[0];u=next(f for f in pr if f!=k)
            obs=[]
            for t in l:
                a,b=(t['a_local'],t['b_local']) if t['a']==k else (t['b_local'],t['a_local'])
                obs.append((app(T[k],a),b))
            found=[]
            for s in o['scales']:
                for ax in itertools.permutations(range(3)):
                    for sg in itertools.product((1,-1),repeat=3):
                        c=collections.Counter(tuple(g[i]-s*sg[i]*b[ax[i]] for i in range(3)) for g,b in obs)
                        off,n=c.most_common(1)[0]
                        if n>=o['genuine_per_pair']:found.append((s,ax,sg,off))
            assert len(found)==1,(u,found);T[u]=found[0];changed=True
    assert len(T)==5
    badt=sorted(t['id'] for t in ties if app(T[t['a']],t['a_local'])!=app(T[t['b']],t['b_local']))
    st=[(s['id'],app(T[s['frame']],s['local']),s['squared_range']) for s in br['stations']]
    random.seed(9);lo,hi=br['bounds'];p=1000003
    for it in range(20000):
        q=random.sample(st,4);_,g0,r0=q[0]
        rows=[[2*(g[i]-g0[i])%p for i in range(3)]+[(sum(v*v for v in g)-sum(v*v for v in g0)-r+r0)%p] for _,g,r in q[1:]]
        s=solve_mod(rows,p,3)
        if not s:continue
        x=[v if v<p//2 else v-p for v in s]
        if not all(lo<=v<=hi for v in x):continue
        good=[i for i,g,r in st if sum((a-b)**2 for a,b in zip(g,x))==r]
        if len(good)==br['genuine_ranges']:
            break
    else:raise Exception('beacon')
    # rejected ranges are those inconsistent with the true beacon, including the coherent decoy
    other=[i for i,g,r in st if i not in good]
    decoy=None
    return x,badt,st,good,other
def datum_answer(D,spec):
    x,badt,st,good,other=datum(D,spec)
    # "corrupted range IDs" = every station that disagrees with the true beacon (decoys included)
    return '%d,%d,%d|'%tuple(x)+','.join(badt)+'|'+','.join(sorted(other))
SOLVERS['Relative Datum']=datum_answer
def labyrinth(D,spec):
    o=D['labyrinth.json'];G=o['rows'];lim=o['time_limit'];H_,W_=len(G),len(G[0])
    start=next((r,c) for r in range(H_) for c in range(W_) if G[r][c]=='S')
    full=0;doors_all=0
    for row in G:
        for ch in row:
            if ch in 'abc':full|=1<<'abc'.index(ch)
            if ch in 'ABC':doors_all|=1<<'ABC'.index(ch)
    moves={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
    h=[(0,'',start[0],start[1],0,0,0)];seen=set()
    while h:
        t,path,r,c,k,d,sw=heapq.heappop(h)
        if G[r][c]=='X':return '%d|%s'%(t,path)
        key=(r,c,k,d,sw,t%5)
        if key in seen:continue
        seen.add(key)
        for mv,(dr,dc) in moves.items():
            y,x=r+dr,c+dc;ch=G[y][x];nk,nd,ns=k,d,sw
            if mv=='W':nt=t+1
            else:
                if ch=='#':continue
                nt=t+(3 if ch=='~' else 1)
                if ch in 'abc':nk|=1<<'abc'.index(ch)
                elif ch in 'ABC':
                    b=1<<'ABC'.index(ch)
                    if not nd&b:
                        if not nk&b:continue
                        nd|=b
                elif ch in '1234':ns^=1<<(int(ch)-1)
                elif ch=='!' and sw!=15:continue
                elif ch=='%' and sw&5!=5:continue
                elif ch=='?' and nt%5 not in(0,1):continue
                elif ch=='X' and not(nk==full and nd==doors_all and sw==15):continue
            if nt<=lim:heapq.heappush(h,(nt,path+mv,y,x,nk,nd,ns))
    raise Exception('lab')
SOLVERS['Locked Circuit: Clockwork Labyrinth']=labyrinth
