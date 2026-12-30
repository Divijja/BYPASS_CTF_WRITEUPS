from lib import *
x=load(14)['data'];pin=dict(x['pinned']);res=[]
for init in (0,1):
    v=[pin.get(i,init) for i in range(len(x['operations']))]
    while True:
        n=[pin[i] if i in pin else int((all if o=='AND' else any)(v[j] for j in ins)) for i,(ins,o) in enumerate(zip(x['inputs'],x['operations']))]
        if n==v:break
        v=n
    res.append(v)
submit(14,res)
