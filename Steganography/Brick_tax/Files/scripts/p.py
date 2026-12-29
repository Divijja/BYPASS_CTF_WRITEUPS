import numpy as np, collections
exec(open('m.py').read().split("Dist=np.array")[0])
raw=np.array([(edges(orient(stones[n],S[n][0]))&1) for n in range(100)])  # 100x4x15
par=[1,2,4,8]; dat=[p for p in range(1,16) if p not in par]
def mk(order):  # order: hamming position held by each of the 15 dots
    res=[]
    for d in book:
        cw={p:0 for p in range(1,16)}
        for i,p in enumerate(dat): cw[p]=(d>>i)&1
        s=0
        for p in range(1,16):
            if cw[p]: s^=p
        for q in par:
            if s&q: cw[q]=1
        res.append([cw[p] for p in order])
    return np.array(res)
layouts={'std':list(range(1,16)),'data_low':dat+par,'par_low':par+dat,
 'data_msb_first':dat[::-1]+par,'par_datarev':par+dat[::-1]}
for name,o in layouts.items():
    CW=mk(o)
    for rev in (0,1):
        R=raw[...,::-1] if rev else raw
        d=(R[:,:,None,:]!=CW[None,None]).sum(3).reshape(400,181)
        m=d.min(1); uniq=[(int(row.argmin())) for row in d if (row<=2).sum()==1]
        c=collections.Counter(u for u in uniq if u)
        print(name,rev,'dmin',np.bincount(m),'uniq',len(uniq),'distinct',len(c),'maxmult',max(c.values(),default=0))
