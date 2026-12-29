import json,itertools
from collections import Counter
d=json.load(open('rec5.json'))
j=d['cases'][0]['observations'][0]['json'];imp=j["impulses"];n=len(imp);R=[(r["tick"],r["sensor"]) for r in j["readings"]]
print(n,len(R),j['corrupt_count'])
res=[]
for dd in range(12,49):
    for fv in range(-460,461):
        x,v=j["final_position"],fv;X=[x]
        for t in range(n-1,-1,-1):
            px=x-v;v=v-imp[t]+px//dd;x=px;X.append(x)
        X.reverse()
        for k in range(-3,4):
            if any(not 0<=t+k<=n for t,_ in R): continue
            for g in j["gain_options"]:
                b,c=Counter(s-g*X[t+k] for t,s in R).most_common(1)[0]
                if c>=10: res.append((c,x,v,dd,fv,k,g,b,sorted(t for t,s in R if s!=g*X[t+k]+b)[:8]))
for r in sorted(res,reverse=True)[:5]: print(r)
J=d['cases'][1]['observations'][0]['json']
print({k for k in J}, J['travel_charge'], [c['specification'][-200:] for c in d['cases']])
