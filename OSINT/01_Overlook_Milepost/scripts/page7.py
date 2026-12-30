from lib import *
from collections import defaultdict
E=json.load(open('n7.txt'))['evidence'];e=E[1]['json'];S={}
for g in E[0]['json']['gates']:
    o=g['observations'];r=sorted((sum(((t-a)%p<s)!=bool(b) for t,b in o),p,a,s) for p in range(3,10) for a in range(p) for s in range(1,p))
    print(g['gate'],g['faults'],r[:3]);S[g['gate']]=r[0][1:]
e['edges']=[x[:8]+[S[x[8]][0],S[x[8]][1],S[x[8]][2]] for x in e['edges']]
N=e['nodes'];ix={n:i for i,n in enumerate(N)}
c1,c2=[ix[c] for c in e['checkpoints']];L=len(N)-1
out=defaultdict(list)
for i,o,d,*r in e['edges']:
    o,d=ix[o],ix[d]; assert o<d
    if any(o<c<d for c in(c1,c2)): continue
    out[o].append((i,d,*r))
INF=10**9;h=[[INF]*3 for _ in N];h[L]=[0,0,0]
for n in range(L-1,-1,-1):
    for i,d,toll,dur,en,ri,*_ in out[n]:
        for k,v in enumerate((dur,en,ri)): h[n][k]=min(h[n][k],h[d][k]+v)
cols={r[-4] for v in out.values() for r in v};full=sum(1<<c for c in cols)
st=[defaultdict(list) for _ in N];st[0][(None,0,0)]=[(0,0,0,0,(0,),'')]
def pareto(l):
    l.sort();k=[]
    for x in l:
        if not any(all(a<=b for a,b in zip(y,x)) for y in k): k.append(x)
    return k
for n in range(L):
    tot=0
    for (lc,m,v),l in st[n].items():
        if n==c1: v=1
        for c,t,en,ri,p,ve in pareto(l):
            tot+=1
            for i,d,toll,dur,ee,rr,col,per,ph,op in out[n]:
                s=t
                while (s-ph)%per>=op:s+=1
                t2,e2,r2=s+dur,en+ee,ri+rr
                if t2+h[d][0]>e['deadline'] or e2+h[d][1]>e['energy'] or r2+h[d][2]>e['risk']:continue
                f=e['change_fee'] if lc not in(None,col) else 0
                st[d][(col,m|1<<col,v)].append((c+toll+f,t2,e2,r2,p+(d,),ve))
                if v==1 and col==e['permit_color']: st[d][(col,m|1<<col,2)].append((c+max(0,toll-e['permit_discount'])+f,t2,e2,r2,p+(d,),i))
    st[n]=None;print(n,tot,end=' ',flush=True)
F=sorted((c,t,p,ve) for (lc,m,v),l in st[L].items() if v==2 and m==full for c,t,_,_,p,ve in l);print(F[:3])
c,t,p,ve=F[0];a=';'.join(f'{k}:{p_},{q},{r}' for k,(p_,q,r) in sorted(S.items()))+'|'+'>'.join(N[i] for i in p)+f'|{ve}|{c}|{t}';print(a);T=unlock(8,a)
if T: open('a7','w').write(a);show(T,16000)
