import json,random
exec(open('chain.py').read())
j=json.load(open('note20.json'))['evidence'][0]['json']
E=j['constraints'];print(len(E),{k:v for k,v in j.items() if k!='constraints'})
random.seed(0)
for it in range(200000):
    x={}
    par={}
    def f(u):
        while par.setdefault(u,u)!=u:par[u]=par[par[u]];u=par[u]
        return u
    adj={}
    for a,b,d in random.sample(E,len(E)):
        if f(a)!=f(b):
            par[f(a)]=f(b);adj.setdefault(a,[]).append((b,d));adj.setdefault(b,[]).append((a,-d))
    s=next(iter(adj));x={s:0};st=[s]
    while st:
        u=st.pop()
        for v,d in adj[u]:
            if v not in x:x[v]=x[u]+d;st.append(v)
    bad=sum(x[b]-x[a]!=d for a,b,d in E)
    if bad<=6:break
print(it,bad,len(x),len(set(x.values())))
order=sorted(x,key=x.get)
for o in (order,order[::-1]):
    a=','.join(o)
    try: unlock(21,a);json.dump(a,open('a20.json','w'));break
    except Exception as e:print('fail',e)
