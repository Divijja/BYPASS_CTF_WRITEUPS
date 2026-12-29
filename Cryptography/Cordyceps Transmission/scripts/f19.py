from lib import *
c=load(19);d=ob(c[0]);P=d['p']
M={x*x+17*x+9:x for x in range(1,101)}
rows=[]
for u,v,w in d['shares']:
    x=M[u];assert (x**3+3*x)%P==v;rows.append((x,w))
src=open('f11.py').read();exec(src[src.index('def bw(rows,k,e)'):src.index('rows=[((r[')])
co=bw(rows,12,9);assert sum(ev(co,x)!=y for x,y in rows)==9
a=','.join(map(str,co))
s=ob(c[1]);B=s['bases'];pr=s['probes']
def dig(n):
    o=[]
    for b in B:o.append(n%b);n//=b
    return o
D=[dig(n) for n,_ in pr]
perm=[]
for j in range(len(B)):
    m=[i for i in range(len(B)) if all(D[t][i]==pr[t][1][j] for t in range(len(pr)))];assert len(m)==1;perm.append(m[0])
print([k for k in s]);t=s['target'];dg=[0]*len(B)
for j,i in enumerate(perm):dg[i]=t[j]
n=0;mul=1
for v,b in zip(dg,B):n+=v*mul;mul*=b
h=s.get('answer_sha256');print(a,n,h is None or hashlib.sha256(str(n).encode()).hexdigest()==h)
nxt(19,a,str(n))
