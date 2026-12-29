def latent(D,spec):
    o=D['automaton.json'];T=o['transition_cost'];E=o['emission_cost'];ob=o['observations'];S=o['states'];n=len(S)
    idx=lambda v:S.index(v) if isinstance(v,str) else v
    st,tm=idx(o['start']),idx(o['terminal'])
    f={j:(0,()) for j in [tm]};nxt={tm:(E[tm][ob[-1]],(tm,))}
    for t in range(len(ob)-2,-1,-1):
        cur={}
        for j in range(n):
            c,path=min((E[j][ob[t]]+T[j][k]+v[0],(j,)+v[1]) for k,v in nxt.items())
            cur[j]=(c,path)
        nxt=cur
    c,path=min((T[st][j]+v[0],v[1]) for j,v in nxt.items())
    return '%d|'%c+''.join(S[j] for j in path)
SOLVERS['Latent Channel']=latent
def loom(D,spec):
    o=D['loom.json'];W=o['width'];M=(1<<W)-1
    rl=lambda x,k:((x<<k)|(x>>(W-k)))&M
    def F(x,r):
        L=rl(x,1);R_=rl(x,W-1);out=0
        for i in range(8):
            if r>>i&1:out|=(L if i&4 else L^M)&(x if i&2 else x^M)&(R_ if i&1 else R_^M)
        return out
    pass
    res=[]
    for r in range(256):
        for rot in range(W):
            ok=True
            for c in o['calibration']:
                a,b=c['initial']
                for _ in range(c['steps']):a,b=b,a^F(b,r)
                if [rl(a,rot),rl(b,rot)]!=c['exported']:ok=False;break
            if ok:res.append((r,rot))
    assert len(res)==1,res;r,rot=res[0]
    cap={'exported':o['exported_terminal'],'steps':o['main_steps']}
    pass
    a,b=[rl(v,(W-rot)%W) for v in cap['exported']]
    for _ in range(cap['steps']):a,b=b^F(a,r),a
    return '%d,%d,%d,%d'%(r,rot,a,b)
SOLVERS['Reversible Loom']=loom
