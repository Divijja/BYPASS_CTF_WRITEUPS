# 01_Overlook_Milepost: all solve scripts concatenated in run order (reference copy).
# The runnable split versions are in scripts/ (see scripts/run_all.sh).


# ======================= lib.py =======================
import zlib,struct,json,hashlib,hmac,base64
def notebook():
    d=open('Overlook_Milepost.png','rb').read();i=8
    while i<len(d):
        n,t=struct.unpack('>I4s',d[i:i+8])
        if t==b'tEXt': return json.loads(d[i+8:i+8+n].split(b'\0',1)[1])['notebook']
        i+=12+n
def unlock(n,prev):
    N=notebook();p=N['pages'][n-1];b=base64.b64decode(p['body'])
    k=hashlib.sha256(prev.encode()+bytes.fromhex(N['salt'])).digest()
    ks=b''.join(hmac.new(k,struct.pack('>HI',n,c),hashlib.sha256).digest() for c in range(len(b)//32+1))
    try:t=zlib.decompress(bytes(x^y for x,y in zip(b,ks)))
    except zlib.error: return None
    assert hashlib.sha256(t).hexdigest()==p['sha256']
    open(f'n{n}.txt','wb').write(t);return t
def show(t,lim=1500):
    try:j=json.loads(t)
    except Exception: print(t[:6000]);return
    print({k:v for k,v in j.items() if k not in('description','evidence')});print(j['description'])
    for e in j['evidence']:
        print('##',e['name'],{k:(v if len(str(v))<lim else str(v)[:lim]+f'...[{len(str(v))}]') for k,v in e.items() if k!='name'})

# ======================= 00_stage0.py =======================
import sys,zlib,struct,json,hashlib,hmac,base64,itertools
from PIL import Image
import numpy as np
d=open('Overlook_Milepost.png','rb').read();i=8
while i<len(d):
    n,t=struct.unpack('>I4s',d[i:i+8]);c=d[i+8:i+8+n];i+=12+n
    if t==b'tEXt': k,v=c.split(b'\0',1); S=json.loads(v)
    else: print(t,n)
print(S.keys(),S['notebook'].keys())
for p in S['notebook']['pages']: print({k:(v if len(str(v))<200 else len(v)) for k,v in p.items()})
a=np.array(Image.open('Overlook_Milepost.png')).astype(int)
leg=np.array(S['legend']);pal=S['landmark_palette'];P=37
out=[]
for ch in S['charts']:
    q=ch['chart'];im=a[:,q*P:(q+1)*P]
    pts=[[(int(x),int(y)) for y,x in np.argwhere((im==c).all(2))] for c in pal]
    print(q,pts)
    L=ch['landmark_coordinates'];sol=set()
    for combo in itertools.product(*pts):
        for tri in itertools.combinations(range(6),3):
            M=[[*L[t],1] for t in tri]
            (A,B,C),(D,E,F),(G,H,I)=M
            det=(A*(E*I-F*H)-B*(D*I-F*G)+C*(D*H-E*G))%P
            if not det: continue
            iv=pow(det,-1,P)
            adj=[[E*I-F*H,C*H-B*I,B*F-C*E],[F*G-D*I,A*I-C*G,C*D-A*F],[D*H-E*G,B*G-A*H,A*E-B*D]]
            m=tuple(tuple(sum(adj[r][k]*combo[tri[k]][o] for k in range(3))*iv%P for r in range(3)) for o in(0,1))
            f=lambda x,y:tuple((r[0]*x+r[1]*y+r[2])%P for r in m)
            if all(f(*L[j])==combo[j] for j in range(6)): sol.add(m)
            break
    print(sol); m,=sol
    for r in ch['range_observations']:
        c=[(x,y) for x in range(P) for y in range(P) if sum((x-u)**2+(y-v)**2==w for (u,v),w in zip(L,r))==5]
        (x,y),=c
        X,Y=[(k[0]*x+k[1]*y+k[2])%P for k in m]
        dd=((leg-im[Y,X])**2).sum(1); s=np.sort(dd)
        out.append([q,x,y,int(dd.argmin())]); print(out[-1],im[Y,X],s[:2])
tok=hashlib.sha256(json.dumps(out,separators=(',',':')).encode()).hexdigest();print(tok)
prev=tok;salt=S['notebook']['salt']
for p in S['notebook']['pages']:
    b=base64.b64decode(p['body']);n=p['number'];ok=0
    for sl in(bytes.fromhex(salt),salt.encode()):
        key=hashlib.sha256(prev.encode()+sl).digest()
        ks=b''.join(hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest() for c in range(len(b)//32+1))
        try: t=zlib.decompress(bytes(x^y for x,y in zip(b,ks)));ok=1;break
        except Exception as e: print(e)
    if not ok: break
    print(n,len(t),hashlib.sha256(t).hexdigest(),{k:v for k,v in p.items() if k!='body'});open(f'n{n}.txt','wb').write(t);print(t[:6000]);break

# ======================= page1.py =======================
import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np
sys.setrecursionlimit(10000)
j=json.load(open('n1.txt'));ev=j['evidence']
print([e['name'] for e in ev if not e['name'].startswith('tiles')])
T={}
for e in ev:
    if e['name'].startswith('tiles'):
        b=base64.b64decode(e['base64']);a=np.frombuffer(b[-1728:],np.uint8).reshape(24,24,3).astype(int)
        T[e['name'][6:-4]]=a
ids=list(T);print(len(ids))
def edges(a): return [a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
O=[(t,k,edges(np.rot90(T[t],-k))) for t in ids for k in range(4)]
dark=[[bool((x<=6).all()) for x in o[2]] for o in O]
E=np.array([o[2] for o in O]) # n,4,22,3
R=E[:,:,::-1]
H=np.array([[abs(E[i,1]-R[k,3]).sum() for k in range(len(O))] for i in range(len(O))])<=228
V=np.array([[abs(E[i,2]-R[k,0]).sum() for k in range(len(O))] for i in range(len(O))])<=228
N=7;sols=[];g=[]
def rec():
    p=len(g)
    if p==49: sols.append(list(g));return
    r,c=divmod(p,7);want=[r==0,c==6,r==6,c==0]
    used={O[i][0] for i in g}
    for i,o in enumerate(O):
        if o[0] in used or dark[i]!=want: continue
        if p==0 and o[0]!='U2YHRCFB':continue
        if c and not H[g[-1],i]:continue
        if r and not V[g[p-7],i]:continue
        g.append(i);rec();g.pop()
rec();print(len(sols))
for s in sols:
    a=','.join(f'{O[i][0]}:{O[i][1]}' for i in s);t=unlock(2,a)
    if t: open('a1','w').write(a);show(t);break

# ======================= page2.py =======================
from lib import *
j=json.load(open('n2.txt'));e=j['evidence'][0]['json'];F=[(f['tick'],[tuple(p) for p in f['points']]) for f in e['frames']]
S=[set(p) for _,p in F];sol=set()
(t1,P1),(t2,P2)=F[1],F[-1]
for x0 in set(F[0][1]):
  for p in P1:
    for q in P2:
      r=[]
      for o in(0,1):
        # v*t+a*t(t-1)/2
        A,B=t1,t1*(t1-1)//2;C,D=t2,t2*(t2-1)//2;d=A*D-B*C
        u,w=p[o]-x0[o],q[o]-x0[o];v,a=u*D-B*w,A*w-C*u
        if v%d or a%d:break
        r.append((v//d,a//d))
      else:
        (vx,ax),(vy,ay)=r
        pts=[(x0[0]+vx*t+ax*t*(t-1)//2,x0[1]+vy*t+ay*t*(t-1)//2) for t,_ in F]
        if all(z in s for z,s in zip(pts,S)): sol.add((x0+(vx,vy,ax,ay),tuple(pts)))
print(len(sol))
for s,p in sol:
    a=','.join(map(str,s))+'|'+';'.join(f'{x},{y}' for x,y in p);print(a);t=unlock(3,a)
    if t: open('a2','w').write(a);show(t,6000)

# ======================= page3.py =======================
from lib import *
import itertools
from collections import Counter
e=json.load(open('n3.txt'))['evidence'][0]['json'];G=e['global'];out=[]
for s in sorted(e['scans'],key=lambda s:s['id']):
    c=Counter()
    for p in itertools.permutations(range(3)):
        for g in itertools.product((1,-1),repeat=3):
            for q in s['points']:
                r=[g[i]*q[p[i]] for i in range(3)]
                for w in G:c[p+g+tuple(w[i]-r[i] for i in range(3))]+=1
    print(c.most_common(2));out.append(s['id']+':'+','.join(map(str,c.most_common(1)[0][0])))
a=';'.join(out);print(a);t=unlock(4,a)
if t: open('a3','w').write(a);show(t,8000)

# ======================= page4.py =======================
from lib import *
import itertools
from collections import defaultdict
e=json.load(open('n4.txt'))['evidence'][0]['json'];best=[]
for k in range(2,6):
  for p in((0,1),(1,0)):
    for g in itertools.product((1,-1),repeat=2):
      c=defaultdict(list)
      for b in e['base']:
        r=[g[i]*b[1+p[i]]*k for i in(0,1)]
        for w in e['plate']:c[w[0]-r[0],w[1]-r[1]].append(b[0])
      m=max(c.items(),key=lambda z:len(z[1]));best.append((len(m[1]),k,p,g,m))
best.sort(key=lambda z:-z[0]);print([b[:4] for b in best[:3]])
a=','.join(sorted(best[0][4][1]));t=unlock(5,a)
if t: open('a4','w').write(a);show(t,12000)

# ======================= page5.py =======================
from lib import *
from collections import defaultdict,Counter
e=json.load(open('n5.txt'))['evidence'][0]['json'];M=10007;f={}
for d in sorted({c[0] for c in e['calibration']}):
    c=Counter((s,(l-s*g)%M) for D,g,l in e['calibration'] if D==d for s in range(2,8));print(d,c.most_common(2));f[d]=c.most_common(1)[0][0]
ev=defaultdict(list)
for d,i,l in e['logs']:
    s,b=f[d];ev[i].append((l-b)*pow(s,-1,M)%M)
tm={}
for i,v in ev.items():
    c=Counter(v).most_common();print(i,c)
    if c[0][1]>1 and 1000<=c[0][0]<=4000: tm[i]=c[0][0]
a=','.join(sorted(tm,key=tm.get));t=unlock(6,a);print(a)
if t: open('a5','w').write(a);show(t,12000)

# ======================= page6.py =======================
from lib import *
from collections import defaultdict
e=json.load(open('n6.txt'))['evidence'][0]['json'];N=e['nodes'];ix={n:i for i,n in enumerate(N)}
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
c,t,p,ve=F[0];a='>'.join(N[i] for i in p)+f'|{ve}|{c}|{t}';print(a);T=unlock(7,a)
if T: open('a6','w').write(a);show(T,16000)

# ======================= page7.py =======================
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

# ======================= page8.py =======================
from lib import *
from collections import Counter
E=json.load(open('n8.txt'))['evidence'];L=E[0]['json']['records'];R=E[1]['json'];T=[]
for j in range(5):
    c=Counter((i,s,r[j]-s*l[i]) for l,r in R['calibration'] for i in range(5) for s in(1,-1));print(c.most_common(2));T.append(c.most_common(1)[0][0])
o=[]
for l in sorted(L,key=lambda x:x['id']):
    m=[r['id'] for r in R['records'] if sum(s*l['signature'][i]+b==r['signature'][j] for j,(i,s,b) in enumerate(T))>=4]
    assert len(m)==1,m;o.append(l['id']+':'+m[0])
a=','.join(o);t=unlock(9,a);print(a)
if t: open('a8','w').write(a);show(t,16000)

# ======================= page9.py =======================
from lib import *
import subprocess
e=json.load(open('n9.txt'))['evidence'][0]['json'];f=lambda m:' '.join(str(-1 if x is None else x) for r in m for x in r)
S=e['sites'];assert all(e['distance'][i][j]==abs(S[i][0]-S[j][0])+abs(S[i][1]-S[j][1]) for i in range(11) for j in range(11))
open('q.cpp','w').write('''#include<cstdio>
#include<initializer_list>
int D[11][11],P[11][11],I[11][11],s[11],b[11],best=1<<30,cnt;
void r(int k,int u,int c){if(c>best)return;if(k==11){if(c<best){best=c;cnt=0;}cnt++;for(int i=0;i<11;i++)b[i]=s[i];return;}
for(int j=0;j<11;j++)if(!(u>>j&1)&&P[k][j]>=0){int d=c+P[k][j];for(int i=0;i<k;i++)d+=I[i][k]*D[s[i]][j];s[k]=j;r(k+1,u|1<<j,d);}}
int main(){for(auto M:{D,P,I})for(int i=0;i<121;i++)scanf("%d",&M[i/11][i%11]);r(0,0,0);for(int i=0;i<11;i++)printf("%d%c",b[i],i<10?',':'|');printf("%d %d",best,cnt);}''')
subprocess.run('g++ -O3 q.cpp -o q',shell=True,check=True)
a,c=subprocess.run('./q',input=' '.join(f(e[k]) for k in('distance','placement','interaction')),text=True,capture_output=True).stdout.split();print(a,c)
t=unlock(10,a)
if t: open('a9','w').write(a);show(t,16000)

# ======================= page10.py =======================
from lib import *
import itertools
e=json.load(open('n10.txt'))['evidence'][0]['json'];w=e['weights'];n=len(w);bad={tuple(x) for x in e['incompatibilities']}
def rec(rem,k):
    if not rem: return ()
    if k==0 or sum(w[i] for i in rem)>k*e['capacity']: return None
    f,rest=rem[0],rem[1:];C=[]
    for r in range(len(rest)+1):
        for c in itertools.combinations(rest,r):
            s=(f,)+c
            if sum(w[i] for i in s)<=e['capacity'] and not any(p in bad for p in itertools.combinations(s,2)):C.append(s)
        if r>5:break
    for s in sorted(C):
        x=rec(tuple(i for i in rem if i not in s),k-1)
        if x is not None:return (s,)+x
for k in range(1,16):
    x=rec(tuple(range(n)),k)
    if x: break
a=f'{len(x)}|'+';'.join(','.join(map(str,s)) for s in x);print(a);t=unlock(11,a)
if t: open('a10','w').write(a);show(t,16000)

# ======================= page11.py =======================
from lib import *
import itertools
e=json.load(open('n11.txt'))['evidence'][0]['json'];Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in e['quotas']];b=[]
for c in itertools.combinations(range(1,22),10):
    m=1|sum(1<<v for v in c)
    if all((m&q).bit_count()==k for q,k in Q): b.append((sum(w for u,v,w in e['edges'] if (m>>u^m>>v)&1),(0,)+c))
b.sort();print(b[:3]);a=f'{b[0][0]}|'+','.join(map(str,b[0][1]));t=unlock(12,a)
if t: open('a11','w').write(a);show(t,24000)

# ======================= page12.py =======================
from lib import *
e=json.load(open('n12.txt'))['evidence'][0]['json'];n=e['vertices'];C=e['diagonal_cost']
d={(i,i+1):(0,()) for i in range(n-1)}
for L in range(2,n):
    for i in range(n-L):
        j=i+L;b=None
        for k in range(i+1,j):
            x,y=d[i,k],d[k,j]
            if b is None or x[0]+y[0]<=b[0]:
                z=(x[0]+y[0],tuple(sorted(x[1]+y[1])));b=z if b is None else min(b,z)
        if L<n-1:b=(b[0]+C[i][j],tuple(sorted(b[1]+((i,j),))))
        d[i,j]=b
c,s=d[0,n-1];assert len(s)==n-3
a=f'{c}|'+','.join(f'{i}-{j}' for i,j in s);print(a);t=unlock(13,a)
if t: open('a12','w').write(a);show(t,24000)

# ======================= page13.py =======================
from lib import *
e=json.load(open('n13.txt'))['evidence'][0]['json'];A,B,S,D,I=[e[k] for k in('first','second','substitution','deletion','insertion')]
n,m=len(A),len(B);f={(n,m):(0,'')}
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        c=[]
        if i<n:x=f[i+1,j];c.append((x[0]+D[A[i]],'D'+x[1]))
        if j<m:x=f[i,j+1];c.append((x[0]+I[B[j]],'I'+x[1]))
        if i<n and j<m:x=f[i+1,j+1];c.append((x[0]+S[A[i]][B[j]],'M'+x[1]))
        if c:f[i,j]=min(c)
a='%d|%s'%f[0,0];print(a);t=unlock(14,a)
if t: open('a13','w').write(a);show(t,24000)

# ======================= page14.py =======================
from lib import *
e=json.load(open('n14.txt'))['evidence'][0]['json'];I=e['items'];B=e['budgets'];n=len(I)
suf=[sum(x['value'] for x in I[i:]) for i in range(n+1)];best=(1,())
def r(i,b,v,s):
    global best
    if -v-suf[i]>best[0]:return
    if i==n: best=min(best,(-v,s));return
    c=I[i]['costs']
    if all(x<=y for x,y in zip(c,b)): r(i+1,[y-x for x,y in zip(c,b)],v+I[i]['value'],s+(I[i]['id'],))
    r(i+1,b,v,s)
r(0,B,0,())
a=f'{-best[0]}|'+','.join(best[1]);print(a);t=unlock(15,a)
if t: open('a14','w').write(a);show(t,24000)

# ======================= page15.py =======================
from lib import *
e=json.load(open('n15.txt'))['evidence'][0]['json'];P=e['pieces'];W=9
free={(x,y) for x in range(W) for y in range(W)}-{tuple(h) for h in e['holes']}
print(len(free),sum(map(len,P.values())))
anc={k:tuple(v) for k,v in e['anchors'].items()};pl={}
for k,c in P.items():
    s=set()
    for t in range(8):
        q=[(x,y) for x,y in c]
        if t&4:q=[(-x,y) for x,y in q]
        for _ in range(t&3):q=[(y,-x) for x,y in q]
        for (u,v) in q:
            f=frozenset((x-u+anc[k][0],y-v+anc[k][1]) for x,y in q)
            if f<=free and not any(anc[o] in f for o in anc if o!=k): s.add(f)
    pl[k]=s
sols=[]
def r(rem,left,got):
    if not left:sols.append(dict(got));return
    k=min(left,key=lambda k:sum(f<=rem for f in pl[k]))
    for f in pl[k]:
        if f<=rem:got[k]=f;r(rem-f,left-{k},got);del got[k]
r(frozenset(free),frozenset(P),{});print(len(sols))
for s in sols:
  for K in((lambda c:(c[1],c[0])),(lambda c:c)):
    a='|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(s[k],key=K)) for k in sorted(s));t=unlock(16,a)
    if t: open('a15','w').write(a);print(a);show(t,24000);raise SystemExit

# ======================= page16.py =======================
from lib import *
import itertools
from math import isqrt
from collections import Counter,defaultdict
e=json.load(open('n16.txt'))['evidence'][0]['json'];F={};false=[]
for fr in range(4):
    C=[c for c in e['calibration'] if c[1]==fr];c=Counter()
    for t in itertools.combinations(C,3):
        (x1,y1),(x2,y2),(x3,y3)=[q[2:4] for q in t]
        a,b,p,q=x2-x1,y2-y1,x3-x1,y3-y1;d=a*q-b*p
        if not d:continue
        m=[]
        for k in(4,5):
            u,v=t[1][k]-t[0][k],t[2][k]-t[0][k];A,B=u*q-b*v,a*v-u*p
            if A%d or B%d:break
            A//=d;B//=d;m.append((A,B,t[0][k]-A*x1-B*y1))
        else:c[tuple(m)]+=1
    f=lambda m,x,y:tuple(r[0]*x+r[1]*y+r[2] for r in m)
    m=c.most_common(1)[0][0];F[fr]=m;bad=[q[0] for q in C if f(m,*q[2:4])!=tuple(q[4:])];false+=bad;print(m,c.most_common(2),len(bad))
H=defaultdict(set)
for i,fr,x,y,d in e['ranges']:
    X,Y=f(F[fr],x,y);R=isqrt(d)
    for dx in range(-R,R+1):
        s=d-dx*dx;r=isqrt(s)
        if r*r==s:H[X+dx,Y+r].add(i);H[X+dx,Y-r].add(i)
top=sorted(H.items(),key=lambda z:-len(z[1]))[:4];print([(k,len(v)) for k,v in top])
(x,y),g=top[0]
a=f'{x},{y}|'+','.join(sorted(false))+'|'+','.join(sorted(r[0] for r in e['ranges'] if r[0] not in g));print(a);t=unlock(17,a)
if t: open('a16','w').write(a);show(t,24000)

# ======================= page17.py =======================
from lib import *
from collections import defaultdict
R=json.load(open('n17.txt'))['evidence'][0]['json']['rays'];H=defaultdict(set)
for i,p,d in R:
    for t in range(1,3000):H[tuple(a+t*b for a,b in zip(p,d))].add(i)
top=sorted(H.items(),key=lambda z:-len(z[1]))[:3];print([(k,len(v)) for k,v in top])
P,g=top[0];a=','.join(map(str,P))+'|'+','.join(sorted(r[0] for r in R if r[0] not in g));print(a);t=unlock(18,a)
if t: open('a17','w').write(a);show(t,24000)

# ======================= page18.py =======================
from lib import *
e=json.load(open('n18.txt'))['evidence'][0]['json'];B,M,O=e['base'],e['moves'],e['observations'];n=len(B);r=[]
D=[(0,-1),(1,0),(0,1),(-1,0)]
for s in(1,-1):
  for k in range(4):
    for x0 in range(n):
      for y0 in range(n):
        x,y=x0,y0;bad=B[y][x]!=O[0]
        for m,o in zip(M,O[1:]):
            d=D[(s*m+k)%4];x+=d[0];y+=d[1]
            if not(0<=x<n and 0<=y<n):break
            bad+=B[y][x]!=o
        else:r.append((bad,x0,y0,x,y,s,k))
r.sort();print(r[:3]);_,p,q,x,y,*_=r[0]
for a in(f'{p},{q}|{x},{y}',f'{q},{p}|{y},{x}'):
    t=unlock(19,a)
    if t: open('a18','w').write(a);print(a);show(t,24000);break

# ======================= page19.py =======================
from lib import *
e=json.load(open('n19.txt'))['evidence'][0]['json'];A,L=e['aliases'],e['locations']
c=[{i for i,(_,l) in enumerate(L) if sum(x!=y for x,y in zip(s,l))==11} for _,s in A];print(c)
def r(asg):
    left=[i for i in range(len(A)) if i not in asg]
    if not left: yield dict(asg);return
    i=min(left,key=lambda i:len(c[i]-set(asg.values())))
    for l in c[i]-set(asg.values()): yield from r({**asg,i:l})
for s in r({}):
    a=','.join(L[s[i]][0] for i in range(len(A)));t=unlock(20,a);print(a)
    if t: open('a19','w').write(a);print(t);break
