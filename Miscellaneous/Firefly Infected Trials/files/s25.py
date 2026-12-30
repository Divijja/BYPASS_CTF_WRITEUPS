from lib import *
x=load(25)['data'];T=x['transition'];O=x['output'];res=[]
for a in range(len(O)):
    for b in range(a+1,len(O)):
        q=[(a,b,"")];seen={(a,b)};r=None
        for p,s,w in q:
            if O[p]!=O[s]:r=w;break
            for c in (0,1):
                k=(T[p][c],T[s][c])
                if k not in seen:seen.add(k);q.append((*k,w+str(c)))
        res.append(r)
submit(25,res)
