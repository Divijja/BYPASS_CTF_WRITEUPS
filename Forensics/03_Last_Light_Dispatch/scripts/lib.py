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
