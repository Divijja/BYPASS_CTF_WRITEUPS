from lib import *
E=load(18,open('a17').read())['loom.json'];W=E['width'];Z=(1<<W)-1
rl=lambda x,k:((x<<k)|(x>>(W-k)))&Z
def F(x,rule):
    L=rl(x,1);R=rl(x,W-1);o=0
    for i in range(8):
        if rule>>i&1:
            o|=(L if i&4 else ~L)&(x if i&2 else ~x)&(R if i&1 else ~R)&Z
    return o
for rule in range(256):
    k=None;cands=None
    for c in E['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']): a,b=b,a^F(b,rule)
        s={k for k in range(W) if [rl(a,k),rl(b,k)]==c['exported']}
        cands=s if cands is None else cands&s
        if not cands:break
    for k in cands:
        for stated in ((W-k)%W,k):
            a,b=[rl(x,(W-k)%W) for x in E['exported_terminal']]
            for _ in range(E['main_steps']): a,b=b^F(a,rule),a
            ans=f'{rule},{stated},{a},{b}'
            try: note(19,ans)
            except Exception: continue
            print(ans);open('a18','w').write(ans);show(19,ans);raise SystemExit
    if cands: print('cand',rule,cands)
