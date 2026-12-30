# 03_Last_Light_Dispatch: all solve scripts concatenated in run order (reference copy).
# The runnable split versions are in scripts/ (see scripts/run_all.sh).


# ======================= el.py =======================
import json,struct,hashlib,zlib
def recs():
    import pickle
    A=pickle.load(open('./a.pkl','rb'));return [A[(b'LDA3',k)] for k in range(1,56)]
def unlock(n,prev):
    c=recs()[n-1]
    for p in ([prev] if isinstance(prev,(str,bytes)) else ['\n'.join(prev)]):
        if isinstance(p,str):p=p.encode()
        k=hashlib.shake_256(b'LL'+struct.pack('>I',n)+p).digest(len(c))
        try:t=zlib.decompress(bytes(x^y for x,y in zip(c,k)))
        except zlib.error:return None
        open(f'./r{n}.bin','wb').write(t);return t
def parts(t):
    if t[:4]!=b'LNP3':return None
    i=4;o=[]
    while i+4<=len(t):
        n=struct.unpack('<I',t[i:i+4])[0];o.append(t[i+4:i+4+n]);i+=4+n
    return o
def load(n): return [json.loads(p) for p in parts(open(f'./r{n}.bin','rb').read())]
def sk(x,d=0,L=700):
    if isinstance(x,dict):
        for k,v in x.items():
            s=json.dumps(v)
            if len(s)<L or (isinstance(v,dict) and len(v)>40 and not print(" "*d+k,":",s[:1500])):print(" "*d+k,':',s)
            else:print(' '*d+k,':',type(v).__name__,len(v));sk(v,d+2,L)
    elif isinstance(x,list):
        for v in x[:3]:
            s=json.dumps(v)
            if len(s)<L:print(' '*d+'-',s)
            else:print(' '*d+'-',type(v).__name__,len(v));sk(v,d+2,L)
        if len(x)>3:print(' '*d+f'... {len(x)}')
    else:print(' '*d+str(x)[:4000]+('...%d'%len(x) if len(str(x))>4000 else ''))
def show(n,L=700):
    t=open(f'./r{n}.bin','rb').read();p=parts(t)
    if p is None:print(t[:3000]);return
    print('RECORD',n,len(p),'parts',[len(x) for x in p])
    for j,x in enumerate(p):
        print('=== part',j);sk(json.loads(x),0,L)

# ======================= fin.py =======================
import json
from el import unlock,show
def fin(n,a1,a2):
    json.dump([a1,a2],open(f'./a{n}.json','w'))
    ok=unlock(n+1,[a1,a2]) is not None;print('UNLOCK',n+1,ok)
    if ok:show(n+1)

# ======================= la.py =======================
def solve(M,b,p):
    """one solution + nullspace of Mx=b mod p"""
    A=[[v%p for v in r]+[c%p] for r,c in zip(M,b)];n=len(M[0]);pv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(A)) if A[i][c]),None)
        if k is None:continue
        A[r],A[k]=A[k],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        pv.append(c);r+=1
        if r==len(A):break
    if any(A[i][n] for i in range(r,len(A))):return None,None
    x=[0]*n
    for i,c in enumerate(pv):x[c]=A[i][n]
    N=[]
    for f in range(n):
        if f in pv:continue
        v=[0]*n;v[f]=1
        for i,c in enumerate(pv):v[c]=-A[i][f]%p
        N.append(v)
    return x,N
def ev(P,x,p):
    r=0
    for c in reversed(P):r=(r*x+c)%p
    return r
def trim(a):
    a=a[:]
    while a and a[-1]==0:a.pop()
    return a
def divmodp(a,b,p):
    a=trim(a);b=trim(b);q=[0]*max(1,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        f=a[-1]*iv%p;s=len(a)-len(b);q[s]=f
        for i,c in enumerate(b):a[i+s]=(a[i+s]-f*c)%p
        a=trim(a)
    return q,a
def gcd(a,b,p):
    a,b=trim(a),trim(b)
    while b:a,b=b,divmodp(a,b,p)[1]
    iv=pow(a[-1],-1,p);return [c*iv%p for c in a]
def bw(P,k,E,p):
    """k coeffs, up to E errors -> poly"""
    M=[[pow(x,i,p) for i in range(k+E)]+[-y*pow(x,i,p) for i in range(E)] for x,y in P]
    s,N=solve(M,[y*pow(x,E,p) for x,y in P],p)
    if s is None:return None
    q,r=divmodp(s[:k+E],s[k+E:]+[1],p)
    return None if r else (q+[0]*k)[:k]
def mul(a,b,p):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):r[i+j]=(r[i+j]+x*y)%p
    return r
def sqrtp(a,p):
    a%=p
    if p<200000:return next((r for r in range(p//2+1) if r*r%p==a),None)
def psqrt(d,p):
    d=trim(d);n=(len(d)-1)//2;r=[0]*(n+1);r[n]=sqrtp(d[-1],p)
    if len(d)%2==0 or r[n] is None:return None
    iv=pow(2*r[n],-1,p)
    for i in range(n-1,-1,-1):
        s=sum(r[j]*r[n+i-j] for j in range(i+1,n) if 0<=n+i-j<=n)
        r[i]=(d[n+i]-s)*iv%p
    return r if mul(r,r,p)==d else None

# ======================= tele.py =======================
import itertools,zlib
def tele(e):
    T=e['transmitted_bits'];n=len(T);L0=e['partial_lengths'];miss=sorted(k for k,v in L0.items() if v is None)
    nl=e.get('lanes',4);idx=[i for l in range(nl) for i in range(l,n,nl)]
    def bursts(w):return [(s,k) for k in e['burst_lengths'] for s in range(w[0],w[1]-k+1)]
    sol=set()
    for pr in set(itertools.permutations(e['erased_length_multiset'])):
        L={**L0,**dict(zip(miss,pr))};code={};v=0;pl=0
        for l,ch in sorted((l,ch) for ch,l in L.items()):
            v<<=l-pl;pl=l;code[format(v,f'0{l}b')]=ch;v+=1
        mx=max(L.values())
        for b1 in bursts(e['burst_windows'][0]):
            for b2 in bursts(e['burst_windows'][1]):
                t=list(T)
                for s,k in(b1,b2):
                    for i in range(s,s+k):t[i]='10'[int(t[i])]
                r=['']*n
                for i,b in zip(idx,t):r[i]=b
                o='';cur=''
                for b in r:
                    cur+=b
                    if cur in code:o+=code[cur];cur=''
                    elif len(cur)>mx:break
                if not cur and len(o)==e['plaintext_length'] and zlib.crc32(o.encode())==e['crc32']:
                    sol.add(f'{o}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|'+','.join(f'{m}:{q}' for m,q in zip(miss,pr)))
    return sol

# ======================= run.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
n=int(sys.argv[1]);A,B=load(n);fin(n,eval(sys.argv[2]),eval(sys.argv[3]))

# ======================= lib.py =======================
import struct
import itertools,zlib,json,hashlib
from la import *
def cargo(e):
    w=e['weights'];n=len(w);bad={tuple(x) for x in e['incompatibilities']}
    def rec(rem,k):
        if not rem: return ()
        if k==0 or sum(w[i] for i in rem)>k*e['capacity']: return None
        f,rest=rem[0],rem[1:];C=[]
        for r in range(len(rest)+1):
            for c in itertools.combinations(rest,r):
                s=(f,)+c
                if sum(w[i] for i in s)<=e['capacity'] and not any(p in bad for p in itertools.combinations(s,2)):C.append(s)
            if r>6:break
        for s in sorted(C):
            x=rec(tuple(i for i in rem if i not in s),k-1)
            if x is not None:return (s,)+x
    for k in range(1,len(w)+1):
        x=rec(tuple(range(n)),k)
        if x: return f'{len(x)}|'+';'.join(','.join(map(str,s)) for s in x)
def parity(e):
    K={int(k):v for k,v in e['known'].items()};N=e['width']**2
    M=[[1 if i==k else 0 for i in range(N)] for k in K];y=list(K.values())
    for q in e['parities']:
        s=set(q['cells']);M.append([int(i in s) for i in range(N)]);y.append(q['parity'])
    x,ns=solve(M,y,2);a=''.join(map(str,x));assert not ns and zlib.crc32(a.encode())==e['checksum'];return a
from collections import Counter,defaultdict
from math import prod
def aff(T,p):
    k=Counter()
    for (x,y),(u,v) in itertools.combinations(T,2):
        if (x-u)%p:
            g=(y-v)*pow(x-u,-1,p)%p;k[g,(y-g*x)%p]+=1
    return k.most_common(1)[0]
def residue(c,cal):
    R=[];cp={r['channel']:r['captured'] for r in c['records']}
    for ch in cal['channels']:
        p=ch['modulus'];(g,b),n=aff(ch['test_vectors'],p)
        R.append((ch['channel'],p,(cp[ch['channel']]-b)*pow(g,-1,p)%p))
    X=set()
    for bad in itertools.combinations(range(len(R)),c['faults']):
        K=[r for i,r in enumerate(R) if i not in bad];M=prod(r[1] for r in K)
        x=sum(r[2]*(M//r[1])*pow(M//r[1],-1,r[1]) for r in K)%M
        if x<1<<c['bit_limit']:X.add((x,tuple(R[i][0] for i in bad)))
    (x,bd),=X;assert hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==c['sha256'];return f'{x}|'+','.join(sorted(bd))
def gates(G):
    S={}
    for g in G['gates']:
        o=g['observations'];r=sorted((sum(((t-a)%p<s)!=bool(b) for t,b in o),p,a,s) for p in range(G['period_range'][0],G['period_range'][1]+1) for a in range(p) for s in range(1,p))
        assert r[0][0]<=g['faults'] and r[1][0]>r[0][0];S[g['gate']]=r[0][1:]
    return S
def route(e,gate=None):
    N=e['nodes'];ix={n:i for i,n in enumerate(N)}
    c1,c2=[ix[c] for c in e['checkpoints']];L=len(N)-1
    out=defaultdict(list)
    for x in e['edges']:
        i,o,d,toll,dur,en,ri,col=x[:8]
        per,ph,op=gate[x[8]] if gate else x[8:11]
        o,d=ix[o],ix[d]; assert o<d
        if any(o<c<d for c in(c1,c2)): continue
        out[o].append((i,d,toll,dur,en,ri,col,per,ph,op))
    INF=10**9;h=[[INF]*3 for _ in N];h[L]=[0,0,0]
    for n in range(L-1,-1,-1):
        for i,d,toll,dur,en,ri,*_ in out[n]:
            for k,v in enumerate((dur,en,ri)): h[n][k]=min(h[n][k],h[d][k]+v)
    cols={r[6] for v in out.values() for r in v};full=sum(1<<c for c in cols)
    st=[defaultdict(list) for _ in N];st[0][(None,0,0)]=[(0,0,0,0,(0,),'')]
    def pareto(l):
        l.sort();k=[]
        for x in l:
            if not any(all(a<=b for a,b in zip(y,x)) for y in k): k.append(x)
        return k
    for n in range(L):
        for (lc,m,v),l in st[n].items():
            if n==c1: v=1
            for c,t,en,ri,p,ve in pareto(l):
                for i,d,toll,dur,ee,rr,col,per,ph,op in out[n]:
                    s=t
                    while (s-ph)%per>=op:s+=1
                    t2,e2,r2=s+dur,en+ee,ri+rr
                    if t2+h[d][0]>e['deadline'] or e2+h[d][1]>e['energy'] or r2+h[d][2]>e['risk']:continue
                    f=e['change_fee'] if lc not in(None,col) else 0
                    st[d][(col,m|1<<col,v)].append((c+toll+f,t2,e2,r2,p+(d,),ve))
                    if v==1 and col==e['permit_color']: st[d][(col,m|1<<col,2)].append((c+max(0,toll-e['permit_discount'])+f,t2,e2,r2,p+(d,),i))
        st[n]=None
    F=sorted((c,t,p,ve) for (lc,m,v),l in st[L].items() if v==2 and m==full for c,t,_,_,p,ve in l)
    c,t,p,ve=F[0];return '>'.join(N[i] for i in p)+f'|{ve}|{c}|{t}'
def timetable(G,net):
    S=gates(G);return ';'.join(f'{k}:{p},{q},{r}' for k,(p,q,r) in sorted(S.items()))+'|'+route(net,S)
import base64,sys
def mural(O):
    import numpy as np
    sys.setrecursionlimit(10000)
    card=next(o['json'] for o in O if 'json' in o);T={}
    for o in O:
        if 'base64' in o:
            b=base64.b64decode(o['base64']);a=np.frombuffer(b[-1728:],np.uint8).reshape(24,24,3).astype(int);T[o['name'].split('/')[-1][:-4]]=a
    ids=list(T);S=card['size'];th=card['threshold']
    def edges(a): return [a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
    Ot=[(t,k,edges(np.rot90(T[t],-k))) for t in ids for k in range(4)]
    dark=[[bool((x<=6).all()) for x in o[2]] for o in Ot]
    E=np.array([o[2] for o in Ot]);R=E[:,:,::-1]
    H=np.array([[abs(E[i,1]-R[k,3]).sum() for k in range(len(Ot))] for i in range(len(Ot))])<=th
    V=np.array([[abs(E[i,2]-R[k,0]).sum() for k in range(len(Ot))] for i in range(len(Ot))])<=th
    sols=[];g=[]
    def rec():
        p=len(g)
        if p==S*S: sols.append(list(g));return
        r,c=divmod(p,S);want=[r==0,c==S-1,r==S-1,c==0]
        used={Ot[i][0] for i in g}
        for i,o in enumerate(Ot):
            if o[0] in used or dark[i]!=want: continue
            if p==0 and o[0]!=card['anchor']:continue
            if c and not H[g[-1],i]:continue
            if r and not V[g[p-S],i]:continue
            g.append(i);rec();g.pop()
    rec();assert len(sols)==1,len(sols)
    return ','.join(f'{Ot[i][0]}:{Ot[i][1]}' for i in sols[0])
import subprocess
def qap(e):
    n=len(e['sites']);f=lambda m:' '.join(str(-1 if x is None else x) for r in m for x in r)
    open('/tmp/q.cpp','w').write(f'''#include<cstdio>
#define N {n}
int D[N][N],P[N][N],I[N][N],s[N],b[N],best=1<<30,cnt;
void r(int k,int u,int c){{if(c>best)return;if(k==N){{if(c<best){{best=c;cnt=0;}}cnt++;for(int i=0;i<N;i++)b[i]=s[i];return;}}
for(int j=0;j<N;j++)if(!(u>>j&1)&&P[k][j]>=0){{int d=c+P[k][j];for(int i=0;i<k;i++)d+=I[i][k]*D[s[i]][j];s[k]=j;r(k+1,u|1<<j,d);}}}}
int main(){{int (*M[3])[N]={{D,P,I}};for(int m=0;m<3;m++)for(int i=0;i<N*N;i++)if(scanf("%d",&M[m][i/N][i%N])!=1)return 1;r(0,0,0);for(int i=0;i<N;i++)printf("%d%c",b[i],i<N-1?',':'|');printf("%d %d",best,cnt);}}''')
    subprocess.run('g++ -O3 /tmp/q.cpp -o /tmp/q',shell=True,check=True)
    a,c=subprocess.run('/tmp/q',input=' '.join(f(e[k]) for k in('distance','placement','interaction')),text=True,capture_output=True).stdout.split();assert c=='1';return a
def circ(e):
    p=e['p'];n=len(e['target'][0]);K=Counter()
    C=lambda v:[[v[(i-j)%n] for j in range(n)] for i in range(n)]
    for x,y in e['probes']:
        s,N=solve(C(x),y,p)
        if s and not N:K[tuple(s)]+=1
    k=K.most_common(1)[0][0];o=[]
    for t in e['target']:o+=solve(C(k),t,p)[0]
    a=bytes(o).rstrip(b'\0');assert hashlib.sha256(a).hexdigest()==e['answer_sha256'];return a.decode()
def foundry(e):
    P=e['pieces'];W,H=e['width'],e['height']
    free={(x,y) for x in range(W) for y in range(H)}-{tuple(h) for h in e['holes']}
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
        if not left:
            if not rem:sols.append(dict(got))
            return
        k=min(left,key=lambda k:sum(f<=rem for f in pl[k]))
        for f in pl[k]:
            if f<=rem:got[k]=f;r(rem-f,left-{k},got);del got[k]
    r(frozenset(free),frozenset(P),{});assert len(sols)==1
    s=sols[0]
    return '|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(s[k],key=lambda c:(c[1],c[0]))) for k in sorted(s))
def shares(e):
    p=e['p'];D={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    P=[(D[a,b],y) for a,b,y in e['shares'] if (a,b) in D]
    q=bw(P,12,9,p);a=','.join(map(str,q));assert hashlib.sha256(a.encode()).hexdigest()==e['answer_sha256'];return a
import random
def recur(e):
    p=e['modulus'];K=e['order'];T=e['traces'];random.seed(1)
    def go(c,s,n):
        s=list(s)
        for _ in range(n):s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
        return s[K:]
    while True:
        t=random.sample(T,K);c,N=solve([x[:K][::-1] for x in t],[x[K] for x in t],p)
        if N or c is None:continue
        if all(sum(a!=b for a,b in zip(go(c,x[:K],len(x)-K),x[K:]))==1 for x in T):break
    J=lambda v:','.join(map(str,v));return J(c)+'|'+J(go(c,e['terminal_seed'],e['forecast_count']))
def twin(W,d,E,p,deg_from_rows=None):
    """W list of (x,u,v); returns lexsorted f1,f2, bad x"""
    S=bw([(x,(u+v)%p) for x,u,v in W],d+1,E,p)
    gd=[(x,u,v) for x,u,v in W if (u+v)%p==ev(S,x,p)]
    Q,_=solve([[pow(x,i,p) for i in range(2*d+1)] for x,u,v in gd],[u*v%p for x,u,v in gd],p)
    r=psqrt([(a-4*z)%p for a,z in zip(mul(S,S,p),Q)],p);r=(r+[0]*(d+1))[:d+1];h=pow(2,-1,p)
    f=sorted([[(a+z)*h%p for a,z in zip(S,r)],[(a-z)*h%p for a,z in zip(S,r)]])
    bad=sorted(x for x,u,v in W if sorted((u,v))!=sorted(ev(k,x,p) for k in f))
    assert len(bad)==E;return f,bad
def choirs(e):
    p=e['modulus'];W=[(r['x'],*r['unordered_pair']) for r in e['rows'] if r.get('unordered_pair')]
    f,bad=twin(W,e['degree_each'],e['bad_pairs'],p);J=lambda v:','.join(map(str,v));return f'{J(f[0])}|{J(f[1])}|{J(bad)}'
def rational(e):
    p=e['prime'];R=e['rows'];f=e['faults'];a,b=e['numerator_degree']+f,e['denominator_degree']+f
    M=[[pow(x,i,p) for i in range(a+1)]+[-y*pow(x,i,p) for i in range(b)] for x,y in R]
    s,N=solve(M,[y*pow(x,b,p) for x,y in R],p);P,Q=s[:a+1],s[a+1:]+[1];g=gcd(P,Q,p)
    P=divmodp(P,g,p)[0];Q=divmodp(Q,g,p)[0];bad=sorted(x for x,y in R if (ev(P,x,p)-y*ev(Q,x,p))%p)
    assert len(bad)==f and len(P)==e['numerator_degree']+1
    return ','.join(map(str,P))+'|'+','.join(map(str,Q))+'|'+','.join(map(str,bad))
def stable(e):
    L,R,C=e['left_preferences'],e['right_preferences'],e['costs'];n=len(L)
    rl=[[L[i].index(j) for j in range(n)] for i in range(n)];rr=[[R[j].index(i) for i in range(n)] for j in range(n)];best=None
    for pm in itertools.permutations(range(n)):
        inv=[0]*n
        for i,j in enumerate(pm):inv[j]=i
        if any(rl[i][j]<rl[i][pm[i]] and rr[j][i]<rr[j][inv[j]] for i in range(n) for j in range(n)):continue
        c=sum(C[i][pm[i]] for i in range(n))
        if best is None or (c,pm)<best:best=(c,pm)
    return f'{best[0]}|'+','.join(map(str,best[1]))
VMN=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def vstep(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]+b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]+r[b])&255
    elif n=='MUL':r[a]=(r[a]*(b|1))&255
    elif n=='XORMIX':r[a]^=r[b]
def vinv(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]-b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]>>k)|(r[a]<<(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]-r[b])&255
    elif n=='MUL':r[a]=(r[a]*pow(b|1,-1,256))&255
    elif n=='XORMIX':r[a]^=r[b]
def vm(TB,R,prog,term):
    """TB:[(before list, instrs, exported list)] -> (initial hex, perm, mapping)"""
    ops=sorted({i[0] for t in TB for i in t[1]})
    for pm in itertools.permutations(VMN):
        m=dict(zip(ops,pm))
        if any(m[i[0]] in('SWAP','MIX','XORMIX') and (i[2]>=R or i[1]==i[2]) for t in TB for i in t[1]):continue
        cand=[set(range(R)) for _ in range(R)];ok=True
        for b0,ins,ex in sorted(TB,key=lambda t:len(t[1])):
            r=b0[:]
            for o,a,b in ins:vstep(r,m[o],a,b)
            for j in range(R):
                cand[j]={k for k in cand[j] if r[k]==ex[j]}
                if not cand[j]:ok=False;break
            if not ok:break
        if ok and all(len(x)==1 for x in cand):
            perm=[next(iter(x)) for x in cand];r=[0]*R
            for j,k in enumerate(perm):r[k]=term[j]
            for o,a,b in reversed(prog):vinv(r,m[o],a,b)
            return bytes(r).hex(),perm,m,ops
def scarred(e):
    al=e['alphabet'];n=e['original_length']
    def anc(c):
        b=[]
        if len(c)==n-1:b=[c[:i]+a+c[i:] for i in range(n) for a in al]
        elif len(c)==n+1:b=[c[:i]+c[i+1:] for i in range(n+1)]
        s=set()
        for w in set(b):
            for i in range(n):
                for a in al:s.add(w[:i]+a+w[i+1:])
        return s
    def ed(a,b):
        p=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            q=[i]
            for j,y in enumerate(b,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
            p=q
        return p[-1]
    o={}
    for r in e['records']:
        cs=sorted(r['copies'],key=lambda c:-len(c));s=anc(cs[0])&anc(cs[1])
        h=[w for w in s if zlib.crc32(w.encode())==r['crc32'] and all(ed(w,c)<=2 for c in cs)];assert len(h)==1,h;o[r['index']]=h[0]
    return ''.join(o[i] for i in sorted(o))
def prism(A):
    c=A['observations'][0]['json'];cap=A['observations'][1]['json'];p=c['modulus'];al=cap['alphabet']
    pc=Counter()
    for l in c['channel_labels']:
        if sorted(l['canonical'])==sorted(l['exported']) and len(set(l['canonical']))==6:pc[tuple(l['canonical'].index(v) for v in l['exported'])]+=1
    perm=pc.most_common(1)[0][0];can=lambda o:[o[perm.index(i)] for i in range(6)]
    S=[(s['id'],s['stimulus'],can(s['exported'])) for s in c['samples']];random.seed(1)
    while True:
        t=random.sample(S,7);W=[solve([s[1]+[1] for s in t],[s[2][k] for s in t],p) for k in range(6)]
        if any(w[0] is None or w[1] for w in W):continue
        W=[w[0] for w in W];f=lambda x:[(sum(a*b for a,b in zip(w,x+[1])))%p for w in W]
        bad=[s[0] for s in S if f(s[1])!=s[2]]
        if len(bad)<=c['sample_faults']:break
    prev=cap['initial_feedback'];out=''
    for b in cap['blocks']:
        y=can(b);z,N=solve([w[:6] for w in W],[v-w[6] for v,w in zip(y,W)],p)
        out+=''.join(al[(u-v)%p] for u,v in zip(z,prev));prev=y
    assert zlib.crc32(out.encode())==cap['crc32'];return out+'|'+','.join(sorted(bad))
def congr(e):
    R=[]
    for t in e['tables']:
        p=t['p'];rows=t['rows'];random.seed(1)
        while True:
            s=random.sample(rows,5);x,N=solve([r[:5] for r in s],[r[5] for r in s],p)
            if x is None or N:continue
            if sum(sum(a*b for a,b in zip(r[:5],x))%p!=r[5]%p for r in rows)<=3:break
        R.append((p,x))
    M=prod(p for p,_ in R);out=[]
    for k in range(5):out.append(sum(x[k]*(M//p)*pow(M//p,-1,p) for p,x in R)%M)
    a=','.join(map(str,out));assert hashlib.sha256(a.encode()).hexdigest()==e['answer_sha256'];return a
def echo(B):
    T=B['observations'][0]['json'];R=B['observations'][1]['json'];S,I=T['states'],T['input_symbols'];tr=T['traces']
    o={}
    for t in tr:o[t['start'],t['inputs'][0]]=t['outputs'][0]
    v=defaultdict(Counter)
    for t in tr:
        if len(t['inputs'])==1:v[t['start'],t['inputs'][0]][t['end']]+=100
        else:
            for q in S:
                if o[q,t['inputs'][1]]==t['outputs'][1]:v[t['start'],t['inputs'][0]][q]+=1
    nx={x:v[x].most_common(1)[0][0] for x in o}
    q=R['initial'];m=''
    for w in R['encoded']:
        c=[i for i in I if o[q,i]==w];m+=c[0];q=nx[q,c[0]]
    assert q==R['terminal'] and zlib.crc32(m.encode())==R['crc32']
    tb='\n'.join(f'{s},{i},{o[s,i]},{nx[s,i]}' for s in S for i in I)
    return m+'|'+hashlib.sha256(tb.encode()).hexdigest()
def feedback(e,M=251):
    Pr=e['probes']
    for a in range(M):
        for P in range(5,11):
            k=[Counter() for _ in range(P)]
            for m,c in Pr:
                for i in range(1,len(c)):k[i%P][(c[i]-a*c[i-1]-m[i])%M]+=1
            if all(x.most_common(1)[0][1]>=sum(x.values())-1 for x in k):
                K=[x.most_common(1)[0][0] for x in k]
                iv=Counter((c[0]-m[0]-K[0])*pow(a,-1,M)%M for m,c in Pr).most_common(1)[0][0] if a else 0
                prev=iv;o=[]
                for i,c in enumerate(e['target']):o.append((c-K[i%P]-a*prev)%M);prev=c
                b=bytes(o)
                if hashlib.sha256(b).hexdigest()==e['answer_sha256']:return b.decode()
def mirrors(B):
    e=B['observations'][0]['json'];m=B['observations'][1]['json'];ps=[]
    for p in range(e['prime_interval'][0],e['prime_interval'][1]+1):
        if all(p%q for q in range(2,258)) and sum((a*b+z)%p==r for a,b,z,r in e['register_tests'])>=len(e['register_tests'])-e['register_faults']:ps.append(p)
    p,=ps;(g,b),n=aff(e['tag_calibration'],p);gi=pow(g,-1,p)
    W=[((r['tag']-b)*gi%p,*r['pair']) for r in m['rows']]
    f,bad=twin(W,m['degree'],m['corrupted_pairs'],p);J=lambda v:','.join(map(str,v))
    return f'{p},{g},{b}|{J(f[0])}|{J(f[1])}|{J(bad)}'
POP={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
def postfix(e):
    def run(ex,m):
        s=[]
        for t in ex:
            if isinstance(t,int):s.append(t)
            else:b=s.pop();a=s.pop();s.append(POP[m[t]](a,b))
        return s[0]
    best=None
    for pm in itertools.permutations(POP):
        m=dict(zip(e['operators'],pm));bad=sum(run(c['expression'],m)!=c['result'] for c in e['calibration'])
        if bad<=e['faults']:
            msg=bytes(run(x,m) for x in e['program'])
            if zlib.crc32(msg)==e['crc32']:return msg.decode()+'|'+','.join(f'{t}:{m[t]}' for t in sorted(m))
def trellis(B):
    g={o['name']:o['json'] for o in B['observations']};T=g['known-experiments.json']['training'];E=g['capture.json'];mk=[]
    par=lambda v:v.bit_count()&1;P=[]
    for t in T:
        h=0
        for i,b in enumerate(t['input']):
            x=h<<1|int(b);h=x&15;P.append((x,[int(q) for q in t['output'][3*i:3*i+3]]))
    for j in range(3):
        c=sorted((sum(par(x&m)^p!=q[j] for x,q in P),m,p) for m in range(1,32) for p in(0,1));mk.append(c[0][1:])
    out=[[par(x&m)^p for m,p in mk] for x in range(32)];enc=list(map(int,E['encoded']));n=len(enc)//3
    st={0:(0,None)}
    for i in range(n):
        r=enc[3*i:3*i+3];ns={}
        for h,(c,p) in st.items():
            for b in(0,1):
                if i>=n-E['tail_bits'] and b:continue
                x=h<<1|b;d=c+sum(u!=v for u,v in zip(out[x],r))
                if x&15 not in ns or d<ns[x&15][0]:ns[x&15]=(d,(b,p))
        st=ns
    d,p=st[0];bits=[]
    while p:bits.append(p[0]);p=p[1]
    bits=bits[::-1];m=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,E['payload_bytes']*8,8))
    assert zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big')
    return m[:-4].decode()+'|'+','.join(str(x[0]) for x in mk)+'|'+''.join(str(x[1]) for x in mk)
def sheared(B):
    cap=B['observations'][0]['json'];K=B['observations'][1]['json']
    def enc(n):
        c=[0]*8;c[3],c[5],c[6],c[7]=n>>3&1,n>>2&1,n>>1&1,n&1;c[1]=c[3]^c[5]^c[7];c[2]=c[3]^c[6]^c[7];c[4]=c[5]^c[6]^c[7];return c[1:]
    mp=[]
    for j in range(7):
        c=sorted((sum(enc(n)[k]^m!=o[j] for n,o in K['training']),k,m) for k in range(7) for m in(0,1));mp.append(c[0][1:])
    w=cap['word_count'];tag={t['tag']:t['actual_plane'] for t in K['plane_tags']};pl={tag[t]:cap['bits'][i*w:(i+1)*w] for i,t in enumerate(cap['planes'])}
    nb=[]
    for i in range(w):
        c=[0]*7
        for j,(k,m) in enumerate(mp):c[k]=int(pl[j][i])^m
        s=0
        for q in range(7):
            if c[q]:s^=q+1
        if s:c[s-1]^=1
        nb.append(c[2]*8+c[4]*4+c[5]*2+c[6])
    m=bytes(x<<4|y for x,y in zip(nb[::2],nb[1::2]));assert zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big')
    return m[:-4].decode()+'|'+','.join(str(x[0]) for x in mp)+'|'+''.join(str(x[1]) for x in mp)
def ghost_int(e):
    import numpy as np
    R=e['rows'];F=np.array([r['features'] for r in R],float);Y=np.array([r['output'] for r in R],float);rs=np.random.default_rng(1);sol=set()
    for i,j in itertools.combinations(range(e['features']),2):
        X=np.c_[np.ones(len(R)),F,F[:,i]*F[:,j]]
        for _ in range(1500):
            s=rs.choice(len(R),8,replace=False)
            try:w=np.linalg.solve(X[s],Y[s])
            except np.linalg.LinAlgError:continue
            w=w.round()
            if abs(w).max()<=e['bound'] and w[-1] and (X@w!=Y).sum()<=e['corrupt_rows']:sol.add((i,j,tuple(map(int,w)),tuple(sorted(R[k]['id'] for k in np.nonzero(X@w!=Y)[0]))))
    (i,j,w,b),=sol;return f'{i},{j}|'+','.join(map(str,w))+'|'+','.join(b)
def align(e):
    A,B,S,D,I=[e[k] for k in('first','second','substitution','deletion','insertion')]
    n,m=len(A),len(B);f={(n,m):(0,'')}
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            c=[]
            if i<n:x=f[i+1,j];c.append((x[0]+D[A[i]],'D'+x[1]))
            if j<m:x=f[i,j+1];c.append((x[0]+I[B[j]],'I'+x[1]))
            if i<n and j<m:x=f[i+1,j+1];c.append((x[0]+S[A[i]][B[j]],'M'+x[1]))
            if c:f[i,j]=min(c)
    return '%d|%s'%f[0,0]
def tsp(e):
    C=e['costs'];n=len(C);pre=defaultdict(int)
    for a,b in e['precedence']:pre[b]|=1<<a
    from functools import lru_cache
    @lru_cache(None)
    def h(cur,mask):
        if mask==(1<<n)-1:return (0,()) if cur==n-1 else None
        best=None
        for j in range(n):
            if mask>>j&1 or C[cur][j] is None or (pre[j]&mask)!=pre[j]:continue
            if j==n-1 and mask|1<<j!=(1<<n)-1:continue
            r=h(j,mask|1<<j)
            if r is None:continue
            c=(r[0]+C[cur][j],(j,)+r[1])
            if best is None or c<best:best=c
        return best
    c,p=h(0,1);return f'{c}|'+','.join(map(str,(0,)+p))
def bitbus(e):
    mp=[]
    for j in range(32):
        c=sorted((sum((i>>k&1)^(o>>j&1)^m for i,o in e['probes']),k,m) for k in range(32) for m in(0,1));mp.append(c[0])
    t=b''.join(sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp)).to_bytes(4,'little') for w in e['target'])
    assert hashlib.sha256(t).hexdigest()==e['answer_sha256'];return t.decode()
def causal(e):
    pre=set(map(tuple,e['precedence']));res=[]
    def ok(order,pos):
        return all(pos[a]<pos[b] for a,b in pre if a in pos and b in pos)
    # general DFS over positions
    G=e['groups'];gid={m:i for i,g in enumerate(G) for m in g['members']};rank={m:sorted(g['members']).index(m)+1 for g in G for m in g['members']}
    ev=e['events'];preds=defaultdict(set)
    for a,b in pre:preds[b].add(a)
    out=[]
    def dfs(order,used,ss,ws,cnt):
        p=len(order)
        if p==len(ev):
            if all(ss[i]==g['slot_sum'] and ws[i]==g['weighted'] for i,g in enumerate(G)):
                s=','.join(order)
                if zlib.crc32(s.encode())==e['order_crc32']:out.append(s)
            return
        for x in ev:
            if x in used or not preds[x]<=used:continue
            i=gid[x];ns=ss[i]+p;nc=cnt[i]+1;r=4-nc
            # remaining positions bounds
            lo=sum(range(p+1,p+1+r));hi=sum(range(len(ev)-r,len(ev)))
            if not(ns+lo<=G[i]['slot_sum']<=ns+hi):continue
            ss[i]=ns;cnt[i]=nc;ws[i]+=rank[x]*p;used.add(x);order.append(x)
            dfs(order,used,ss,ws,cnt)
            order.pop();used.discard(x);ws[i]-=rank[x]*p;cnt[i]-=1;ss[i]-=p
    dfs([],set(),[0]*len(G),[0]*len(G),[0]*len(G));assert len(out)==1,len(out);return out[0]
def colcipher(e):
    c=e['probes']
    I=[a[i:i+7] for a,b in c for i in range(0,len(a),7)];O=[b[i:i+7] for a,b in c for i in range(0,len(b),7)]
    def ok(j,k,m):
        m=dict(m);r={v:u for u,v in m.items()}
        for x,y in zip(I,O):
            if m.setdefault(x[k],y[j])!=y[j] or r.setdefault(y[j],x[k])!=x[k]:return None
        return m
    def rec(j,used,m):
        if j==7:yield used,m;return
        for k in range(7):
            if k not in used:
                q=ok(j,k,m)
                if q:yield from rec(j+1,used+[k],q)
    for pm,m in rec(0,[],{}):
        r={v:u for u,v in m.items()};t=e['target'];o=''
        for i in range(0,len(t),7):
            b=[None]*7
            for j,k in enumerate(pm):b[k]=r.get(t[i+j],'?')
            o+=''.join(b)
        if hashlib.sha256(o[:e['length']].encode()).hexdigest()==e['answer_sha256']:return o[:e['length']]
def textile(O):
    card=O[0]['json'];tab={x['index']:Counter(x['observations']).most_common(1)[0][0] for x in O[1]['json']['witnesses']}
    M=[tab[i] for i in range(len(tab))];G={}
    for o in O[2:]:
        d=base64.b64decode(o['base64']);crc,sz,par=struct.unpack('>IHB',d[:7]);r=d[7:]
        if len(r)%2 or 0 in r[::2] or sum(r[::2])!=sz or max(r[1::2])>=len(M):continue
        m=M[:];t=[]
        for c,i in zip(r[::2],r[1::2]):
            for _ in range(c):ch=m.pop(i);m.insert(0,ch);t.append(ch)
        n=len(t);ord_=sorted(range(n),key=lambda i:(t[i],i))
        for p in range(n):
            q=p;s=[]
            for _ in range(n):q=ord_[q];s.append(t[q])
            s=bytes(s)
            if zlib.crc32(s)==crc and s[2:3]==b'|':
                G.setdefault(int(s[:2]),{}).setdefault((s,crc,par),[]).append(o['name']);break
    ch=[]
    def rec(i,prev,acc):
        if i==card['parts']:
            if prev==card['terminal_crc32']:ch.append(acc)
            return
        for (s,c,p) in G.get(i,{}):
            if i==0 or p==prev&255:rec(i+1,c,acc+[s])
    rec(0,0,[])
    for c in ch:
        a=b''.join(s[3:] for s in c)
        if hashlib.sha256(a).hexdigest()==card['archive_sha256']:return a.decode()
def nlparity(e):
    random.seed(1)
    mo=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
    f=[sum(all(x>>i&1 for i in m)<<k for k,m in enumerate(mo)) for x in range(256)]
    T=e['examples'];an=[]
    for j in range(8):
        eq=[(f[x],y>>j&1) for x,y in T];best=(999,0)
        for _ in range(400):
            random.shuffle(eq);pv={}
            for m,b in eq:
                for q in sorted(pv,reverse=True):
                    if m>>q&1:m^=pv[q][0];b^=pv[q][1]
                if m:pv[m.bit_length()-1]=(m,b)
                if len(pv)==37:break
            s=0
            for q in sorted(pv):
                m,b=pv[q]
                if ((m&s).bit_count()&1)^b:s|=1<<q
            best=min(best,(sum(((m&s).bit_count()&1)!=b for m,b in eq),s))
        an.append(best)
    P=[sum(((f[x]&s).bit_count()&1)<<j for j,(_,s) in enumerate(an)) for x in range(256)];assert len(set(P))==256
    m=bytes(P.index(c) for c in e['ciphertext']);assert zlib.crc32(m)==e['crc32'];return m.decode()+'|'+bytes(P).hex()
def vault(B):
    L=B['observations'][0]['json']['records'];R=B['observations'][1]['json'];T=[]
    for j in range(5):
        c=Counter((i,s,r[j]-s*l[i]) for l,r in R['calibration'] for i in range(5) for s in(1,-1));T.append(c.most_common(1)[0][0])
    o=[]
    for l in sorted(L,key=lambda x:x['id']):
        m=[r['id'] for r in R['records'] if sum(s*l['signature'][i]+b==r['signature'][j] for j,(i,s,b) in enumerate(T))>=4]
        assert len(m)==1;o.append(l['id']+':'+m[0])
    return ','.join(o)
def carrier(B):
    import numpy as np
    g={o['name']:o for o in B['observations']};S=np.frombuffer(base64.b64decode(g['capture.i16']['base64']),'<i2').astype(float)
    rc=g['receiver.json']['json'];nb=16+rc['payload_bytes']*14;nc=nb*31;res=[]
    sy=np.array([1 if c=='1' else -1 for c in rc['sync']])
    for base in rc['base_candidates']:
        for per in rc['extra_period_candidates']:
            L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);tot=L.sum()
            for ci,ch in enumerate(rc['chip_candidates']):
                chips=np.repeat((sy[:,None]*np.array(ch)[None]).ravel(),L[:16*31]);n=len(chips)
                cc=np.array([S[s:s+n]@chips/n for s in range(rc['start_interval'][0],rc['start_interval'][1]+1) if s+n<=len(S)]);i=abs(cc).argmax();res.append((abs(cc[i]),cc[i],base,per,ci,int(i)+rc['start_interval'][0],int(tot)))
    res.sort(reverse=True)
    for _,sg,base,per,ci,st,tot in res[:10]:
        if st+tot>len(S):continue
        L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);E=np.r_[0,np.cumsum(L)];ch=np.repeat(np.tile(rc['chip_candidates'][ci],nb),L)*S[st:st+tot]*np.sign(sg)
        cs=np.r_[0,np.cumsum(ch)][E[::31]];b=(np.diff(cs)>0).astype(int);pl=b[16:].reshape(7,-1).T;o=[]
        for w in pl:
            w=w.copy();s=0
            for i in range(7):
                if w[i]:s^=i+1
            if s:w[s-1]^=1
            o.append(int(w[2]*8+w[4]*4+w[5]*2+w[6]))
        m=bytes(x<<4|y for x,y in zip(o[::2],o[1::2]))
        if zlib.crc32(m[:32])==int.from_bytes(m[32:],'big'):return m[:32].decode()
def partition(e):
    Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in e['quotas']];b=[];n=e['vertices']
    for c in itertools.combinations(range(1,n),e['left_size']-1):
        m=1|sum(1<<v for v in c)
        if all((m&q).bit_count()==k for q,k in Q): b.append((sum(w for u,v,w in e['edges'] if (m>>u^m>>v)&1),(0,)+c))
    b.sort();return f'{b[0][0]}|'+','.join(map(str,b[0][1]))
def binlattice(e):
    w=e['width'];T=e['traces'];random.seed(3)
    def fit(j):
        eq=[(i|1<<w,o>>j&1) for i,o in T]
        while True:
            random.shuffle(eq);piv={}
            for m,b in eq:
                for q in sorted(piv,reverse=True):
                    if m>>q&1:m^=piv[q][0];b^=piv[q][1]
                if m:piv[m.bit_length()-1]=(m,b)
                if len(piv)==w+1:break
            s=0
            for q in sorted(piv):
                m,b=piv[q]
                if ((m&s).bit_count()&1)^b:s|=1<<q
            if sum(((m&s).bit_count()&1)!=b for m,b in eq)<=e['max_faults_per_output_bit']:return s
    rows=[fit(j) for j in range(w)]
    def inv(y):
        piv={}
        for j in range(w):
            m=rows[j]&(1<<w)-1;b=(y>>j&1)^(rows[j]>>w)
            for q in sorted(piv,reverse=True):
                if m>>q&1:m^=piv[q][0];b^=piv[q][1]
            piv[m.bit_length()-1]=(m,b)
        s=0
        for q in sorted(piv):
            m,b=piv[q]
            if ((m&s).bit_count()&1)^b:s|=1<<q
        return s
    return ','.join(f'{inv(y):05x}' for y in e['capture'])
def spectrum(O):
    import numpy as np
    g={x['name']:x for x in O};c=g['terminal-card.json']['json']
    wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float)
    T,R=wav('training.wav'),wav('recording.wav');d=len(T)//32;fac=d/c['nominal_training_samples']
    F=np.array(c['nominal_frequency_candidates']);sp=lambda x,f:abs(np.exp(-2j*np.pi*np.outer(F/f,np.arange(len(x)))/8000)@x)/len(x)
    def cb(f):
        code={};q=0
        for i,s in enumerate(c['training_symbols']):
            m=sp(T[i*d:(i+1)*d],f);k=np.sort(m)[::-1];q+=k[:2].sum()-k[2:4].sum();code[s]=tuple(sorted(F[m.argsort()[-2:]].tolist()))
        return q,code
    f=max((cb(f)[0],f) for f in (fac,1/fac,1))[1];code=cb(f)[1];assert len(set(code.values()))==32
    t=np.arange(len(R));Z=np.array([np.r_[0,np.cumsum(R*np.exp(-2j*np.pi*q/f*t/8000))] for q in F]);ix={int(q):i for i,q in enumerate(F)}
    ab=c['alphabet'];CI=np.array([[ix[code[s][0]],ix[code[s][1]]] for s in ab]);nz=c['payload_symbols'];ns=len(c['sync'])+nz+7
    def E(a,b):
        m=abs(Z[:,b]-Z[:,a])/(b-a);return m[CI[:,0]]+m[CI[:,1]]
    res=[]
    for base in sorted({d,640}|set(range(560,720,2))):
        for dl in c['actual_duration_delta_candidates']:
            for od in(0,1):
                L=[base+(dl if i%2==od else 0) for i in range(ns)];tot=sum(L)
                for st in range(c['start_interval'][0],c['start_interval'][1]+1,20):
                    if st+tot>len(R)+5:break
                    p=st;q=0
                    for i,s in enumerate(c['sync']):q+=E(p,p+L[i])[ab.index(s)];p+=L[i]
                    res.append((q,base,dl,od,st))
    res.sort(reverse=True);sl=len(c['sync'])
    for q,base,dl,od,st0 in res[:300]:
        for st in range(max(0,st0-20),st0+21,2):
            L=[base+(dl if i%2==od else 0) for i in range(ns)];P=st+np.r_[0,np.cumsum(L)]
            if P[-1]>len(R):continue
            m=''.join(ab[E(P[i],P[i+1]).argmax()] for i in range(ns))
            v=0
            for ch in m[-7:]:v=v*32+ab.index(ch)
            if zlib.crc32(m[sl:sl+nz].encode())==v:return m[sl:sl+nz]+'|'+','.join('%d/%d'%code[s] for s in ab)
def quadrature(e):
    import numpy as np
    n=e['block_samples'];f=lambda k:np.abs(np.fft.rfft(np.array(e[k],float).reshape(-1,n),axis=1))[:,e['bins']]
    pat=lambda F:[tuple(np.nonzero(v>v.max()*.35)[0].tolist()) for v in F]
    P,T=pat(f('pilot')),pat(f('target'));a=''.join(e['alphabet'][P.index(t)] for t in T)
    assert hashlib.sha256(a.encode()).hexdigest()==e['answer_sha256'];return a
def echoes(O):
    from functools import lru_cache
    card=O[0]['json'];G={}
    for o in O[1:]:
        d=base64.b64decode(o['base64']);h,q=d[:8],d[8:]
        for rv in 'AB':
            pt,od,n,c=struct.unpack('<BBHI',h) if rv=='A' else (lambda c,o,p,n:(p,o,n,c))(*struct.unpack('>IBBH',h))
            if n!=len(q) or n%2:continue
            k=(pt^(od*29))&255;r=bytes(v^k for v in q);cn,vl=(r[::2],r[1::2]) if rv=='A' else (r[1::2],r[::2])
            if 0 in cn:continue
            l=0;t=bytearray()
            for a,b in zip(cn,vl):
                for _ in range(a):l^=b;t.append(l)
            if zlib.crc32(bytes(t))==c:G.setdefault((od,pt),{})[c]=bytes(t)
    N=card['blocks']
    @lru_cache(None)
    def cnt(i,c):
        if i==N:return int(c==card['terminal_crc32'])
        return sum(cnt(i+1,k) for k in G.get((i%8,c&255),{}))
    res=[]
    def rec(i,c,acc):
        if res:return
        if i==N:
            z=b''.join(acc)
            if hashlib.sha256(z).hexdigest()==card['archive_sha256']:res.append(z)
            return
        for k,t in G.get((i%8,c&255),{}).items():
            if cnt(i+1,k):rec(i+1,k,acc+[t])
    rec(0,0,[]);return res[0].decode()
def unglossed(A):
    import numpy as np
    e=A['observations'][0]['json'];l=A['observations'][1]['json'];sy=e['symbols'];X=e['examples']
    M=np.array([[x['gloss'].count(s) for s in sy] for x in X],float);y=np.array([len(x['encoded']) for x in X],float)
    L,*_=np.linalg.lstsq(M,y,rcond=None);L={s:int(round(v)) for s,v in zip(sy,L)};D={}
    for x in X:
        i=0
        for s in x['gloss']:
            w=x['encoded'][i:i+L[s]];i+=L[s];assert D.setdefault(s,w)==w
    R={v:k for k,v in D.items()};o='';c=''
    for ch in l['encoded']:
        c+=ch
        if c in R:o+=R[c];c=''
    assert len(o)==l['symbol_count'] and zlib.crc32(o.encode())==l['crc32']
    return o+'|'+','.join(D[s] for s in sy)
def phasemesh(e):
    p=e['modulus'];N=e['nodes'];R=e['readings'];a0,v0=e['anchor'];D={}
    for r in R:D[r['a'],r['b']]=r['delta'];D[r['b'],r['a']]=-r['delta']%p
    X={}
    for n in N:
        if n==a0:X[n]=v0;continue
        X[n]=(v0+Counter([(D[a0,k]+D[k,n])%p for k in N if k not in(a0,n)]+[D[a0,n]]).most_common(1)[0][0])%p
    for _ in range(5):
        for n in N:
            if n!=a0:X[n]=Counter((X[k]+D[k,n])%p for k in N if k!=n).most_common(1)[0][0]
    bad=sorted(r['id'] for r in R if (X[r['b']]-X[r['a']]-r['delta'])%p);assert len(bad)==e['faults']
    return ','.join(str(X[n]) for n in N)+'|'+','.join(bad)
def steg8(e):
    mp=[]
    for j in range(8):
        c=sorted((sum((a>>k&1)^(b>>j&1)^m for a,b in e['probes']),k,m) for k in range(8) for m in(0,1));mp.append(c[0])
    nb=[]
    for w in e['channel']:
        l=sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp));s=0
        for i in range(1,8):
            if l>>(i-1)&1:s^=i
        if s:l^=1<<(s-1)
        nb.append(sum((l>>(q-1)&1)<<(3-z) for z,q in enumerate((3,5,6,7))))
    for t in (bytes(a<<4|b for a,b in zip(nb[::2],nb[1::2])),bytes(b<<4|a for a,b in zip(nb[::2],nb[1::2]))):
        if hashlib.sha256(t).hexdigest()==e['answer_sha256']:return t.decode()
def cyk(e,leaf_fmt='{X}({t})'):
    T=e['terminals'];n=len(T);S=e['symbols'];best={}
    for i,t in enumerate(T):
        for X in S:best[i,i+1,X]=(e['leaf_costs'][X][t],leaf_fmt.format(X=X,t=t))
    for L in range(2,n+1):
        for i in range(n-L+1):
            j=i+L
            for X,l,r,c in e['rules']:
                for k in range(i+1,j):
                    a=best.get((i,k,l));b=best.get((k,j,r))
                    if a and b:
                        v=(a[0]+b[0]+c,f'{X}({a[1]},{b[1]})')
                        if (i,j,X) not in best or v<best[i,j,X]:best[i,j,X]=v
    c,s=best[0,n,e['root']];return f'{c}|{s}'
def press(e):
    from fractions import Fraction
    W=e['weights'];S=sum(W);x=Fraction(int(e['tag_hex'],16),2**e['denominator_power']);o=''
    for _ in range(e['length']):
        x*=S;q=0
        for ch,v in zip(e['alphabet'],W):
            if x<q+v:break
            q+=v
        o+=ch;x=(x-q)/v
    assert zlib.crc32(o.encode())==e['crc32'];return o
def scans(e):
    G=e['global'];out=[]
    for s in sorted(e['scans'],key=lambda s:s['id']):
        c=Counter()
        for p in itertools.permutations(range(3)):
            for g in itertools.product((1,-1),repeat=3):
                for q in s['points']:
                    r=[g[i]*q[p[i]] for i in range(3)]
                    for w in G:c[p+g+tuple(w[i]-r[i] for i in range(3))]+=1
        out.append(s['id']+':'+','.join(map(str,c.most_common(1)[0][0])))
    return ';'.join(out)
def knap3(e):
    I=e['items'];B=e['budgets'];n=len(I)
    suf=[sum(x['value'] for x in I[i:]) for i in range(n+1)];best=[1,()]
    def r(i,b,v,s):
        if -v-suf[i]>best[0]:return
        if i==n:
            if (-v,s)<tuple(best):best[:]=[-v,s]
            return
        c=I[i]['costs']
        if all(x<=y for x,y in zip(c,b)): r(i+1,[y-x for x,y in zip(c,b)],v+I[i]['value'],s+(I[i]['id'],))
        r(i+1,b,v,s)
    r(0,B,0,());return f'{-best[0]}|'+','.join(sorted(best[1]))
def serpentine(e):
    W=e['width']
    for mm in range(4):
        img={}
        for y,px,m in e['rows']:
            mk=m^17;row=[p^mk if mm&1 else p for p in px]
            if (y%2==1)!=bool(mm&2):row=row[::-1]
            for x,v in enumerate(row):img[y*W+x]=v
        s=''.join(e['alphabet'][img[i]%32] for i in e['indices'])
        if hashlib.sha256(s.encode()).hexdigest()==e['answer_sha256']:return s
def projective(e):
    p=e['p'];Pr=e['probes'];random.seed(1)
    def mob(m,x):
        a,b,c,d=m
        if x==p:return a*pow(c,-1,p)%p if c%p else p
        den=(c*x+d)%p
        return p if den==0 else (a*x+b)*pow(den,-1,p)%p
    while True:
        t=random.sample(Pr,3);w,N=solve([[x,1,-y*x%p,-y%p] for x,y in t],[0,0,0],p)
        if not N:continue
        m=N[0]
        if (m[0]*m[3]-m[1]*m[2])%p==0:continue
        if sum(mob(m,x)!=y for x,y in Pr)<=9:break
    a,b,c,d=m;mi=(d,-b%p,-c%p,a);r=bytes(mob(mi,y) for y in e['target'])
    assert hashlib.sha256(r).hexdigest()==e['answer_sha256'];return r.decode()

def ghostcoupled(A_):
    import numpy as np
    g={o['name']:o['json'] for o in A_['observations']};c=g['calibration.json'];q=c['quantum']
    pc=Counter(tuple(p['canonical'].index(v) for v in p['sensor_b']) for p in c['feature_pairs'] if len(set(p['canonical']))==8 and sorted(p['canonical'])==sorted(p['sensor_b']));print(pc.most_common(2));perm=pc.most_common(1)[0][0]
    G=[]
    for gn in c['gain_options']:
        for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1):
            k=sum((gn*x['level']+b)//q*q!=x['reading'] for x in c['gain_calibration'])
            if k<=c['gain_faults']:G.append((k,gn,b))
    print(G);_,gn,bi=min(G)
    Ar=g['instrument-a.json'];Br=g['instrument-b.json'];X=np.array([[1]+r['features'] for r in Ar['rows']],float);Y=np.array([r['reading'] for r in Ar['rows']],float)
    rs=np.random.default_rng(0);models=set()
    for _ in range(4000):
        s=rs.choice(len(X),9,replace=False)
        try:w=np.linalg.solve(X[s],Y[s])
        except np.linalg.LinAlgError:continue
        if abs(w-w.round()).max()<1e-6 and abs(w).max()<=27:
            w=w.round();models.add(tuple(int(v) for v in w))
    print(len(models))
    res=[]
    for w in models:
        ba=[r['id'] for r in Ar['rows'] if np.dot(w,[1]+r['features'])!=r['reading']]
        bb=[]
        for r in Br['rows']:
            xc=[0]*8
            for j,k in enumerate(perm):xc[k]=r['features'][j]
            mv=int(np.dot(w,[1]+xc))
            if (gn*mv+bi)//q*q!=r['reading']:bb.append(r['id'])
        res.append((len(ba),len(bb),w,ba,bb))
    for r in sorted(res)[:6]:print(r[:3])
    sel=[r for r in res if r[0]==Ar['bad_count'] and r[1]==Br['bad_count']];print(len(sel))
    _,_,w,ba,bb=sel[0];a1=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{gn},{bi}|'+','.join(sorted(ba+bb))
    return a1

def logbook(A_):
    g={o['name']:o['json'] for o in A_['observations']};H=g['headers.json']
    off={m:Counter(c['trusted']-c['raw'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0] for m in('amber','obsidian')};print(off)
    am=[(f['raw_time']+off['amber'],f['fragment']) for f in g['amber.json']['fragments']];ob=[(f['raw_time']+off['obsidian'],f['fragment']) for f in g['obsidian.json']['fragments']]
    V=[]
    for h in H['headers']:
        A1=[f for t,f in am if abs(t-h['time'])<=2];O1=[f for t,f in ob if abs(t-h['time'])<=2]
        for a in A1:
            for o in O1:
                pl=a+o
                if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{pl}|{h['parent']}".encode()).hexdigest()==h['digest']:V.append((h,pl))
    print(len(V));by=defaultdict(list)
    for h,pl in V:by[h['parent'],h['sequence']].append((h,pl))
    sols=[]
    def rec(par,seq,acc):
        if seq==H['records']:
            if par==H['terminal']:sols.append(acc)
            return
        for h,pl in by.get((par,seq),[]):rec(h['digest'],seq+1,acc+[(h['id'],pl)])
    rec(H['genesis'],0,[]);print(len(sols));s=sols[0]
    a1=','.join(i for i,_ in s)+'|'+hashlib.sha256(''.join(p for _,p in s).encode()).hexdigest()
    return a1

def fragpool(e):
    G=defaultdict(dict)
    for p in e['pages']:
        b=bytes.fromhex(p)
        if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'little'):continue
        fid,ix,cnt=struct.unpack('<IBB',b[:6]);G[fid].setdefault(ix,set()).add((cnt,b[6:-4]))
    Fr=[]
    for fid,v in G.items():
        cnts={c for s in v.values() for c,_ in s}
        for cnt in cnts:
            if not all(any(c==cnt for c,_ in v.get(i,())) for i in range(cnt)):continue
            for combo in itertools.product(*[[d for c,d in v[i] if c==cnt] for i in range(cnt)]):
                f_=b''.join(combo)
                if len(f_)!=38 or zlib.crc32(f_[:-4])!=int.from_bytes(f_[-4:],'little'):continue
                if hashlib.blake2s(f_[:22],digest_size=12).digest()!=f_[22:34]:continue
                Fr.append(f_)
    print(len(Fr))
    by=defaultdict(list)
    for f_ in Fr:by[f_[2:14]].append(f_)
    def chain(par,seq,acc):
        if par.hex()==e['terminal']:yield acc
        for f_ in by.get(par,[]):
            if struct.unpack('<H',f_[:2])[0]==seq:yield from chain(f_[22:34],seq+1,acc+f_[14:22])
    for s0 in(0,1):
        for m in chain(bytes(12),s0,b''):
            if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a2=m.decode()
    return a2

def ledger(A_):
    g={o['name']:o['json'] for o in A_['observations']};bal=g['balances.json'];cl=g['clearing.json'];me=g['merchant.json']
    def dedup(L):
        d={}
        for x in L:
            k=x['id']
            if k in d and d[k]!=x:print('conflict',k)
            d.setdefault(k,x)
        return list(d.values())
    P=dedup(me['events']);C=dedup(cl['credits']);Rf=dedup(me['refunds']);print(len(P),len(C),len(Rf),len(me['events']),len(cl['credits']),len(me['refunds']))
    off={t:Counter(c['raw']-c['trusted'] for c in cl['clock_calibration'] if c['terminal']==t).most_common(1)[0][0] for t in {c['terminal'] for c in cl['clock_calibration']}}
    def conv(a,r):n,d=cl['rates'][r];return (2*n*a+d)//(2*d)
    gp=defaultdict(list);gc=defaultdict(list)
    for p in P:gp[(p['terminal'],p['auth'],p['rate'],conv(p['minor'],p['rate']))].append(p)
    for c in C:gc[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append(c)
    match={};miss=0
    for k,ps in gp.items():
        cs=sorted(gc.get(k,[]),key=lambda c:(c['raw_time']-off[c['terminal']],c['id']));ps=sorted(ps,key=lambda p:(p['time'],p['id']))
        if len(cs)!=len(ps):miss+=1;print('count',k,len(ps),len(cs));continue
        for p,c in zip(ps,cs):
            if c['raw_time']-off[c['terminal']]-p['time'] not in(0,1):print('time',p,c)
            match[p['id']]=c
    print(len(match),miss)
    B_=dict(bal['opening']);Pd={p['id']:p for p in P}
    for p in P:
        c=match[p['id']];B_[p['source']]-=p['minor'];B_[c['destination']]+=c['settled_minor']
    for r in Rf:
        p=Pd[r['payment']];c=match[p['id']];B_[p['source']]+=r['minor'];B_[c['destination']]-=conv(r['minor'],p['rate'])
    diff={k:bal['reported_close'][k]-B_[k] for k in B_ if bal['reported_close'][k]!=B_[k]};print(len(diff))
    return ','.join(f'{k}:{v}' for k,v in sorted(diff.items()))
def adjpow(e):
    q={x:a for x,a,b in e['probes']};r={x:b for x,a,b in e['probes']};qi={v:k for k,v in q.items()};p={y:r[qi[y]] for y in q};pi={v:k for k,v in p.items()}
    a=','.join(str(pi[t]) for t in e['target']);assert hashlib.sha256(a.encode()).hexdigest()==e['answer_sha256'];return a

# ======================= r.py =======================
import struct,collections,pickle
d=open('Last_Light_Dispatch.pcap','rb').read();i=24;fr=collections.defaultdict(list);order=[]
while i<len(d):
    ts,tu,cl,ol=struct.unpack('<IIII',d[i:i+16]);f=d[i+16:i+16+cl];i+=16+cl
    ip=f[14:];ih=(ip[0]&15)*4;tl,iid,fo=struct.unpack('>HHH',ip[2:8]);k=(ip[12:16],ip[16:20],ip[9],iid)
    if k not in fr:order.append((ts+tu/1e6,k))
    fr[k].append(((fo&0x1fff)*8,fo>>13&1,ip[ih:tl]))
U=[];bad=0
for t,k in order:
    L=sorted(fr[k]);b=bytearray();ok=True
    for off,mf,p in L:
        if off>len(b):ok=False;break
        b[off:off+len(p)]=p
    if not ok or L[-1][1]:bad+=1;continue
    if k[2]==17:
        sp,dp,ln=struct.unpack('>HHH',b[:6]);U.append((t,sp,dp,bytes(b[8:ln])))
print(len(U),bad,len(fr))
pickle.dump(U,open('u.pkl','wb'))
print(collections.Counter(u[3][:4] for u in U).most_common(10))
for u in U:
    if u[3][:4] in(b'LDC3',):print(u[0],u[3].decode(errors='replace'))

# ======================= s.py =======================
import pickle,struct,zlib,collections,hashlib
U=pickle.load(open('u.pkl','rb'));R=collections.defaultdict(dict);badc=0
for t,sp,dp,b in U:
    if b[:4] not in(b'LDP3',b'LDA3') or len(b)<16:continue
    sq,pt,tot,ln=struct.unpack('>HHHH',b[4:12]);pl=b[12:12+ln];c=b[12+ln:16+ln]
    if len(c)<4 or zlib.crc32(b[:12+ln])!=int.from_bytes(c,'big'):badc+=1;continue
    R[(b[:4],sq)].setdefault(pt,set()).add((tot,pl))
print(badc,len(R))
A={}
for k,v in sorted(R.items()):
    tots={x[0] for s in v.values() for x in s};multi=[p for p,s in v.items() if len(s)>1]
    miss=[p for p in range(max(tots)) if p not in v] if len(tots)==1 else 'tots?'
    if multi or miss or len(tots)>1:print(k,tots,'multi',multi,'miss',miss)
    if len(tots)==1 and not miss and not multi:A[k]=b''.join(next(iter(v[p]))[1] for p in range(max(tots)))
print(sorted((k[0],k[1],len(v)) for k,v in A.items())[:60])
pickle.dump(A,open('a.pkl','wb'))

# ======================= d.py =======================
import pickle,itertools,hashlib,zlib,struct,collections
exec(open('s.py').read().split("print(badc")[0])
v=R[(b'LDP3',0)];anc='2b7ae6560ffc85c20fcb011739b0d505223f375cd631d15499638ba57b250cb4'
for combo in itertools.product(*[sorted(v[p]) for p in range(6)]):
    z=b''.join(x[1] for x in combo)
    try:m=zlib.decompress(z)
    except Exception as e:m=None
    print(hashlib.sha256(z).hexdigest()==anc,m and hashlib.sha256(m).hexdigest()==anc,m)
    if hashlib.sha256(z).hexdigest()==anc or (m and hashlib.sha256(m).hexdigest()==anc):open('dispatch','wb').write(m)

# ======================= 1.py =======================
import sys;sys.path.insert(0,'.')
from el import *
print(unlock(1,open('dispatch','rb').read()) is not None);show(1)

# ======================= 1b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
from collections import Counter
import itertools
A,B=load(1);e=A['observations'][0]['json'];S=e['states'];T=e['transition_cost'];E=e['emission_cost'];O=e['observations'];n=len(S)
f={j:(T[e['start']][j]+E[j][O[0]],S[j]) for j in range(n)}
for o in O[1:]:
    f={j:min((c+T[i][j]+E[j][o],p+S[j]) for i,(c,p) in f.items()) for j in range(n)}
c,p=f[e['terminal']];a1=f'{c}|{p}'
e=B['observations'][0]['json'];P=e['probes'];mp=[]
for j in range(7):
    c=Counter((k,x[k]^y[j]) for x,y in P for k in range(7)).most_common(1)[0][0];mp.append(c)
print(mp);o=b''
for r in e['target']:
    w=[None]*7
    for j,(k,m) in enumerate(mp):
        if r[j] is not None:w[k]=r[j]^m
    i=w.index(None);x=0
    for v in w:
        if v is not None:x^=v
    w[i]=x;o+=bytes(w[:6])
print(o,hashlib.sha256(o).hexdigest()==e['answer_sha256'])
fin(1,a1,o.decode())

# ======================= 2b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools
A,B=load(2);e=A['observations'][0]['json'];N=e['names'];C=e['constraints'];print(set(c['kind'] for c in C))
def ok(pos,c):
    a,b=pos[c['a']],pos[c['b']];d=abs(a-b);k=c['kind'];v=c['value']
    return {'distance':d==v,'before':(a<b)==bool(v),'parity':d%2==v,'gap':d>=v}[k]
print([c for c in C if c['kind'] in('before','gap')][:4])
S=[]
for p in itertools.permutations(range(10)):
    pos=dict(zip(N,p))
    if all(ok(pos,c) for c in C):S.append(p)
print(len(S));pos=dict(zip(N,S[0]));a1=','.join(sorted(N,key=pos.get))
e=B['observations'][0]['json'];E=e['edges'];Co=e['costs'];n=len(Co);adj=[set() for _ in range(n)]
for a,b in E:adj[a].add(b);adj[b].add(a)
best=[10**9,None];x=[0]*n
mn=[min(c) for c in Co];suf=[sum(mn[i:]) for i in range(n+1)]
def r(i,c):
    if c+suf[i]>best[0]:return
    if i==n:
        if (c,x)<(best[0],best[1] or [9]*n):best[:]=[c,x[:]]
        return
    for k in range(4):
        if all(x[j]!=k for j in adj[i] if j<i):x[i]=k;r(i+1,c+Co[i][k])
r(0,0);a2=f"{best[0]}|"+''.join(map(str,best[1]));print(a1,a2)
fin(2,a1,a2)

# ======================= 2c.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools,json
A,B=load(2);e=A['observations'][0]['json'];N=e['names'];C=e['constraints'];a2=json.load(open('a2.json'))[1]
for gv in('ge','eq'):
  for bv in (0,1):
    def ok(pos,c):
        a,b=pos[c['a']],pos[c['b']];d=abs(a-b);k=c['kind'];v=c['value']
        if k=='before':return (a<b)==(bool(v) if bv==0 else not v)
        return {'distance':d==v,'parity':d%2==v,'gap':d>=v if gv=='ge' else d==v}[k]
    S=[p for p in itertools.permutations(range(10)) if all(ok(dict(zip(N,p)),c) for c in C)]
    print(gv,bv,len(S))
    for p in S[:3]:
        pos=dict(zip(N,p));a1=','.join(sorted(N,key=pos.get))
        if unlock(3,[a1,a2]):print('OK',a1);fin(2,a1,a2);raise SystemExit

# ======================= 3b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from tele import tele
import itertools
from math import isqrt
from collections import defaultdict,Counter
A,B=load(3);c=A['observations'][0]['json'];s=A['observations'][1]['json'];F={};bad=[]
def ap(t,p):
    pm,sg,k,tx,ty=t;return (sg[0]*k*p[pm[0]]+tx,sg[1]*k*p[pm[1]]+ty)
for fr in sorted({t['frame'] for t in c['ties']}):
    T=[t for t in c['ties'] if t['frame']==fr];C=Counter()
    for pm in((0,1),(1,0)):
        for sg in itertools.product((1,-1),repeat=2):
            for k in c['scales']:
                for t in T:
                    g=ap((pm,sg,k,0,0),t['local']);C[(pm,sg,k,t['global'][0]-g[0],t['global'][1]-g[1])]+=1
    print(fr,C.most_common(3));F[fr]=C.most_common(1)[0][0];bad+=[t['id'] for t in T if list(ap(F[fr],t['local']))!=t['global']]
H=defaultdict(set);lim=s['limit']
for st in s['stations']:
    X,Y=ap(F[st['frame']],st['local']);d=st['square_range'];R=isqrt(d)
    for dx in range(-R,R+1):
        x=X+dx
        if abs(x)>lim:continue
        q=d-dx*dx;r=isqrt(q)
        if r*r==q:
            for y in{Y+r,Y-r}:
                if abs(y)<=lim:H[x,y].add(st['id'])
top=sorted(H.items(),key=lambda z:-len(z[1]))[:3];print([(k,len(v)) for k,v in top])
(x,y),g=top[0];a1=f'{x},{y}|'+','.join(sorted(bad))+'|'+','.join(sorted(t['id'] for t in s['stations'] if t['id'] not in g))
S=tele(B['observations'][0]['json']);print(a1,S);a2,=S
fin(3,a1,a2)

# ======================= 4a.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,random
A,B=load(4);e=A['observations'][0]['json'];W,H=e['width'],e['height'];M=e['measurements']
T=[];y=[]
for r in range(H):v=np.zeros(36);v[r*W:(r+1)*W]=1;T.append(v);y.append(e['row_totals'][r])
for c in range(W):v=np.zeros(36);v[c::W]=1;T.append(v);y.append(e['column_totals'][c])
T=np.array(T);y=np.array(y,float);Mm=np.array([m['mask'] for m in M],float);My=np.array([m['reading'] for m in M],float)
random.seed(1);sol=set()
for _ in range(20000):
    s=random.sample(range(len(M)),26);X=np.r_[T,Mm[s]];Y=np.r_[y,My[s]]
    x,res,rk,_=np.linalg.lstsq(X,Y,rcond=None)
    if rk<36:continue
    xr=x.round()
    if abs(x-xr).max()<1e-6 and xr.min()>=0 and xr.max()<=3 and (T@xr==y).all():
        bad=[M[i]['id'] for i in np.nonzero(Mm@xr!=My)[0]]
        if len(bad)<=e['faults']:sol.add((''.join(str(int(v)) for v in xr),tuple(sorted(bad))))
        if len(sol):break
print(sol)

# ======================= 4b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import base64,numpy as np,itertools
A,B=load(4);a1='131112132111220212202023333110023301|H23,H27,H33,H52,H53,H56,H59'
g={o['name']:o for o in B['observations']};card=g['plate-card.json']['json']
def bmp(n):
    d=base64.b64decode(g[n]['base64']);off=int.from_bytes(d[10:14],'little');w=int.from_bytes(d[18:22],'little',signed=True);h=int.from_bytes(d[22:26],'little',signed=True)
    rs=(w*3+3)//4*4;a=np.frombuffer(d[off:off+rs*abs(h)],np.uint8).reshape(abs(h),rs)[:,:w*3].reshape(abs(h),w,3)
    return a if h<0 else a[::-1]
I={n:bmp(n).astype(int) for n in g if n.endswith('.bmp')};print({n:a.shape for n,a in I.items()})
refs=[n for n in I if 'reference' in n];exps=[n for n in I if 'exposed' in n];frames=[]
for rn in refs:
    R=I[rn];P=[[tuple(p) for p in np.argwhere((R==c).all(2))] for c in card['fiducial_bgr']];print(rn,[len(p) for p in P])
    for p0 in P[0]:
        for p1 in P[1]:
            v=(p1[0]-p0[0],p1[1]-p0[1])
            if (v[0]!=0)==(v[1]!=0):continue
            for p2 in P[2]:
                w=(p2[0]-p0[0],p2[1]-p0[1])
                if (w[0]!=0)==(w[1]!=0) or abs(sum(v))!=abs(sum(w)) or v[0]*w[0]+v[1]*w[1]:continue
                pts={(x,y):(p0[0]+x*v[0]+y*w[0],p0[1]+x*v[1]+y*w[1]) for x in range(16) for y in range(16)}
                if not all(0<=r<R.shape[0] and 0<=c<R.shape[1] for r,c in pts.values()):continue
                for en in exps:
                    E=I[en]
                    for cc in range(3):
                        bits=[(E[pts[x,y]][(x+2*y+cc)%3]^R[pts[x,y]][(x+2*y+cc)%3])&1 for y in range(1,16) for x in range(1,16)]
                        by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                        if zlib.crc32(by[:22])==int.from_bytes(by[22:26],'big') and by[1]==20:frames.append((by,rn,en,cc,p0,v,w))
for f in frames:print(f)
S=set()
for fs in itertools.permutations({f[0] for f in frames},3):
    if [f[0] for f in fs]==[0,1,2]:
        m=b''.join(f[2:22] for f in fs)
        for z in (m,b''.join(fs)):
            if zlib.crc32(z)==card['combined_crc32']:S.add(m.decode())
print(S);a2,=S
fin(4,a1,a2)

# ======================= 5b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools,random,numpy as np
A,B=load(5);c=A['observations'][0]['json'];pg=A['observations'][1]['json'];TR=c['compound_traces']
ops=sorted({i[0] for t in TR for i in t['instructions']});print(ops,len(TR))
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]+b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]+r[b])&255
    elif n=='MUL':r[a]=(r[a]*(b|1))&255
    elif n=='XORMIX':r[a]^=r[b]
def inv(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]-b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]>>k)|(r[a]<<(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]-r[b])&255
    elif n=='MUL':r[a]=(r[a]*pow(b|1,-1,256))&255
    elif n=='XORMIX':r[a]^=r[b]
# operand constraints: reg-reg ops need b<20 and a!=b
TRs=sorted(TR,key=lambda t:len(t['instructions']))
TB=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in TRs]
sols=[]
for pm in itertools.permutations(N):
    m=dict(zip(ops,pm))
    if any(m[i[0]] in('SWAP','MIX','XORMIX') and (i[2]>=20 or i[1]==i[2]) for t in TR for i in t['instructions']):continue
    cand=[set(range(20)) for _ in range(20)];ok=True
    for b0,ins,ex in TB:
        r=b0[:]
        for o,a,b in ins:step(r,m[o],a,b)
        for j in range(20):
            cand[j]={k for k in cand[j] if r[k]==ex[j]}
            if not cand[j]:ok=False;break
        if not ok:break
    if ok:sols.append((m,cand));print(m,[sorted(x) for x in cand])
m,cand=sols[0];perm=[next(iter(x)) for x in cand];assert all(len(x)==1 for x in cand)
ex=bytes.fromhex(pg['exported_terminal']);r=[0]*20
for j,k in enumerate(perm):r[k]=ex[j]
for o,a,b in reversed(pg['instructions']):inv(r,m[o],a,b)
a1=bytes(r).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{m[o]}' for o in ops)
e=B['observations'][0]['json'];rr=B['observations'][1]['json'];T=e['trials'];random.seed(2)
X=np.array([t[0]+[1] for t in T],float);Y=np.array([t[1] for t in T],float)
while True:
    s=random.sample(range(len(T)),9)
    try:w=np.linalg.solve(X[s][:,1:],Y[s]-X[s][:,0])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6:
        w=np.r_[1,w.round()]
        if (X@w!=Y).sum()<=9:break
w=[int(v) for v in w];y=rr['samples'];n=len(y);a2=None
for k in range(n):
    h=list(rr['history_oldest_first'])
    for i in range(n):
        v=y[(i+k)%n]-w[9]-sum(w[j]*h[-j] for j in range(1,9))
        if not 32<=v<127:break
        h.append(v)
    else:
        mm=bytes(h[8:])
        if zlib.crc32(mm)==rr['message_crc32']:a2=mm.decode()+'|'+','.join(map(str,w))
print(a1,a2);fin(5,a1,a2)

# ======================= 6b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(6);a1=cargo(A['observations'][0]['json']);a2=parity(B['observations'][0]['json']);print(a1);fin(6,a1,a2)

# ======================= 7b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(7);a1=residue(A['observations'][0]['json'],A['observations'][1]['json']);a2=timetable(B['observations'][0]['json'],B['observations'][1]['json']);print(a1,a2);fin(7,a1,a2)

# ======================= 8b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(8);e=A['observations'][0]['json'];P={}
for d in sorted({c['device'] for c in e['calibration']}):
    C=[(c['reference'],c['raw']) for c in e['calibration'] if c['device']==d];best=None
    for g in e['gain_options']:
        for per in range(e['step_period_bounds'][0],e['step_period_bounds'][1]+1):
            k=Counter(r-g*t-t//per for t,r in C).most_common(2)
            if best is None or k[0][1]>best[0]:best=(k[0][1],g,k[0][0],per)
    print(d,best,len(C));P[d]=best[1:]
def inv(d,r):
    g,b,per=P[d];s=[t for t in range((r-b)//(g+1)-50,(r-b)//g+50) if g*t+b+t//per==r];assert len(s)==1,s;return s[0]
ev=sorted((inv(x['device'],x['raw']),x['id']) for x in e['events'])
a1=','.join(i for _,i in ev)+'|'+';'.join(f'{d}:{g},{b},{p}' for d,(g,b,p) in sorted(P.items()))
a2=mural(B['observations']);print(a1);fin(8,a1,a2)

# ======================= 9b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(9);a1=qap(A['observations'][0]['json']);e=B['observations'][0]['json'];S={}
for st,rot,fr in e['records']:
    for opt in('a','b'):pass
def build(mode):
    S={}
    for st,rot,fr in e['records']:
        n=len(fr)
        if mode==0:un=fr[-rot:]+fr[:-rot] if rot else fr   # undo left rotation
        else:un=fr[rot:]+fr[:rot]
        for i,v in enumerate(un):
            k=(st+i)%101
            if S.setdefault(k,v)!=v:return None
    return S
for m in(0,1):
    S=build(m)
    if S and all(i in S for i in e['indices']):
        a2=','.join(str(S[i]) for i in e['indices']);print(m,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
        if hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']:break
print(a1,a2);fin(9,a1,a2)

# ======================= 10b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(10);a1=route(A['observations'][0]['json']);a2=circ(B['observations'][0]['json']);print(a1,a2);fin(10,a1,a2)

# ======================= 11b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(11);a1=foundry(A['observations'][0]['json']);a2=shares(B['observations'][0]['json']);print(a1,a2);fin(11,a1,a2)

# ======================= 12b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(12);a1=recur(A['observations'][0]['json']);a2=choirs(B['observations'][0]['json']);print(a1,a2);fin(12,a1,a2)

# ======================= 13b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(13);a1=rational(A['observations'][0]['json']);a2=stable(B['observations'][0]['json']);print(a1,a2);fin(13,a1,a2)

# ======================= 14b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(14);g={o['name']:o for o in A['observations']};fx=g['assembler-fixtures.json']['json']['fixtures'];pk=[]
for j in range(3):
    c=Counter((k,f['logical'][k]^bytes.fromhex(f['packed'])[j]) for f in fx for k in range(3)).most_common(2);print(c);pk.append(c[0][0])
def unpack(raw):
    o=[]
    for i in range(0,len(raw),3):
        l=[0]*3
        for j,(k,m) in enumerate(pk):l[k]=raw[i+j]^m
        o.append(l)
    return o
tr=g['compound-traces.json']['json'];R=tr['registers']
TB=[(list(bytes.fromhex(t['before'])),unpack(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in tr['traces']]
prog=unpack(base64.b64decode(g['program.bin']['base64']));term=bytes.fromhex(g['terminal.json']['json']['exported'])
h,perm,m,ops=vm(TB,R,prog,term)
a1=h+'|'+','.join(str(k) for k,_ in pk)+'|'+','.join(str(x) for _,x in pk)+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{m[o]}' for o in ops)
e=B['observations'][0]['json'];p=e['p'];ex=[]
for b,c in e['calibration']:
    x=1;k=0
    while x!=c:x=x*b%p;k+=1
    ex.append(k)
m2=bytes(pow(t,pow(ex[j%8],-1,65536),p) for j,t in enumerate(e['target']));print(m2,hashlib.sha256(m2).hexdigest()==e['answer_sha256'])
print(a1);fin(14,a1,m2.decode())

# ======================= 15b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from fractions import Fraction as Fr
import sympy
A,B=load(15);e=A['observations'][0]['json'];C=[(x,y,Fr(u),Fr(v)) for x,y,u,v in e['control']];random.seed(1)
def eqs(x,y,u,v):
    return [[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]],[101*u,101*v]
while True:
    s=random.sample(C,4);M=[];b=[]
    for c in s:m,r=eqs(*c);M+=m;b+=r
    Mx=sympy.Matrix(M)
    if Mx.det()==0:continue
    w=list(Mx.LUsolve(sympy.Matrix(b)))
    H=lambda x,y:((w[0]*x+w[1]*y+w[2])/(w[6]*x+w[7]*y+101),(w[3]*x+w[4]*y+w[5])/(w[6]*x+w[7]*y+101))
    good=sum(H(x,y)==(u,v) for x,y,u,v in C)
    if good>=len(C)-5:break
ph=tuple(sympy.Rational(t) for t in e['photograph']);a1=[f'{x},{y}' for x in range(1,12) for y in range(1,12) if H(x,y)==ph];print(a1,hashlib.sha256(a1[0].encode()).hexdigest()==e['answer_sha256'])
a2=scarred(B['observations'][0]['json']);fin(15,a1[0],a2)

# ======================= 16b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(16);a1=congr(A['observations'][0]['json']);a2=prism(B);print(a1,a2);fin(16,a1,a2)

# ======================= 17b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(17);a1=feedback(A['observations'][0]['json']);a2=echo(B);print(a1,a2);fin(17,a1,a2)

# ======================= 18b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(18);a1=mirrors(A);a2=postfix(B['observations'][0]['json']);print(a1,a2);fin(18,a1,a2)

# ======================= 19b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(19);g={o['name']:o['json'] for o in A['observations']};c=g['calibration.json'];q=c['quantum']
pc=Counter(tuple(p['canonical'].index(v) for v in p['sensor_b']) for p in c['feature_pairs'] if len(set(p['canonical']))==8 and sorted(p['canonical'])==sorted(p['sensor_b']));print(pc.most_common(2));perm=pc.most_common(1)[0][0]
G=[]
for gn in c['gain_options']:
    for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1):
        k=sum((gn*x['level']+b)//q*q!=x['reading'] for x in c['gain_calibration'])
        if k<=c['gain_faults']:G.append((k,gn,b))
print(G);_,gn,bi=min(G)
Ar=g['instrument-a.json'];Br=g['instrument-b.json'];X=np.array([[1]+r['features'] for r in Ar['rows']],float);Y=np.array([r['reading'] for r in Ar['rows']],float)
rs=np.random.default_rng(0);models=set()
for _ in range(4000):
    s=rs.choice(len(X),9,replace=False)
    try:w=np.linalg.solve(X[s],Y[s])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6 and abs(w).max()<=27:
        w=w.round();models.add(tuple(int(v) for v in w))
print(len(models))
res=[]
for w in models:
    ba=[r['id'] for r in Ar['rows'] if np.dot(w,[1]+r['features'])!=r['reading']]
    bb=[]
    for r in Br['rows']:
        xc=[0]*8
        for j,k in enumerate(perm):xc[k]=r['features'][j]
        mv=int(np.dot(w,[1]+xc))
        if (gn*mv+bi)//q*q!=r['reading']:bb.append(r['id'])
    res.append((len(ba),len(bb),w,ba,bb))
for r in sorted(res)[:6]:print(r[:3])
sel=[r for r in res if r[0]==Ar['bad_count'] and r[1]==Br['bad_count']];print(len(sel))
_,_,w,ba,bb=sel[0];a1=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{gn},{bi}|'+','.join(sorted(ba+bb))
a2=trellis(B);print(a1,a2);fin(19,a1,a2)

# ======================= 20b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from functools import lru_cache
A,B=load(20);e=A['observations'][0]['json'];J=e['jobs'];C=e['crews'];n=len(J);nc=len(C)
F=e['fees'];IT=e['initial_travel'];TT=e['transfer_time'];TF=e['transfer_fee'];ch=e['travel_charge']
opt=[[] for _ in range(nc)]
for c in range(nc):
    for a in range(n):
        for b in range(n):
            if a==b or F[c][a] is None or F[c][b] is None:continue
            s1=max(J[a]['earliest'],C[c]['ready']+IT[c][a]);f1=s1+J[a]['duration']
            if f1>J[a]['latest_finish']:continue
            s2=max(J[b]['earliest'],f1+TT[a][b]);f2=s2+J[b]['duration']
            if f2>J[b]['latest_finish']:continue
            rig=set()
            if J[a]['equipment']:rig|=set(range(s1,f1))
            if J[b]['equipment']:rig|=set(range(s2,f2))
            opt[c].append((F[c][a]+F[c][b]+TF[a][b]+IT[c][a]*ch,(J[a]['id'],J[b]['id']),(1<<a)|(1<<b),frozenset(rig)))
    opt[c].sort()
FULL=(1<<n)-1
@lru_cache(None)
def h(c,used):
    if c==nc:return 0 if used==FULL else 10**9
    return min([o[0]+h(c+1,used|o[2]) for o in opt[c] if not used&o[2]]+[10**9])
print(h(0,0));best=[10**9,None]
def dfs(c,used,cost,rig,path):
    if cost+h(c,used)>best[0]:return
    if c==nc:
        if (cost,path)<(best[0],best[1] or ((('~',),),)):best[:]=[cost,path]
        return
    for o in opt[c]:
        if used&o[2] or rig&o[3]:continue
        dfs(c+1,used|o[2],cost+o[0],rig|o[3],path+(o[1],))
dfs(0,0,0,frozenset(),())
a1='|'.join(f"{C[i]['id']}:{a}>{b}" for i,(a,b) in enumerate(best[1]))+f'|{best[0]}'
a2=sheared(B);print(a1,a2);fin(20,a1,a2)

# ======================= 21b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(21);e=A['observations'][0]['json'];V=defaultdict(list)
for a,b,h in e['replicates']:V[tuple(sorted((a,b)))].append(h)
D={k:Counter(v).most_common(1)[0] for k,v in V.items()};print(min(x[1] for x in D.values()))
D={k:v[0] for k,v in D.items()};par={l:l for l in e['leaves']}
def f(x):
    while par[x]!=x:x=par[x]
    return x
out=[];mem={l:{l} for l in e['leaves']}
for h in sorted(set(D.values())):
    pr=[k for k,v in D.items() if v==h];roots=set()
    for a,b in pr:
        ra,rb=f(a),f(b)
        if ra!=rb:par[rb]=ra;mem[ra]|=mem.pop(rb);roots.add(ra)
    assert len(roots)==1,(h,roots)
    out.append(f"{h}:"+','.join(sorted(mem[f(pr[0][0])])))
a1=';'.join(out);assert len(out)==len(e['leaves'])-1
e=B['observations'][0]['json'];G=defaultdict(dict)
for p in e['pages']:
    b=bytes.fromhex(p)
    if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'little'):continue
    fid,ix,cnt=struct.unpack('<IBB',b[:6]);G[fid].setdefault(ix,set()).add((cnt,b[6:-4]))
Fr=[]
for fid,v in G.items():
    cnts={c for s in v.values() for c,_ in s}
    for cnt in cnts:
        if not all(any(c==cnt for c,_ in v.get(i,())) for i in range(cnt)):continue
        for combo in itertools.product(*[[d for c,d in v[i] if c==cnt] for i in range(cnt)]):
            f_=b''.join(combo)
            if len(f_)!=38 or zlib.crc32(f_[:-4])!=int.from_bytes(f_[-4:],'little'):continue
            if hashlib.blake2s(f_[:22],digest_size=12).digest()!=f_[22:34]:continue
            Fr.append(f_)
print(len(Fr))
by=defaultdict(list)
for f_ in Fr:by[f_[2:14]].append(f_)
def chain(par,seq,acc):
    if par.hex()==e['terminal']:yield acc
    for f_ in by.get(par,[]):
        if struct.unpack('<H',f_[:2])[0]==seq:yield from chain(f_[22:34],seq+1,acc+f_[14:22])
for s0 in(0,1):
    for m in chain(bytes(12),s0,b''):
        if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a2=m.decode()
print(a1[:200],a2);fin(21,a1,a2)

# ======================= 22b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(22);e=A['observations'][0]['json'];Cs=e['constraints'];N=sorted({x for c in Cs for x in c[:2]});print(len(N),len(Cs));random.seed(1);best=None
for _ in range(3000):
    es=Cs[:];random.shuffle(es);pos={es[0][0]:0};ch=True
    while ch:
        ch=False
        for a,b,d in es:
            if a in pos and b not in pos:pos[b]=pos[a]+d;ch=True
            elif b in pos and a not in pos:pos[a]=pos[b]-d;ch=True
    if len(pos)<len(N):continue
    g=sum(pos[b]-pos[a]==d for a,b,d in Cs)
    if best is None or g>best[0]:best=(g,pos)
print(best[0]);pos=best[1]
for sgn in(1,-1):
    a1=','.join(sorted(N,key=lambda k:sgn*pos[k]))
    if hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256']:break
else:print('nohash')
e=B['observations'][0]['json'];W=e['width'];a2=None
for mm in range(4):
    img={}
    for y,px,m in e['rows']:
        mk=m^17;row=[p^mk if mm&1 else p for p in px]
        if y%2==1 and not mm&2:row=row[::-1]
        if y%2==0 and mm&2:row=row[::-1]
        for x,v in enumerate(row):img[y*W+x]=v
    s=''.join(e['alphabet'][img[i]%32] for i in e['indices'])
    if hashlib.sha256(s.encode()).hexdigest()==e['answer_sha256']:a2=s
print(a1,a2);fin(22,a1,a2)

# ======================= 23b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(23);a1=ghost_int(A['observations'][0]['json'])
g={o['name']:o['json'] for o in B['observations']};rc=g['relative-control.json'];br=g['beacon-ranges.json']
print(Counter((t['a'],t['b']) for t in rc['ties']))
RT=[(pm,sg) for pm in itertools.permutations(range(3)) for sg in itertools.product((1,-1),repeat=3)]
def ap(T,p):(pm,sg),s,t=T;return tuple(sg[i]*s*p[pm[i]]+t[i] for i in range(3))
TF={'F0':(((0,1,2),(1,1,1)),1,(0,0,0))}
while len(TF)<5:
    for t0 in rc['ties']:pass
    prog=False
    for fa in rc['frames']:
        if fa in TF:continue
        C=Counter()
        for t in rc['ties']:
            for x,y,lx,ly in((t['a'],t['b'],'a_local','b_local'),(t['b'],t['a'],'b_local','a_local')):
                if x==fa and y in TF:
                    G=ap(TF[y],t[ly])
                    for r in RT:
                        for s in rc['scales']:
                            q=ap((r,s,(0,0,0)),t[lx]);C[(r,s,tuple(G[i]-q[i] for i in range(3)))]+=1
        if C:
            k,v=C.most_common(1)[0];print(fa,v,C.most_common(2)[1][1]);TF[fa]=k;prog=True
    assert prog
badT=sorted(t['id'] for t in rc['ties'] if ap(TF[t['a']],t['a_local'])!=ap(TF[t['b']],t['b_local']))
S=[(s['id'],np.array(ap(TF[s['frame']],s['local']),float),s['squared_range']) for s in br['stations']];best=None
lo,hi=br['bounds']
for c in itertools.combinations(range(len(S)),4):
    P=[S[i] for i in c];p0,d0=P[0][1],P[0][2]
    M=np.array([2*(p[1]-p0) for p in P[1:]]);y=np.array([d0-p[2]+p[1]@p[1]-p0@p0 for p in P[1:]])
    try:x=np.linalg.solve(M,y)
    except np.linalg.LinAlgError:continue
    if abs(x-x.round()).max()>1e-6:continue
    x=x.round()
    if not all(lo<=v<=hi for v in x):continue
    g_=[s[0] for s in S if ((s[1]-x)**2).sum()==s[2]]
    if len(g_)==br['genuine_ranges']:best=(x,g_);break
x,g_=best;a2=','.join(str(int(v)) for v in x)+'|'+','.join(badT)+'|'+','.join(sorted(s[0] for s in S if s[0] not in g_))
print(a1,a2);fin(23,a1,a2)

# ======================= 24a.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from lib import *
import numpy as np
A,B=load(24);e=B['observations'][0]['json'];d=base64.b64decode(e['image']);mk=bytes.fromhex('9d5352');R=[]
i=d.find(mk)
while i>=0:
    j=i+3
    try:
        sq=struct.unpack('>H',d[j:j+2])[0];nonce=d[j+2:j+6];par=d[j+6:j+22];L=d[j+22];pl=d[j+23:j+23+L];dg=d[j+23+L:j+39+L];cr=d[j+39+L:j+43+L]
        if hashlib.sha256(d[j:j+23+L]).digest()[:16]==dg and zlib.crc32(d[j:j+39+L])==int.from_bytes(cr,'big'):R.append((sq,par,pl,dg))
    except Exception:pass
    i=d.find(mk,i+1)
print(len(R));by=defaultdict(list)
for r in R:by[r[1]].append(r)
def ch(par,acc):
    if par.hex()==e['terminal']:yield acc
    for r in by.get(par,[]):yield from ch(r[3],acc+r[2])
for m in ch(bytes(16),b''):
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:print('A2',m);open('a24_2','wb').write(m)
g={o['name']:o for o in A['observations']};print(g['receiver-card.json'])
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float).reshape(-1,2)
P=wav('pilot.wav');D=P[:,0]-P[:,1];S=P[:,0]+P[:,1];print(len(P))
nz=np.nonzero(abs(D)>0)[0];print(nz[:5],nz[-5:]);
b=np.split(nz,np.nonzero(np.diff(nz)>20)[0]+1);print([(x[0],x[-1],x[-1]-x[0]+1) for x in b])

# ======================= 24b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(24);g={o['name']:o for o in A['observations']};c=g['receiver-card.json']['json']
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float).reshape(-1,2)
R=wav('receiver.wav');D=R[:,0]-R[:,1];print(len(D))
f=1.025;LO=np.array(c['low_nominal_hz'])/f;HI=np.array(c['high_nominal_hz'])/f;F=np.r_[LO,HI]
t=np.arange(len(D));Z=np.array([np.r_[0,np.cumsum(D*np.exp(-2j*np.pi*q*t/8000))] for q in F])
ab=c['alphabet'];ns=6+c['payload_symbols']+7
def sym(a,b):
    m=abs(Z[:,b]-Z[:,a]);return ab[m[:4].argmax()*8+m[4:].argmax()]
def score(a,b):
    m=abs(Z[:,b]-Z[:,a]);return m[:4].max()+m[4:].max()
best=[]
for od in(0,1):
    L=[656 if (i%2==0)!=bool(od) else 820 for i in range(ns)]
    for st in range(0,1001):
        P=st+np.r_[0,np.cumsum(L)]
        if P[-1]>len(D):break
        s=''.join(sym(P[i],P[i+1]) for i in range(6))
        if s==c['sync']:
            m=''.join(sym(P[i],P[i+1]) for i in range(ns));v=0
            for ch in m[-7:]:v=v*32+ab.index(ch)
            if zlib.crc32(m[6:6+48].encode())==v:best.append((st,od,m));break
    if best:break
print(best);a1=best[0][2][6:54];a2=open('a24_2','rb').read().decode();fin(24,a1,a2)

# ======================= 25b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(25);e=A['observations'][0]['json'];J=e['jobs'];nj=len(J);M=e['machines'];best=[10**9,None]
rem=[sum(d for _,d in j) for j in J]
def dfs(nx,jr,mr,seq,ms):
    if len(seq)==3*nj:
        if ms<best[0]:best[:]=[ms,seq[:]]
        return
    lb=max([ms]+[jr[j]+sum(d for _,d in J[j][nx[j]:]) for j in range(nj)])
    mrem=[0]*M
    for j in range(nj):
        for m,d in J[j][nx[j]:]:mrem[m]+=d
    lb=max([lb]+[mr[m]+mrem[m] for m in range(M)])
    if lb>=best[0]:return
    for j in range(nj):
        if nx[j]<3:
            m,d=J[j][nx[j]];s=max(jr[j],mr[m]);f=s+d
            o=(jr[j],mr[m]);jr[j]=f;mr[m]=f;nx[j]+=1;seq.append(j)
            dfs(nx,jr,mr,seq,max(ms,f))
            seq.pop();nx[j]-=1;jr[j],mr[m]=o
dfs([0]*nj,[0]*nj,[0]*M,[],0);a1=f'{best[0]}|'+','.join(map(str,best[1]))
e=B['observations'][0]['json'];G=defaultdict(list)
for sq,k,pv,st,cr in e['rows']:G[sq].append((k,pv,st,cr))
out=b''
for sq in sorted(G):
    rs=G[sq];k,pv,_,cr=rs[0];st=[Counter(r[2][i] for r in rs).most_common(1)[0][0] for i in range(8)]
    p=pv;o=bytearray()
    for s in st:x=s^p^k;o.append(x);p=x
    assert zlib.crc32(bytes(o))==cr;out+=o
print(a1,out,hashlib.sha256(out).hexdigest()==e['answer_sha256']);fin(25,a1,out.decode())

# ======================= 26b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(26);a1=align(A['observations'][0]['json']);a2=tsp(B['observations'][0]['json']);print(a1,a2);fin(26,a1,a2)

# ======================= 27b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(27);a1=causal(A['observations'][0]['json']);a2=bitbus(B['observations'][0]['json']);print(a1,a2);fin(27,a1,a2)

# ======================= 28b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(28);a1=colcipher(A['observations'][0]['json']);a2=textile(B['observations']);print(a1,a2);fin(28,a1,a2)

# ======================= 29b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(29);e=A['observations'][0]['json'];N=e['nodes'];n=len(N)
pc=Counter(tuple(c.index(v) for v in x) for c,x in e['label_calibration'] if sorted(c)==sorted(x));print(pc.most_common(2));perm=pc.most_common(1)[0][0]
P=np.array([t['probe'] for t in e['probe_tests']],float);Mz=np.array([t['measured'] for t in e['probe_tests']],float)
adj=np.zeros((n,n),int);rs=np.random.default_rng(1)
for j in range(n):
    v=perm[j];y=Mz[:,j]
    for _ in range(5000):
        s=rs.choice(len(P),30,replace=False);w,*_=np.linalg.lstsq(P[s],y[s],rcond=None);a=(w>0.5).astype(int);a[v]=0
        if (P@a!=y).sum()<=e['max_corrupt_per_channel']:adj[v]=a;break
    else:print('fail',j)
print((adj==adj.T).all())
a1=','.join(f'{N[i]}>{N[j]}' for i in range(n) for j in range(i+1,n) if adj[i,j])+'|'+','.join(map(str,perm))
a2=nlparity(B['observations'][0]['json']);print(a1);fin(29,a1,a2)

# ======================= 30b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(30);e=A['observations'][0]['json'];T={(s,o):(i,n) for s,i,o,n in e['probes']};q=0;out=''
for o in e['target']:i,q=T[q,o];out+=str(i)
print(out,hashlib.sha256(out.encode()).hexdigest()==e['answer_sha256']);fin(30,out,vault(B))

# ======================= 31b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(31);e=A['observations'][0]['json'];W=e['width'];Pr=e['probes'];model=[]
def gf(rows):  # rows: (mask,b) -> solution or None
    pv={}
    for m,b in rows:
        for q in sorted(pv,reverse=True):
            if m>>q&1:m^=pv[q][0];b^=pv[q][1]
        if m:pv[m.bit_length()-1]=(m,b)
        elif b:return None
    s=0
    for q in sorted(pv):
        m,b=pv[q]
        if ((m&s).bit_count()&1)^b:s|=1<<q
    return s
for i in range(W):
    pairs=list(itertools.combinations(range(i),2)) if i>=2 else [None];sols=[]
    for pr in pairs:
        rows=[]
        for x,y in Pr:
            t=(y>>i&1)^(x>>i&1)
            if pr:t^=(x>>pr[0]&1)&(x>>pr[1]&1)
            rows.append(((x&((1<<i)-1))|(1<<i),t))  # bit i as constant
        s=gf(rows)
        if s is not None:sols.append((pr,s))
    assert len(sols)==1,(i,len(sols));model.append(sols[0])
def inv(y):
    x=0
    for i,(pr,s) in enumerate(model):
        b=(y>>i&1)^(s>>i&1)^((x&s&((1<<i)-1)).bit_count()&1)
        if pr:b^=(x>>pr[0]&1)&(x>>pr[1]&1)
        x|=b<<i
    return x
a1=b''.join(inv(t).to_bytes(3,'little') for t in e['target']).rstrip(b'\0');print(a1,hashlib.sha256(a1).hexdigest()==e['answer_sha256'])
e=B['observations'][0]['json'];W=e['width'];MK=(1<<W)-1
def F(B,r):
    o=0
    for i in range(W):
        l=B>>((i-1)%W)&1;c=B>>i&1;rr=B>>((i+1)%W)&1
        o|=(r>>(4*l+2*c+rr)&1)<<i
    return o
def rotl(x,k):k%=W;return ((x>>k)|(x<<(W-k)))&MK   # left rotation in cell order (bit0 leftmost): cell i <- cell i+k
sol=[]
for r in range(256):
    ok=True;rot=None
    for c in e['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']):a,b=b,a^F(b,r)
        ks=[k for k in range(W) if (rotl(a,k),rotl(b,k))==tuple(c['exported'])] if rot is None else ([rot] if (rotl(a,rot),rotl(b,rot))==tuple(c['exported']) else [])
        if not ks:ok=False;break
        rot=ks[0]
    if ok:sol.append((r,rot))
print(sol);r,k=sol[0];a,b=[rotl(v,-k) for v in e['exported_terminal']]
for _ in range(e['main_steps']):a,b=b^F(a,r),a
a2=f'{r},{k},{a},{b}';fin(31,a1.decode(),a2)

# ======================= 32b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(32);a1=carrier(A);e=B['observations'][0]['json']
q={x:a for x,a,b in e['probes']};r={x:b for x,a,b in e['probes']};qi={v:k for k,v in q.items()};p={y:r[qi[y]] for y in q};pi={v:k for k,v in p.items()}
a2=','.join(str(pi[t]) for t in e['target']);print(a1,a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']);fin(32,a1,a2)

# ======================= 33b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(33);a1=partition(A['observations'][0]['json']);e=B['observations'][0]['json'];p=e['p'];X=dict(e['lane_calibration'])
for si,li in((0,1),(1,0)):
    G=defaultdict(list)
    for pk in e['packets']:G[pk[si]].append((X[pk[li]],pk[2]))
    out=b'';ok=True
    for s in sorted(G):
        pts=G[s];c,N=solve([[pow(x,i,p) for i in range(6)] for x,y in pts],[y for x,y in pts],p)
        if c is None or N:ok=False;break
        out+=bytes(c)
    if ok:print(si,out,hashlib.sha256(out).hexdigest()==e['answer_sha256']);a2=out.decode()
fin(33,a1,a2)

# ======================= 34b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(34);g={o['name']:o['json'] for o in A['observations']};H=g['headers.json']
off={m:Counter(c['trusted']-c['raw'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0] for m in('amber','obsidian')};print(off)
am=[(f['raw_time']+off['amber'],f['fragment']) for f in g['amber.json']['fragments']];ob=[(f['raw_time']+off['obsidian'],f['fragment']) for f in g['obsidian.json']['fragments']]
V=[]
for h in H['headers']:
    A1=[f for t,f in am if abs(t-h['time'])<=2];O1=[f for t,f in ob if abs(t-h['time'])<=2]
    for a in A1:
        for o in O1:
            pl=a+o
            if hashlib.sha256(f"{h['id']}|{h['sequence']}|{h['time']}|{pl}|{h['parent']}".encode()).hexdigest()==h['digest']:V.append((h,pl))
print(len(V));by=defaultdict(list)
for h,pl in V:by[h['parent'],h['sequence']].append((h,pl))
sols=[]
def rec(par,seq,acc):
    if seq==H['records']:
        if par==H['terminal']:sols.append(acc)
        return
    for h,pl in by.get((par,seq),[]):rec(h['digest'],seq+1,acc+[(h['id'],pl)])
rec(H['genesis'],0,[]);print(len(sols));s=sols[0]
a1=','.join(i for i,_ in s)+'|'+hashlib.sha256(''.join(p for _,p in s).encode()).hexdigest()
e=B['observations'][0]['json'];p=e['p'];Pr=e['probes'];random.seed(1);W=[]
for k in range(6):
    while True:
        t=random.sample(Pr,7);w,N=solve([x+[1] for x,y in t],[y[k] for x,y in t],p)
        if w is None or N:continue
        if sum((sum(a*b for a,b in zip(w,x+[1]))-y[k])%p!=0 for x,y in Pr)<=5:W.append(w);break
o=[]
for y in e['target']:
    z,N=solve([w[:6] for w in W],[v-w[6] for v,w in zip(y,W)],p);o+=z
a2=bytes(o).rstrip(b'\0');print(a2,hashlib.sha256(a2).hexdigest()==e['answer_sha256']);fin(34,a1,a2.decode())

# ======================= 35a.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from lib import *
A,B=load(35);e=B['observations'][0]['json']
T={'um':'present','ak':'past','es':'future'}
def parse(u):
    w=u.split();roles={}
    for x in w:
        if x.startswith('qu'):roles['s']=x[2:]
        elif x.startswith('za'):roles['o']=x[2:]
        else:roles['v']=x[:-2];roles['t']=T[x[-2:]]
    return roles
N=defaultdict(Counter);Vb=defaultdict(Counter);bad=0
for x in e['examples']:
    r=parse(x['utterance']);g=x['gloss']
    if r['t']!=g[5]:bad+=1
    for form,(n,num) in((r['s'],(g[0],g[1])),(r['o'],(g[3],g[4]))):
        N[form][(n,num)]+=1
    Vb[r['v']][g[2]]+=1
print('tense mismatch',bad)
amb={k:v for k,v in N.items() if len(v)>1};print(len(N),len(amb),list(amb.items())[:10])
print({k:v for k,v in Vb.items() if len(v)>1 or True})
for q in e['queries']:
    r=parse(q);print(q,r, N.get(r['s']),N.get(r['o']),Vb.get(r['v']))
def best(c):return [k for k,_ in c.most_common() if '?' not in k][0]
out=[]
for q in e['queries']:
    r=parse(q);s=best(N[r['s']]);o=best(N[r['o']]);v=[k for k,_ in Vb[r['v']].most_common() if k!='?'][0]
    out.append('-'.join([s[0],s[1],v,o[0],o[1],r['t']]))
a2='|'.join(out)
rows=A['observations'][0]['json']['rows'];R=[]
for p,S,P,a,b,qt,ct in rows:
    c=[v for v in range(p) if (v*v-S*v+P)%p==0 and (a*v*v+b*v)%p==qt and (v**3+3*v+5)%p==ct];assert len(c)==1;R.append((p,c[0]))
M=prod(p for p,_ in R);x=sum(v*(M//p)*pow(M//p,-1,p) for p,v in R)%M;print(x<2**105,hashlib.sha256(str(x).encode()).hexdigest()==A['observations'][0]['json']['answer_sha256'])
from fin import fin;fin(35,str(x),a2)

# ======================= 36b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
sys.setrecursionlimit(100000)
A,B=load(36);g={o['name']:o['json'] for o in A['observations']};S=g['short-reads.json'];K=S['k'];L=S['length']
rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
c=Counter(S['reads']);can=Counter()
for r,n in c.items():can[min(r,rc(r))]+=n
mult={k:round(v/S['nominal_depth']) for k,v in can.items() if round(v/S['nominal_depth'])>0}
print(sum(mult.values()),L,Counter(mult.values()))
# oriented multiplicity dict
M=Counter()
for k,m in mult.items():M[k]+=m
def take(km):
    k=min(km,rc(km));return k
anc=S['anchor'];assert take(anc) in mult
pref=defaultdict(list)
for k in mult:
    for o in {k,rc(k)}:pref[o[:-1]].append(o)
br=g['paired-reads.json']['bridges'];sols=[]
def check(seq):
    s2=seq+seq[:K+100]
    for b in br:
        d=b['start_distance'];ok=False
        for l,r in((b['left'],b['right']),(rc(b['right']),rc(b['left']))):
            for i in range(L):
                if s2[i:i+K]==l and s2[(i+d)%L:(i+d)%L+K]==r:ok=True;break
            if ok:break
        if not ok:return False
    return True
rem=dict(mult);seq=list(anc);rem[take(anc)]-=1;cnt=[0]
def dfs():
    if len(sols)>3 or cnt[0]>2000000:return
    cnt[0]+=1
    if len(seq)==L:
        s=''.join(seq)
        # closure: remaining windows wrapping
        s2=s+s[:K-1];need=Counter(take(s2[i:i+K]) for i in range(L))
        if all(need[k]==v for k,v in mult.items()) and len(need)==len(mult) and check(s):sols.append(s)
        return
    suf=''.join(seq[-(K-1):])
    for nx in sorted(set(pref[suf])):
        t=take(nx)
        if rem.get(t,0)>0:
            rem[t]-=1;seq.append(nx[-1]);dfs();seq.pop();rem[t]+=1
dfs();print(len(sols),cnt[0]);a1=sols[0]
e=B['observations'][0]['json'];I=e['impulses'];n=len(I)
import numpy as np
rg=lambda k:np.arange(e[k][0],e[k][1]+1)
X0,V0,D=[q.ravel() for q in np.meshgrid(rg('initial_x_bounds'),rg('initial_v_bounds'),rg('divisors'),indexing='ij')]
x,v=X0.copy(),V0.copy()
for t in range(n):v=v+I[t]-x//D;x=x+v
ok=(x==e['final_position'])&(v>=e['final_velocity_bounds'][0])&(v<=e['final_velocity_bounds'][1]);X0,V0,D,vf=X0[ok],V0[ok],D[ok],v[ok]
x,v=X0.copy(),V0.copy();H=[x]
for t in range(n):v=v+I[t]-x//D;x=x+v;H.append(x)
H=np.array(H).T;R=e['readings'];res=[]
for k in rg('clock_shifts'):
    q=[r for r in R if 0<=r["tick"]+k+1<=n];ix=[r["tick"]+k+1 for r in q];s=np.array([r['sensor'] for r in q])
    for gg in e['gain_options']:
        b=s-gg*H[:,ix];b.sort(1);w=len(R)-e['corrupt_count']-2
        hit=(b[:,w-1:]==b[:,:b.shape[1]-w+1])
        for i in np.nonzero(hit.any(1))[0]:
            bi=int(b[i][hit[i].argmax()]);bad=[r['tick'] for r in R if r not in q or r['sensor']!=gg*H[i,r["tick"]+k+1]+bi]
            res.append((len(bad),(int(X0[i]),int(V0[i]),int(D[i]),int(vf[i]),int(k),gg,bi),sorted(bad)))
res.sort();print(res[:3])
for r in res[:4]:
    a2=','.join(map(str,r[1]))+'|'+','.join(map(str,r[2]))
    if unlock(37,[a1,a2]):fin(36,a1,a2);break
else:print('fail',len(sols))

# ======================= 37b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(37);e=A['observations'][0]['json'];bs=e['bases'];n=len(bs)
def dig(x):
    o=[]
    for b in bs:o.append(x%b);x//=b
    return o
cand=[set(range(n)) for _ in range(n)]
for v,ex in e['probes']:
    d=dig(v)
    for j in range(n):cand[j]={k for k in cand[j] if d[k]==ex[j]}
print([sorted(c) for c in cand])
# assignment
for pm in itertools.product(*[sorted(c) for c in cand]):
    if len(set(pm))==n:
        d=[0]*n
        for j,k in enumerate(pm):d[k]=e['target'][j]
        x=0
        for k in reversed(range(n)):x=x*bs[k]+d[k]
        if hashlib.sha256(str(x).encode()).hexdigest()==e['answer_sha256']:a1=str(x);break
e=B['observations'][0]['json'];W=e['weights'];N=len(W);h=N//2
def side(idx):
    D=defaultdict(list)
    for m in range(1<<len(idx)):
        s=c=0;k=0
        for t,i in enumerate(idx):
            if m>>t&1:s+=W[i];c+=(i+1)**3;k+=1
        D[(k,s,c)].append(m)
    return D
L=side(range(h));Rr=side(range(h,N));sol=[]
for (k,s,c),ms in L.items():
    key=(15-k,e['sum']-s,e['check']-c)
    for m2 in Rr.get(key,[]):
        for m in ms:sol.append(sorted([i for i in range(h) if m>>i&1]+[h+i for i in range(N-h) if m2>>i&1]))
for s in sol:
    a2=','.join(map(str,s))
    if hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']:break
print(a1,a2);fin(37,a1,a2)

# ======================= 38b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(38);e=A['observations'][0]['json'];F=[(f['tick'],[tuple(p) for p in f['points']]) for f in e['frames']]
S=[set(p) for _,p in F];sol=set();x0=tuple(e['anchored_position'])
(t1,P1)=F[1];(t2,P2)=F[-1]
for p in P1:
    for q in P2:
        r=[]
        for o in(0,1):
            A_,B_=t1,t1*(t1-1)//2;C_,D_=t2,t2*(t2-1)//2;d=A_*D_-B_*C_
            u,w=p[o]-x0[o],q[o]-x0[o];v,a=u*D_-B_*w,A_*w-C_*u
            if v%d or a%d:break
            r.append((v//d,a//d))
        else:
            (vx,ax),(vy,ay)=r
            if not all(-20<=z<=20 for z in(vx,vy)) or not all(-3<=z<=3 for z in(ax,ay)):continue
            pts=[(x0[0]+vx*t+ax*t*(t-1)//2,x0[1]+vy*t+ay*t*(t-1)//2) for t,_ in F]
            if all(z in s for z,s in zip(pts,S)):sol.add((x0+(vx,vy,ax,ay),tuple(pts)))
print(len(sol));(s,p),=sol;a1=','.join(map(str,s))+'|'+';'.join(f'{x},{y}' for x,y in p)
O=B['observations'];card=O[0]['json'];P=card['field'];d=card['degree'];G=defaultdict(list)
for o in O[1:]:
    b=base64.b64decode(o['base64']);tag=b[:10];x=b[10];vals=struct.unpack('>20H',b[11:51]);G[tag].append((o['name'].split('/')[-1][:-4],x,vals))
bad=[];chunks={}
for tag,sh in G.items():
    found=None
    for drop in itertools.combinations(range(len(sh)),2):
        keep=[s for i,s in enumerate(sh) if i not in drop];co=[]
        for c in range(20):
            w,N=solve([[pow(s[1],i,P) for i in range(d+1)] for s in keep],[s[2][c] for s in keep],P)
            if w is None:break
            co.append(w)
        else:found=(drop,co);break
    drop,co=found;bad+=[sh[i][0] for i in drop]
    data=bytes(co[c][r] for r in range(d+1) for c in range(20))
    idx,ln=data[0],data[1];txt=data[2:2+ln];cr=data[2+ln:6+ln]
    assert zlib.crc32(data[:2+ln])==int.from_bytes(cr,'big');chunks[idx]=txt.decode()
a2=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad));print(a1[:80],a2);fin(38,a1,a2)

# ======================= 39b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(39);e=A['observations'][0]['json'];p=e['p'];Pr=e['probes'];random.seed(1)
def mob(m,x):
    a,b,c,d=m
    if x==p:return a*pow(c,-1,p)%p if c%p else p
    den=(c*x+d)%p
    return p if den==0 else (a*x+b)*pow(den,-1,p)%p
while True:
    t=random.sample(Pr,3);w,N=solve([[x,1,-y*x%p,-y%p] for x,y in t],[0,0,0],p)
    # homogeneous: use nullspace
    if not N:continue
    m=N[0]
    if (m[0]*m[3]-m[1]*m[2])%p==0:continue
    if sum(mob(m,x)!=y for x,y in Pr)<=9:break
a,b,c,d=m;mi=(d,-b%p,-c%p,a)
a1=bytes(mob(mi,y) for y in e['target']);print(a1,hashlib.sha256(a1).hexdigest()==e['answer_sha256'])
fin(39,a1.decode(),binlattice(B['observations'][0]['json']))

# ======================= 40b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(40);a1=spectrum(A['observations']);a2=quadrature(B['observations'][0]['json']);print(a1,a2);fin(40,a1,a2)

# ======================= 41b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from math import comb
A,B=load(41);e=A['observations'][0]['json'];p=e['p'];Pr=e['probes']
(s0,i0,t0),(s1,i1,t1)=Pr[0],Pr[1];w,N=solve([[s0,i0],[s1,i1]],[t0,t1],p);a,b=w
assert all((a*s+b*i)%p==t for s,i,t in Pr)
S=e['terminal']
for x in reversed(e['inputs']):S=(S-b*x)*pow(a,-1,p)%p
a1=str(S);print(hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
e=B['observations'][0]['json'];n=e['size']
def opts(c):
    r=c['runs'];nn=[i for i,v in enumerate(r) if v is None];rem=c['total']-sum(v for v in r if v)
    if not nn:return [r]
    o=[]
    def rec(k,left,cur):
        if k==len(nn)-1:
            if left>=1:cur=cur+[left];rr=r[:]
            else:return
            for i,v in zip(nn,cur):rr[i]=v
            o.append(rr);return
        for v in range(1,left):rec(k+1,left-v,cur+[v])
    rec(0,rem,[]);return o
def place(runs):
    out=[]
    def rec(i,pos,m):
        if i==len(runs):out.append(m);return
        need=sum(runs[i:])+len(runs)-i-1
        for s in range(pos,n-need+1):
            rec(i+1,s+runs[i]+1,m|(((1<<runs[i])-1)<<s))
    rec(0,0,0);return out
def lineset(c):
    s=set()
    for r in opts(c):s.update(place(r))
    return list(s)
Rw=[lineset(c) for c in e['rows']];Cl=[lineset(c) for c in e['columns']];print(max(map(len,Rw)),max(map(len,Cl)))
FULL=(1<<n)-1
def propagate(Rw,Cl):
    ch=True
    while ch:
        ch=False
        for it in range(2):
            L,O=(Rw,Cl) if it==0 else (Cl,Rw)
            for i in range(n):
                if not L[i]:return False
                on=FULL;off=FULL
                for m in L[i]:on&=m;off&=~m
                for j in range(n):
                    if on>>j&1:
                        k=len(O[j]);O[j]=[m for m in O[j] if m>>i&1]
                        if len(O[j])!=k:ch=True
                    elif off>>j&1:
                        k=len(O[j]);O[j]=[m for m in O[j] if not m>>i&1]
                        if len(O[j])!=k:ch=True
    return True
sols=[]
def check(Rw):
    g=[Rw[i][0] for i in range(n)];h=n//2
    q=[sum(bin(g[i]&((1<<h)-1)).count('1') for i in range(h)),sum(bin(g[i]>>h).count('1') for i in range(h)),sum(bin(g[i]&((1<<h)-1)).count('1') for i in range(h,n)),sum(bin(g[i]>>h).count('1') for i in range(h,n))]
    d=[sum(g[i]>>i&1 for i in range(n)),sum(g[i]>>(n-1-i)&1 for i in range(n))]
    return q==e['quadrants'] and d==e['diagonals']
def solve_(Rw,Cl):
    if len(sols)>2:return
    Rw=[l[:] for l in Rw];Cl=[l[:] for l in Cl]
    if not propagate(Rw,Cl):return
    if all(len(l)==1 for l in Rw):
        if check(Rw):sols.append([l[0] for l in Rw])
        return
    i=min((k for k in range(n) if len(Rw[k])>1),key=lambda k:len(Rw[k]))
    for m in Rw[i]:
        R2=Rw[:];R2[i]=[m];solve_(R2,Cl)
solve_(Rw,Cl);print(len(sols))
g=sols[0];a2=''.join(str(g[i]>>j&1) for i in range(n) for j in range(n));fin(41,a1,a2)

# ======================= 42b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(42);g={o['name']:o['json'] for o in A['observations']};bal=g['balances.json'];cl=g['clearing.json'];me=g['merchant.json']
def dedup(L):
    d={}
    for x in L:
        k=x['id']
        if k in d and d[k]!=x:print('conflict',k)
        d.setdefault(k,x)
    return list(d.values())
P=dedup(me['events']);C=dedup(cl['credits']);Rf=dedup(me['refunds']);print(len(P),len(C),len(Rf),len(me['events']),len(cl['credits']),len(me['refunds']))
off={t:Counter(c['raw']-c['trusted'] for c in cl['clock_calibration'] if c['terminal']==t).most_common(1)[0][0] for t in {c['terminal'] for c in cl['clock_calibration']}}
def conv(a,r):n,d=cl['rates'][r];return (2*n*a+d)//(2*d)
gp=defaultdict(list);gc=defaultdict(list)
for p in P:gp[(p['terminal'],p['auth'],p['rate'],conv(p['minor'],p['rate']))].append(p)
for c in C:gc[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append(c)
match={};miss=0
for k,ps in gp.items():
    cs=sorted(gc.get(k,[]),key=lambda c:(c['raw_time']-off[c['terminal']],c['id']));ps=sorted(ps,key=lambda p:(p['time'],p['id']))
    if len(cs)!=len(ps):miss+=1;print('count',k,len(ps),len(cs));continue
    for p,c in zip(ps,cs):
        if c['raw_time']-off[c['terminal']]-p['time'] not in(0,1):print('time',p,c)
        match[p['id']]=c
print(len(match),miss)
B_=dict(bal['opening']);Pd={p['id']:p for p in P}
for p in P:
    c=match[p['id']];B_[p['source']]-=p['minor'];B_[c['destination']]+=c['settled_minor']
for r in Rf:
    p=Pd[r['payment']];c=match[p['id']];B_[p['source']]+=r['minor'];B_[c['destination']]-=conv(r['minor'],p['rate'])
diff={k:bal['reported_close'][k]-B_[k] for k in B_ if bal['reported_close'][k]!=B_[k]};print(len(diff))
a1=','.join(f'{k}:{v}' for k,v in sorted(diff.items()));a2=echoes(B['observations']);print(a1);fin(42,a1,a2)

# ======================= 43b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(43);a1=unglossed(A);a2=phasemesh(B['observations'][0]['json']);fin(43,a1,a2)

# ======================= 44b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(44);a1=steg8(A['observations'][0]['json']);e=B['observations'][0]['json']
for fmt in('{X}({t})','{X}(0)','{X}'):
    a2=cyk(e,fmt)
    if unlock(45,[a1,a2]):print(fmt);fin(44,a1,a2);break
else:print('fail',a1,a2)

# ======================= 45b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from fractions import Fraction as Fr
from math import isqrt
A,B=load(45);e=A['observations'][0]['json'];C={}
for ch in {t[0] for t in e['tie_points']}:
    T=[(u,l) for c,u,l in e['tie_points'] if c==ch];cnt=Counter()
    for (u1,l1),(u2,l2),(u3,l3) in itertools.combinations(T,3):
        try:
            d1=Fr(l2-l1,u2-u1);d2=Fr(l3-l2,u3-u2);a=(d2-d1)/(u3-u1);b=d1-a*(u1+u2);c=l1-a*u1*u1-b*u1
        except ZeroDivisionError:continue
        if a>0 and a.denominator==b.denominator==c.denominator==1:cnt[(int(a),int(b),int(c))]+=1
    C[ch]=cnt.most_common(1)[0][0]
out=[]
for ch,l in e['targets']:
    a,b,c=C[ch];D=b*b-4*a*(c-l);r=isqrt(D);s=[t for t in {(-b+r)//(2*a),(-b-r)//(2*a)} for t in range(t-2,t+3) if 0<=t<100000 and a*t*t+b*t+c==l]
    s=set(s);assert len(s)==1,s;out.append(s.pop())
a1=','.join(map(str,out));print(hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
fin(45,a1,press(B['observations'][0]['json']))

# ======================= 46b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(46);e=A['observations'][0]['json'];I=e['items'];cls=defaultdict(list)
for it in I:cls[it['class']].append(it)
ks=sorted(cls);print({k:len(v) for k,v in cls.items()})
def combos(group):
    res=[((0,0),())]
    for k in group:
        new=[]
        for c in itertools.combinations(cls[k],e['class_counts'][k-min(ks)] if min(ks)>0 else e['class_counts'][k]):
            sm=sum(x['mass'] for x in c);sf=sum(x['flux'] for x in c);ids=tuple(x['id'] for x in c)
            for (m,f),i in res:new.append(((m+sm,f+sf),i+ids))
        res=new
    return res
L=combos(ks[:2]);R=defaultdict(list)
for (m,f),i in combos(ks[2:]):R[(m,f)].append(i)
sol=[sorted(i+j) for (m,f),i in L for j in R.get((e['total_mass']-m,e['total_flux']-f),[])];print(len(sol))
fin(46,','.join(sol[0]),scans(B['observations'][0]['json']))

# ======================= 47b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(47);e=A['observations'][0]['json'];a1=None
for hi in(1,0):
    sp=(lambda w:(w>>4,w&15)) if hi else (lambda w:(w&15,w>>4))
    jn=(lambda L,R:L<<4|R) if hi else (lambda L,R:R<<4|L)
    F={};G={};ok=True
    for x,y in e['probes']:
        L,R=sp(x);L2,R2=sp(y)
        if F.setdefault(R,L^L2)!=L^L2 or G.setdefault(L2,R^R2)!=R^R2:ok=False
    if not ok:continue
    try:
        m=bytes(jn(L2^F[R2^G[L2]],R2^G[L2]) for L2,R2 in map(sp,e['target']))
    except KeyError as k:print('missing',k);continue
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a1=m.decode()
print(a1);fin(47,a1,knap3(B['observations'][0]['json']))

# ======================= 48b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(48);fin(48,phasemesh(A['observations'][0]['json']),serpentine(B['observations'][0]['json']))

# ======================= 49b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(49);fin(49,trellis(A),projective(B['observations'][0]['json']))

# ======================= 50b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(50);fin(50,ghostcoupled(A),logbook(B))

# ======================= 51b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(51);fin(51,unglossed(A),cargo(B['observations'][0]['json']))

# ======================= 52b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(52);fin(52,ghost_int(A['observations'][0]['json']),fragpool(B['observations'][0]['json']))

# ======================= 53b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(53);fin(53,congr(A['observations'][0]['json']),qap(B['observations'][0]['json']))

# ======================= 54b.py =======================
import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(54);fin(54,ledger(A),adjpow(B['observations'][0]['json']))
