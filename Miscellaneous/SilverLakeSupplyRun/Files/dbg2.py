import json
j=json.load(open('rec5.json'))['cases'][1]['observations'][0]['json']
J=j["jobs"];C=j["crews"];nj=len(J)
print([c["id"] for c in C],[x["id"] for x in J]==[f"J{i:02}" for i in range(14)],len(j["fees"]),len(j["initial_travel"][0]),len(j["transfer_time"]))
opts=[]
for c in range(7):
    L=[]
    for a in range(nj):
        for b in range(nj):
            if a==b or j["fees"][c][a] is None or j["fees"][c][b] is None: continue
            s1=max(J[a]["earliest"],C[c]["ready"]+j["initial_travel"][c][a]);f1=s1+J[a]["duration"]
            s2=max(J[b]["earliest"],f1+j["transfer_time"][a][b]);f2=s2+J[b]["duration"]
            if f1>J[a]["latest_finish"] or f2>J[b]["latest_finish"]: continue
            T=set()
            if J[a]["equipment"]: T|=set(range(s1,f1))
            if J[b]["equipment"]: T|=set(range(s2,f2))
            m=sum(1<<t for t in T)
            L.append((j["fees"][c][a]+j["fees"][c][b]+j["transfer_fee"][a][b]+j["initial_travel"][c][a]*j["travel_charge"],((a,b),),1<<a|1<<b,m))
    opts.append(L)
states={(0,0):(0,())}
for L in opts:
    N={}
    for (jm,rm),(c,v) in states.items():
        for cost,p,m,r in L:
            if m&jm or r&rm: continue
            k=(jm|m,rm|r);x=(c+cost,v+p)
            if k not in N or x<N[k]: N[k]=x
    states=N;print(len(states),flush=True)
res=sorted(v for (jm,rm),v in states.items() if jm==(1<<14)-1)
print(res[:3])
