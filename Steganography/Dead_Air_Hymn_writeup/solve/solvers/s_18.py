import ast
from collections import Counter
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def budget(j):
    d=j['observations'][0]['json'];it=sorted(L(d['items']),key=lambda x:x['id']);B=L(d['budgets'])
    dp=[None]*(len(it)+1);dp[-1]=np.zeros([b+1 for b in B],np.int32)
    for i in range(len(it)-1,-1,-1):
        a,b,c=it[i]['costs'];v=it[i]['value'];n=dp[i+1].copy()
        if a<=B[0] and b<=B[1] and c<=B[2]:
            s=n[a:,b:,c:];np.maximum(s,dp[i+1][:B[0]+1-a,:B[1]+1-b,:B[2]+1-c]+v,out=s)
        dp[i]=n
    r=list(B);sel=[]
    for i,x in enumerate(it):
        a,b,c=x['costs']
        if a<=r[0] and b<=r[1] and c<=r[2] and dp[i+1][r[0]-a,r[1]-b,r[2]-c]+x['value']==dp[i][tuple(r)]:
            sel.append(x['id']);r=[r[0]-a,r[1]-b,r[2]-c]
    return f"{dp[0][tuple(B)]}|{','.join(sel)}"
def feedback(j):
    d=j['observations'][0]['json'];pr=L(d['probes']);t=L(d['target']);res=[]
    for P in range(5,11):
        for a in range(251):
            vs=[Counter() for _ in range(P)];first=Counter()
            for m,c in pr:
                first[(c[0]-m[0])%251]+=1
                for i in range(1,len(m)): vs[i%P][(c[i]-m[i]-a*c[i-1])%251]+=1
            bad=sum(sum(v.values())-v.most_common(1)[0][1] for v in vs)
            res.append((bad,P,a,[v.most_common(1)[0][0] for v in vs],first.most_common(1)[0][0]))
    res.sort()
    bad,P,a,k,f=res[0];print('bad',bad,res[1][0])
    out=chr((t[0]-f)%251)
    for i in range(1,len(t)): out+=chr((t[i]-k[i%P]-a*t[i-1])%251)
    return out
SOLVERS={'Threefold Budget':budget,'Feedback Alphabet':feedback}
