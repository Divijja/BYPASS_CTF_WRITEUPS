import json,itertools
S={}
def solver(n):
    def f(g): S[n]=g; return g
    return f
@solver("Sable Grammar: Fractured Dialects")
def sable(o):
    j=o["parallel-corpus.json"]
    TN={"um":"present","ak":"past","es":"future"}
    def parse(u):
        r={}
        for w in u.split():
            if w[-2:] in TN: r["V"]=w[:-2];r["T"]=TN[w[-2:]]
            else:
                role={"qu":"S","za":"O"}[w[:2]]
                body=w[2:]
                form=body[:-3] if body.endswith("vor") else body
                num="one" if body.endswith("il") else "many"
                if body.endswith("il"): form=body[:-2]
                r[role]=(body,num)
        assert len(r)==4,(u,r)
        return r
    def key(b):
        if b.endswith("il"): return ("reg",b[:-2])
        if b.endswith("vor"): return ("reg",b[:-3])
        assert b.endswith("or"),b
        return ("irr",b[:-2])
    N={};V={}
    for e in j["examples"]:
        p=parse(e["utterance"]);s,sn,v,obj,on,t=e["gloss"]
        assert p["T"]==t and p["S"][1]==sn and p["O"][1]==on,(e,p)
        for tab,k,g in ((N,key(p["S"][0]),s),(N,key(p["O"][0]),obj),(V,p["V"],v)):
            if g!="?": tab.setdefault(k,set()).add(g)
    assert all(len(x)==1 for x in list(N.values())+list(V.values())),"conflict"
    g=lambda t,k:next(iter(t[k]))
    out=[]
    for q in j["queries"]:
        u=q if isinstance(q,str) else q["utterance"]
        p=parse(u)
        out.append("-".join([g(N,key(p["S"][0])),p["S"][1],g(V,p["V"]),g(N,key(p["O"][0])),p["O"][1],p["T"]]))
    return "|".join(out)
@solver("Mutual Preference")
def mutual(o):
    j=o["preferences.json"];L,R,C=j["left_preferences"],j["right_preferences"],j["costs"]
    lr=[{x:i for i,x in enumerate(p)} for p in L];rr=[{x:i for i,x in enumerate(p)} for p in R]
    best=None
    for m in itertools.permutations(range(9)):
        inv=[0]*9
        for i,x in enumerate(m): inv[x]=i
        if all(not(rr[b][a]<rr[b][inv[b]]) for a in range(9) for b in L[a][:lr[a][m[a]]]):
            v=(sum(C[i][m[i]] for i in range(9)),m)
            if best is None or v<best: best=v
    return f"{best[0]}|"+",".join(map(str,best[1]))
from functools import lru_cache
import heapq
@solver("Polyform Foundry")
def foundry(o):
    j=o["foundry.json"];W,H=j["width"],j["height"]
    free={(x,y) for x in range(W) for y in range(H)}-{tuple(h) for h in j["holes"]}
    pl={}
    for pid,cells in j["pieces"].items():
        vs=set()
        for sw in (0,1):
            for sx in (1,-1):
                for sy in (1,-1):
                    t=[((y if sw else x)*sx,(x if sw else y)*sy) for x,y in cells]
                    mx=min(a for a,b in t);my=min(b for a,b in t)
                    vs.add(frozenset((a-mx,b-my) for a,b in t))
        an=tuple(j["anchors"][pid]);opts=[]
        for v in vs:
            for dx in range(W):
                for dy in range(H):
                    c=frozenset((a+dx,b+dy) for a,b in v)
                    if c<=free and an in c and c not in opts: opts.append(c)
        pl[pid]=opts
    anchors={p:tuple(a) for p,a in j["anchors"].items()}
    sols=[]
    def rec(left,cov,cur):
        if len(sols)>1: return
        if not left:
            if cov==free: sols.append(dict(cur))
            return
        cand={p:[c for c in pl[p] if not c&cov and not any(anchors[q] in c for q in left if q!=p)] for p in left}
        p=min(cand,key=lambda k:len(cand[k]));ch=[(p,c) for c in cand[p]]
        cells={}
        for q,cs in cand.items():
            for c in cs:
                for x in c: cells.setdefault(x,[]).append((q,c))
        for x in free-cov:
            l=cells.get(x,[])
            if len(l)<len(ch): ch=l
        for q,c in ch:
            cur[q]=c;rec(left-{q},cov|c,cur);del cur[q]
    rec(frozenset(pl),frozenset(),{})
    assert len(sols)==1,len(sols)
    return "|".join(p+":"+",".join(f"{x}.{y}" for x,y in sorted(sols[0][p],key=lambda c:(c[1],c[0]))) for p in sorted(pl))
@solver("Single-Pass Itinerary")
def itin(o):
    j=o["itinerary.json"];C=j["costs"];n=len(C);end=n-1
    need=[0]*n
    for a,b in j["precedence"]: need[b]|=1<<a
    @lru_cache(None)
    def f(u,m):
        if u==end: return (0,()) if m==(1<<n)-1 else None
        best=None
        for v in range(n):
            if not m>>v&1 and C[u][v] is not None and need[v]&m==need[v]:
                r=f(v,m|1<<v)
                if r:
                    x=(C[u][v]+r[0],(v,)+r[1])
                    if best is None or x<best: best=x
        return best
    r=f(0,1)
    return f"{r[0]}|"+",".join(map(str,(0,)+r[1]))
@solver("Sequence Alignment")
def seqal(o):
    j=o["alignment.json"];a,b=j["first"],j["second"];n,m=len(a),len(b)
    T={}
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            c=[(0,"")] if i==n and k==m else []
            if i<n: s=T[i+1,k];c.append((j["deletion"][a[i]]+s[0],"D"+s[1]))
            if k<m: s=T[i,k+1];c.append((j["insertion"][b[k]]+s[0],"I"+s[1]))
            if i<n and k<m: s=T[i+1,k+1];c.append((j["substitution"][a[i]][b[k]]+s[0],"M"+s[1]))
            T[i,k]=min(c)
    return f"{T[0,0][0]}|{T[0,0][1]}"
@solver("Coupled Placement")
def place(o):
    j=o["placement.json"];D,P,I=j["distance"],j["placement"],j["interaction"];n=len(P)
    best=[10**18,None,0]
    md=min(D[a][b] for a in range(n) for b in range(n) if a!=b)
    order=sorted(range(n),key=lambda i:-sum(I[i]))
    pos={}
    def bound(k,used):
        t=0
        for i in order[k:]:
            vals=[P[i][s]+sum(I[i][q]*D[s][t_] for q,t_ in pos.items()) for s in range(n) if s not in used and P[i][s] is not None]
            if not vals: return 10**18
            t+=min(vals)
        rest=order[k:]
        t+=md*sum(I[a][b] for x,a in enumerate(rest) for b in rest[x+1:])
        return t
    def rec(k,used,cost):
        if k==n:
            v=tuple(pos[i] for i in range(n))
            if cost<best[0]: best[:]=[cost,v,1]
            elif cost==best[0]: best[2]+=1
            return
        i=order[k]
        cand=[]
        for s in range(n):
            if s in used or P[i][s] is None: continue
            c=cost+P[i][s]+sum(I[i][q]*D[s][t] for q,t in pos.items())
            pos[i]=s;used.add(s)
            lb=c+bound(k+1,used)
            del pos[i];used.remove(s)
            cand.append((lb,c,s))
        for lb,c,s in sorted(cand):
            if lb>best[0]: break
            pos[i]=s;used.add(s);rec(k+1,used,c);del pos[i];used.remove(s)
    rec(0,set(),0)
    assert best[2]==1
    return ",".join(map(str,best[1]))+f"|{best[0]}"
@solver("Postfix Scriptorium")
def postfix(o):
    j=o["experiments.json"]
    fn={"ADD":lambda a,b:(a+b)%256,"SUB":lambda a,b:(a-b)%256,"MUL":lambda a,b:(a*b)%256,"XOR":lambda a,b:a^b,
        "ROL":lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,"MIX":lambda a,b:(3*a+5*b)%256}
    def ev(e,m):
        s=[]
        for t in e:
            if isinstance(t,str): b=s.pop();a=s.pop();s.append(fn[m[t]](a,b))
            else: s.append(t)
        return s[0]
    ok=[]
    for p in itertools.permutations(fn):
        m=dict(zip(j["operators"],p))
        if sum(ev(c["expression"],m)!=c["result"] for c in j["calibration"])==j["faults"]: ok.append(m)
    assert len(ok)==1,len(ok)
    m=ok[0]
    return "".join(chr(ev(e,m)) for e in j["program"])+"|"+",".join(f"{k}:{m[k]}" for k in sorted(m))
@solver("Cipher Cages")
def cages(o):
    j=o["cages.json"];G=[0]*64
    for c,v in j["givens"]: G[c]=v
    cg=[[] for _ in range(64)]
    for k in j["cages"]:
        for c in k["cells"]: cg[c].append(k)
    def cand(c):
        r,q=divmod(c,8)
        used={G[r*8+i] for i in range(8)}|{G[i*8+q] for i in range(8)}
        out=[]
        for v in range(1,9):
            if v in used: continue
            for k in cg[c]:
                others=[G[x] for x in k["cells"] if x!=c];e=others.count(0);rem=k["sum"]-v-sum(others)
                if not (e<=rem<=8*e): break
            else: out.append(v)
        return out
    sols=[]
    def rec():
        if len(sols)>1: return
        best=None
        for c in range(64):
            if not G[c]:
                d=cand(c)
                if best is None or len(d)<len(best[1]): best=(c,d)
        if best is None: sols.append("".join(map(str,G)));return
        for v in best[1]: G[best[0]]=v;rec();G[best[0]]=0
    rec()
    assert len(sols)==1,len(sols)
    return sols[0]
@solver("Black Pendulum: Phantom Clock")
def pend(o):
    j=o["sensor.json"];imp=j["impulses"];n=len(imp);R=[(r["tick"],r["sensor"]) for r in j["readings"]]
    sols=[];good=len(R)-j["corrupt_count"]
    from collections import Counter
    for d in range(j["divisors"][0],j["divisors"][1]+1):
        for fv in range(j["final_velocity_bounds"][0],j["final_velocity_bounds"][1]+1):
            x,v=j["final_position"],fv;X=[x]
            for t in range(n-1,-1,-1):
                px=x-v; v=v-imp[t]+px//d; x=px; X.append(x)
            if not(j["initial_x_bounds"][0]<=x<=j["initial_x_bounds"][1] and j["initial_v_bounds"][0]<=v<=j["initial_v_bounds"][1]): continue
            X.reverse()
            for k in range(j["clock_shifts"][0],j["clock_shifts"][1]+1):
                if any(not 0<=t+k<=n for t,_ in R): continue
                for g in j["gain_options"]:
                    b,c=Counter(s-g*X[t+k] for t,s in R).most_common(1)[0]
                    if c==good and j["bias_bounds"][0]<=b<=j["bias_bounds"][1]:
                        bad=sorted(t for t,s in R if s!=g*X[t+k]+b)
                        sols.append(f"{x},{v},{d},{fv},{k-1},{g},{b}|"+",".join(map(str,bad)))
    assert len(sols)==1,sols
    return sols[0]
@solver("Red Dispatch: Shared Rig")
def rig(o):
    j=o["schedule.json"];J=j["jobs"];C=j["crews"];nj=len(J)
    opts=[]
    for c,cr in enumerate(C):
        L=[]
        for a in range(nj):
            for b in range(nj):
                if a==b or j["fees"][c][a] is None or j["fees"][c][b] is None: continue
                s1=max(J[a]["earliest"],cr["ready"]+j["initial_travel"][c][a]);f1=s1+J[a]["duration"]
                s2=max(J[b]["earliest"],f1+j["transfer_time"][a][b]);f2=s2+J[b]["duration"]
                if f1>J[a]["latest_finish"] or f2>J[b]["latest_finish"]: continue
                m1=((1<<f1)-(1<<s1)) if J[a]["equipment"] else 0
                m2=((1<<f2)-(1<<s2)) if J[b]["equipment"] else 0
                if m1&m2: continue
                cost=j["fees"][c][a]+j["fees"][c][b]+j["transfer_fee"][a][b]+j["initial_travel"][c][a]*int(j["travel_charge"])
                L.append((cost,(a,b),1<<a|1<<b,m1|m2))
        opts.append(L)
    best=[(10**9,None)]
    def rec(done,jm,rm,cost,cur):
        if len(cur)==len(C):
            v=(cost,tuple(cur[i] for i in range(len(C))))
            if v<best[0]: best[0]=v
            return
        cand=None;lb=cost
        for c in range(len(C)):
            if c in cur: continue
            L=[x for x in opts[c] if not x[2]&jm and not x[3]&rm]
            if not L: return
            lb+=min(x[0] for x in L)
            if cand is None or len(L)<len(cand[1]): cand=(c,L)
        if lb>best[0][0]: return
        c,L=cand
        for x in sorted(L):
            cur[c]=x[1];rec(done,jm|x[2],rm|x[3],cost+x[0],cur);del cur[c]
    rec(0,0,0,0,{})
    cost,v=best[0]
    return "|".join(f'{C[i]["id"]}:{J[a]["id"]}>{J[b]["id"]}' for i,(a,b) in enumerate(v))+f"|{cost}"
@solver("Twofold Inventory")
def twofold(o):
    j=o["inventory.json"];I=j["items"];need=j["class_counts"]
    def half(L):
        out=[(0,0,(0,0,0,0,0),())]
        for it in L:
            c=it["class"]
            out+=[(m+it["mass"],f+it["flux"],t[:c]+(t[c]+1,)+t[c+1:],ids+(it["id"],)) for m,f,t,ids in out if t[c]<need[c]]
        return out
    A={}
    for m,f,t,ids in half(I[:18]): A.setdefault((m,f,t),[]).append(ids)
    sols=[]
    for m,f,t,ids in half(I[18:]):
        k=(j["total_mass"]-m,j["total_flux"]-f,tuple(need[i]-t[i] for i in range(5)))
        for a in A.get(k,[]): sols.append(sorted(a+ids))
    assert len(sols)==1,len(sols)
    return ",".join(sols[0])
@solver("Factory Interlock")
def shop(o):
    J=o["job-shop.json"]["jobs"];M=o["job-shop.json"]["machines"];n=len(J)
    @lru_cache(None)
    def f(idx,jr,mr):
        if all(idx[i]==len(J[i]) for i in range(n)): return (max(jr),())
        best=None
        for i in range(n):
            if idx[i]<len(J[i]):
                m,d=J[i][idx[i]];e=max(jr[i],mr[m])+d
                r=f(idx[:i]+(idx[i]+1,)+idx[i+1:],jr[:i]+(e,)+jr[i+1:],mr[:m]+(e,)+mr[m+1:])
                v=(r[0],(i,)+r[1])
                if best is None or v<best: best=v
        return best
    r=f((0,)*n,(0,)*n,(0,)*M)
    return f"{r[0]}|"+",".join(map(str,r[1]))
@solver("Trajectory Forge")
def traj(o):
    j=o["tracks.json"];x0,y0=j["anchored_position"];F=sorted(j["frames"],key=lambda f:f["tick"])
    P=[(f["tick"],{tuple(p) for p in f["points"]}) for f in F]
    vb=range(j["velocity_bounds"][0],j["velocity_bounds"][1]+1);ab=range(j["acceleration_bounds"][0],j["acceleration_bounds"][1]+1)
    sols=[]
    for vx in vb:
        for vy in vb:
            for ax in ab:
                for ay in ab:
                    for t,s in P:
                        if (x0+vx*t+ax*t*(t-1)//2,y0+vy*t+ay*t*(t-1)//2) not in s: break
                    else: sols.append((vx,vy,ax,ay))
    assert len(sols)==1,sols
    vx,vy,ax,ay=sols[0]
    return f"{x0},{y0},{vx},{vy},{ax},{ay}|"+";".join(f"{x0+vx*t+ax*t*(t-1)//2},{y0+vy*t+ay*t*(t-1)//2}" for t,_ in P)
@solver("Latent Channel")
def latent(o):
    j=o["automaton.json"];T,E,O=j["transition_cost"],j["emission_cost"],j["observations"];n=len(j["states"])
    V=[None]*len(O)+[[0 if s==j["terminal"] else 10**12 for s in range(n)]]
    # V[t][p]: best cost of observations t.. given previous state p
    V[len(O)]=[0 if s==j["terminal"] else 10**12 for s in range(n)]
    for t in range(len(O)-1,-1,-1):
        V[t]=[min(T[p][s]+E[s][O[t]]+V[t+1][s] for s in range(n)) for p in range(n)]
    p=j["start"];out=""
    for t in range(len(O)):
        p=next(s for s in range(n) if T[p][s]+E[s][O[t]]+V[t+1][s]==V[t][p]);out+=j["states"][p]
    return f"{V[0][j['start']]}|{out}"
@solver("State Bus")
def bus(o):
    j=o["observations.json"];inv={(s,out):(i,n) for s,i,out,n in j["probes"]};s=0;a=""
    for y in j["target"]:
        i,s=inv[s,y];a+=str(i)
    assert hashlib.sha256(a.encode()).hexdigest()==j["answer_sha256"]
    return a
import hashlib
@solver("Balanced Severance")
def sever(o):
    j=o["partition.json"];n=j["vertices"];E=j["edges"]
    Q=[(sum(1<<v for v in q["vertices"]),q["left_count"]) for q in j["quotas"]];best=None
    for c in itertools.combinations(range(1,n),j["left_size"]-1):
        m=1
        for v in c: m|=1<<v
        if any(bin(m&q).count("1")!=k for q,k in Q): continue
        x=(sum(w for a,b,w in E if (m>>a^m>>b)&1),(0,)+c)
        if best is None or x<best: best=x
    return f"{best[0]}|"+",".join(map(str,best[1]))
@solver("Matching Vault")
def vault(o):
    from collections import Counter
    L=o["left-register.json"]["records"];rj=o["right-register.json"];cal=rj["calibration"];T=[]
    for c in range(5):
        opts=[]
        for a in range(5):
            for s in (1,-1):
                off,n=Counter(r[c]-s*l[a] for l,r in cal).most_common(1)[0]
                if n>=len(cal)-rj["calibration_faults"]: opts.append((a,s,off))
        assert len(opts)==1,(c,opts)
        T.append(opts[0])
    assert len({a for a,_,_ in T})==5
    out=[]
    for l in L:
        p=[s*l["signature"][a]+off for a,s,off in T]
        m=[r["id"] for r in rj["records"] if sum(x==y for x,y in zip(p,r["signature"]))>=4]
        assert len(m)==1,m
        out.append(f'{l["id"]}:{m[0]}')
    assert len({x.split(':')[1] for x in out})==len(out)
    return ",".join(sorted(out))
@solver("Interference Spectrum")
def spectrum(o):
    j=o["spectrum-graph.json"];C=j["costs"];n=len(C);A=[set() for _ in range(n)]
    for a,b in j["edges"]: A[a].add(b);A[b].add(a)
    best=[(10**9,())];col=[None]*n
    def rec(cost):
        cand=None;lb=cost
        for v in range(n):
            if col[v] is None:
                d=[c for c in range(4) if all(col[u]!=c for u in A[v])]
                if not d: return
                lb+=min(C[v][c] for c in d)
                if cand is None or (len(d),-len(A[v]))<(len(cand[1]),-len(A[cand[0]])): cand=(v,d)
        if lb>best[0][0]: return
        if cand is None:
            x=(cost,tuple(col))
            if x<best[0]: best[0]=x
            return
        v,d=cand
        for c in sorted(d,key=lambda c:C[v][c]):
            col[v]=c;rec(cost+C[v][c]);col[v]=None
    rec(0)
    return f"{best[0][0]}|"+"".join(map(str,best[0][1]))
import random
def gauss(M,p):
    # M: rows of augmented matrix; returns one solution or None
    M=[r[:] for r in M];n=len(M[0])-1;r=0;piv=[]
    for c in range(n):
        q=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if q is None: continue
        M[r],M[q]=M[q],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]: f=M[i][c];M[i]=[(a-f*b)%p for a,b in zip(M[i],M[r])]
        piv.append(c);r+=1
    if any(M[i][n] for i in range(r,len(M))): return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
@solver("Numbered Shares")
def shares(o):
    j=o["observations.json"];p=int(j["p"]);pos={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(pos[a,b],v) for a,b,v in j["shares"]];e=9;k=12
    M=[[pow(x,i,p) for i in range(k+e)]+[-y*pow(x,i,p)%p for i in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    s=gauss(M,p);Q=s[:k+e];E=s[k+e:]+[1];f=[0]*k
    for i in range(len(Q)-1,e-1,-1):
        c=Q[i];f[i-e]=c
        for t in range(e+1): Q[i-e+t]=(Q[i-e+t]-c*E[t])%p
    assert not any(Q)
    a=",".join(map(str,f))
    assert hashlib.sha256(a.encode()).hexdigest()==j["answer_sha256"]
    return a
@solver("Frozen Recurrence")
def recur(o):
    j=o["recurrence.json"];p=int(j["modulus"]);k=int(j["order"]);T=j["traces"];random.seed(1)
    def run(c,seed,cnt):
        s=list(seed)
        for _ in range(cnt): s.append(sum(a*b for a,b in zip(c,s[-1:-k-1:-1]))%p)
        return s[k:]
    for _ in range(5000):
        c=gauss([t[:k][::-1]+[t[k]] for t in random.sample(T,k)],p)
        if c and all(sum(a!=b for a,b in zip(run(c,t[:k],len(t)-k),t[k:]))==1 for t in T):
            return ",".join(map(str,c))+"|"+",".join(map(str,run(c,j["terminal_seed"],int(j["forecast_count"]))))
@solver("State Echo")
def echo(o):
    import zlib
    from collections import Counter,defaultdict
    j=o["compound-traces.json"];r=o["recording.json"];I=j["input_symbols"];states=sorted(j["states"])
    F={};S=defaultdict(Counter)
    for t in j["traces"]:
        F[t["start"],t["inputs"][0]]=t["outputs"][0];S[t["start"],t["inputs"][:2]][t["outputs"][1]]+=1
    nx={}
    for s in states:
        for a in I:
            c=[t for t in states if all(F[t,b]==S[s,a+b].most_common(1)[0][0] for b in I)]
            assert len(c)==1;nx[s,a]=c[0]
    s=r["initial"];w=""
    for y in r["encoded"]:
        a=next(a for a in I if F[s,a]==y);w+=a;s=nx[s,a]
    assert s==r["terminal"]
    print("crc ok",zlib.crc32(w.encode())==r["crc32"])
    table="\n".join(f"{s},{a},{F[s,a]},{nx[s,a]}" for s in states for a in I)
    return w+"|"+hashlib.sha256(table.encode()).hexdigest()
@solver("Threefold Budget")
def three(o):
    j=o["budgets.json"];I=j["items"];B=j["budgets"]
    T={(0,0,0):(0,[])}
    for it in sorted(I,key=lambda x:x["id"]):
        for k,(v,ids) in list(T.items()):
            n=tuple(a+b for a,b in zip(k,it["costs"]))
            if all(a<=b for a,b in zip(n,B)):
                x=(v-it["value"],ids+[it["id"]])
                if n not in T or x<T[n]: T[n]=x
    v,ids=min(T.values())
    return f"{-v}|"+",".join(ids)
@solver("Hidden Dendrite")
def dendrite(o):
    from collections import Counter,defaultdict
    j=o["echo-ranges.json"];M=defaultdict(Counter)
    for a,b,h in j["replicates"]: M[frozenset((a,b))][h]+=1
    D={k:v.most_common(1)[0][0] for k,v in M.items()}
    assert all(max(v.values())>=5 for v in M.values()) and len(D)==496
    heights=sorted(set(D.values()));cl={x:frozenset([x]) for x in j["leaves"]};out=[]
    for h in heights:
        pair=[k for k,v in D.items() if v==h]
        u=frozenset().union(*[cl[x] for k in pair for x in k])
        for x in u: cl[x]=u
        out.append(f"{h}:"+",".join(sorted(u)))
    assert len(heights)==31
    return ";".join(out)
@solver("Fragmented Seating")
def seating(o):
    j=o["seating.json"];N=j["names"];sols=[]
    for p in itertools.permutations(range(len(N))):
        pos=dict(zip(N,p))
        for c in j["constraints"]:
            a,b,v=pos[c["a"]],pos[c["b"]],c["value"];k=c["kind"];d=abs(a-b)
            if not (d==v if k=="distance" else a<b if k=="before" else d%2==v if k=="parity" else d>=v): break
        else: sols.append(",".join(sorted(N,key=pos.get)))
    assert len(sols)==1,len(sols)
    return sols[0]
@solver("Weighted Syntax")
def syntax(o):
    j=o["parse.json"];w=j["terminals"];R=j["rules"]
    @lru_cache(None)
    def f(A,i,k):
        if k-i==1: return (j["leaf_costs"][A][w[i]],f"{A}({w[i]})")
        best=(10**12,"")
        for P,L,Rr,c in R:
            if P!=A: continue
            for m in range(i+1,k):
                a=f(L,i,m);b=f(Rr,m,k)
                x=(a[0]+b[0]+c,f"{A}({a[1]},{b[1]})")
                if x<best: best=x
        return best
    r=f(j["root"],0,len(w))
    return f"{r[0]}|{r[1]}"
@solver("Ivory Mosaic: Missing Runs")
def mosaic(o):
    j=o["damaged-clues.json"];n=j["size"];half=n//2
    lines=[([r*n+c for c in range(n)],x["runs"],x["total"]) for r,x in enumerate(j["rows"])]
    lines+=[([r*n+c for r in range(n)],x["runs"],x["total"]) for c,x in enumerate(j["columns"])]
    cards=[([r*n+c for r in range(a,a+half) for c in range(b,b+half)],t) for (a,b),t in zip(((0,0),(0,half),(half,0),(half,half)),j["quadrants"])]
    cards+=[([i*n+i for i in range(n)],j["diagonals"][0]),([i*n+n-1-i for i in range(n)],j["diagonals"][1])]
    @lru_cache(None)
    def line(li,cur):
        _,runs,total=lines[li];m=len(runs)
        @lru_cache(None)
        def go(p,k,u):
            # returns (feasible, can0mask, can1mask)
            if p>=n: return (k==m and u==total,0,0)
            ok=False;z=0;one=0
            if cur[p]!=1:
                a=go(p+1,k,u)
                if a[0]: ok=True;z|=a[1]|1<<p;one|=a[2]
            if k<m:
                for L in ([runs[k]] if runs[k] is not None else range(1,total-u+1)):
                    e=p+L
                    if e>n or u+L>total or 0 in cur[p:e] or (e<n and cur[e]==1): continue
                    a=go(e+1,k+1,u+L)
                    if a[0]:
                        ok=True;z|=a[1];one|=a[2]|(((1<<L)-1)<<p)
                        if e<n: z|=1<<e
            return (ok,z,one)
        return go(0,0,0)
    owner=[[] for _ in range(n*n)]
    for li,(cells,_,_) in enumerate(lines):
        for c in cells: owner[c].append(li)
    def propagate(g,dirty):
        dirty=set(dirty)
        while True:
            while dirty:
                li=dirty.pop();cells=lines[li][0]
                ok,z,one=line(li,tuple(g[c] for c in cells))
                if not ok: return False
                for p,c in enumerate(cells):
                    if g[c]<0 and not (z>>p&1 and one>>p&1):
                        g[c]=1 if one>>p&1 else 0;dirty.update(x for x in owner[c] if x!=li)
            for cells,t in cards:
                f=sum(g[c]==1 for c in cells);u=[c for c in cells if g[c]<0]
                if f>t or f+len(u)<t: return False
                if u and (f==t or f+len(u)==t):
                    for c in u: g[c]=0 if f==t else 1;dirty.update(owner[c])
            if not dirty: return True
    sols=[]
    def search(g):
        if len(sols)>1: return
        # probe unknown cells
        changed=True
        while changed:
            changed=False;pick=None;score=-1
            for c in range(n*n):
                if g[c]>=0: continue
                res=[]
                for v in (0,1):
                    h=g[:];h[c]=v
                    res.append(h if propagate(h,owner[c]) else None)
                if res[0] is None and res[1] is None: return
                if res[0] is None or res[1] is None:
                    g[:]=res[0] or res[1];changed=True;continue
                s=min(sum(x>=0 for x in res[0]),sum(x>=0 for x in res[1]))
                if s>score: score=s;pick=(c,res)
        if all(x>=0 for x in g): sols.append("".join(map(str,g)));return
        c,res=pick
        for h in res:
            h2=g[:];h2[c]=h[c]
            if propagate(h2,owner[c]): search(h2)
    g=[-1]*(n*n)
    if propagate(g,range(2*n)): search(g)
    assert len(sols)==1,len(sols)
    return sols[0]
@solver("Network Projection")
def projection(o):
    import numpy as np
    j=o["network.json"];V=j["nodes"];n=len(V);cal=j["label_calibration"]
    perm=[]
    for s in range(n):
        c=[i for i in range(n) if sum(e[s]==cn[i] for cn,e in cal)>=len(cal)-2]
        assert len(c)==1,(s,c);perm.append(c[0])
    A=np.array([t["probe"] for t in j["probe_tests"]],float);M=np.array([t["measured"] for t in j["probe_tests"]],float)
    rng=random.Random(2);adj={}
    for s,v in enumerate(perm):
        y=M[:,s]
        for _ in range(20000):
            r=rng.sample(range(len(A)),n)
            try: x=np.linalg.solve(A[r],y[r])
            except Exception: continue
            xi=np.rint(x)
            if np.abs(x-xi).max()<1e-6 and set(xi)<={0,1} and xi[v]==0 and (A@xi!=y).sum()<=j["max_corrupt_per_channel"]: break
        else: raise Exception("no row")
        adj[v]={i for i in range(n) if xi[i]==1}
    assert all(v in adj[u] for v in adj for u in adj[v])
    E=sorted(f"{a}>{b}" for a,b in (sorted((V[u],V[v])) for v in adj for u in adj[v] if u<v))
    return ",".join(E)+"|"+",".join(map(str,perm))
@solver("Blackout Timetable")
def blackout(o):
    g=o["gate-experiments.json"];N=o["network.json"];lo,hi=g["period_range"];G={}
    for x in g["gates"]:
        c=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p) if sum(int((t-a)%p<s)!=v for t,v in x["observations"])==x["faults"]]
        assert len(c)==1,c;G[x["gate"]]=c[0]
    out={}
    for e in N["edges"]: out.setdefault(e[1],[]).append(e)
    start,end=N["nodes"][0],N["nodes"][-1];cp=N["checkpoints"]
    h=[(0,0,(start,),"",0,0,-1,0,0)];seen={}
    while h:
        cost,t,path,vid,en,rk,col,cm,cpm=heapq.heappop(h);u=path[-1]
        if u==end and cm==15 and cpm==3 and vid:
            sched=";".join(f"{k}:{G[k][0]},{G[k][1]},{G[k][2]}" for k in sorted(G))
            return f"{sched}|{'>'.join(path)}|{vid}|{cost}|{t}"
        key=(u,col,cm,cpm,bool(vid));L=seen.setdefault(key,[])
        if any(pe<=en and pr<=rk and pt<=t and (pc<cost or (pt==t and (pp,pv)<=(path,vid))) for pc,pt,pp,pv,pe,pr in L): continue
        L.append((cost,t,path,vid,en,rk))
        for eid,_,d,toll,dur,ee,r,c,gate in out.get(u,[]):
            p,a,s=G[gate];dep=t
            while (dep-a)%p>=s: dep+=1
            arr=dep+dur
            if arr>N["deadline"] or en+ee>N["energy"] or rk+r>N["risk"]: continue
            base=cost+(N["change_fee"] if col>=0 and c!=col else 0)
            ncp=cpm|(1 if d==cp[0] else 0)|(2 if d==cp[1] else 0)
            ch=[(base+toll,vid)]
            if not vid and cpm&1 and c==N["permit_color"]: ch.append((base+max(0,toll-N["permit_discount"]),eid))
            for nc,nv in ch:
                heapq.heappush(h,(nc,arr,path+(d,),nv,en+ee,rk+r,c,cm|1<<c,ncp))
@solver("Serial Operators")
def serial(o):
    j=o["observations.json"];p=int(j["p"]);op={}
    for l in sorted({x[0] for x in j["probes"]}):
        P=[(x,y) for k,x,y in j["probes"] if k==l];best=None
        for (x1,y1),(x2,y2) in itertools.combinations(P,2):
            if (x1-x2)%p==0: continue
            a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p;s=sum((a*x+b)%p==y for x,y in P)
            if best is None or s>best[0]: best=(s,a,b,len(P))
        print(" ",l,best[0],"/",best[3]);op[l]=best[1:3]
    x=int(j["terminal"])
    for l in reversed(j["program"]):
        a,b=op[l];x=(x-b)*pow(a,-1,p)%p
    assert hashlib.sha256(str(x).encode()).hexdigest()==j["answer_sha256"]
    return str(x)
@solver("Nonlinear Parity")
def parity(o):
    j=o["logic-samples.json"];ex=j["examples"];rng=random.Random(3)
    mons=[0]+[1<<i for i in range(8)]+[1<<i|1<<k for i in range(8) for k in range(i+1,8)]
    row=lambda x:sum(1<<m for m,mm in enumerate(mons) if x&mm==mm)
    rows=[row(x) for x,y in ex];funcs=[]
    for bit in range(8):
        best=(10**9,None)
        for _ in range(4000):
            piv={}
            for i in rng.sample(range(len(ex)),len(ex)):
                r=rows[i];v=ex[i][1]>>bit&1
                while r:
                    h=r.bit_length()-1
                    if h not in piv: piv[h]=(r,v);break
                    r^=piv[h][0];v^=piv[h][1]
                if len(piv)==len(mons): break
            sol=0
            for h in sorted(piv):
                r,v=piv[h]
                if v^(bin(r&sol).count("1")&1): sol|=1<<h
            err=sum((bin(rows[i]&sol).count("1")&1)!=(ex[i][1]>>bit&1) for i in range(len(ex)))
            if err<best[0]: best=(err,sol)
            if _>200 and best[0]<len(ex)*.1: break
        print("  bit",bit,"errors",best[0]);funcs.append(best[1])
    perm=[sum((bin(row(x)&funcs[b]).count("1")&1)<<b for b in range(8)) for x in range(256)]
    assert len(set(perm))==256
    inv={y:x for x,y in enumerate(perm)};m=bytes(inv[c] for c in j["ciphertext"])
    import zlib;assert zlib.crc32(m)==int(j["crc32"])
    return m.decode()+"|"+bytes(perm).hex()
@solver("Fracture Plane")
def fracture(o):
    j=o["polygon.json"];n=j["vertices"];C=j["diagonal_cost"]
    def d(i,k):
        if k-i==1 or (i==0 and k==n-1): return (0,())
        return (C[i][k],((i,k),))
    T={}
    for g in range(1,n):
        for i in range(n-g):
            k=i+g
            if g==1: T[i,k]=(0,());continue
            best=None
            for m in range(i+1,k):
                parts=[T[i,m],T[m,k],d(i,m),d(m,k)]
                c=sum(p[0] for p in parts)
                if best is None or c<=best[0]:
                    x=(c,tuple(sorted(e for p in parts for e in p[1])))
                    if best is None or x<best: best=x
            T[i,k]=best
    c,E=T[0,n-1];assert len(E)==n-3
    return f"{c}|"+",".join(f"{a}-{b}" for a,b in E)
@solver("Locked Circuit: Clockwork Labyrinth")
def maze(o):
    j=o["labyrinth.json"];G=j["rows"]
    pos={ch:(r,c) for r,row in enumerate(G) for c,ch in enumerate(row) if ch in "SX"}
    keys=sorted({ch for row in G for ch in row if ch in "abc"});need=sum(1<<"abc".index(k) for k in keys)
    doors=sum(1<<"ABC".index(ch) for ch in {ch for row in G for ch in row if ch in "ABC"})
    h=[(0,"",pos["S"],0,0,0)];seen=set()
    while h:
        t,s,p,k,dr,b=heapq.heappop(h)
        if p==pos["X"]: return f"{t}|{s}"
        if (t,p,k,dr,b) in seen or (p,k,dr,b) in seen: continue
        seen.add((t,p,k,dr,b))
        # time-dependent gate: state identity includes time modulo 5
        if (p,k,dr,b,t%5) in seen: continue
        seen.add((p,k,dr,b,t%5))
        for mv,dy,dx in (("D",1,0),("L",0,-1),("R",0,1),("U",-1,0),("W",0,0)):
            r,c=p[0]+dy,p[1]+dx;ch=G[r][c];nk,nd,nb=k,dr,b
            if mv=="W": nt=t+1
            else:
                if ch=="#": continue
                nt=t+(3 if ch=="~" else 1)
                if ch in "abc": nk|=1<<"abc".index(ch)
                if ch in "ABC":
                    i="ABC".index(ch)
                    if not dr>>i&1:
                        if not k>>i&1: continue
                        nd|=1<<i
                if ch in "1234": nb^=1<<(int(ch)-1)
                if ch=="!" and b!=15: continue
                if ch=="%" and b&5!=5: continue
                if ch=="?" and nt%5 not in (0,1): continue
                if ch=="X" and not(nk&need==need and nd&doors==doors and nb==15): continue
            if nt<=j["time_limit"]: heapq.heappush(h,(nt,s+mv,(r,c),nk,nd,nb))
    raise Exception("no route")
@solver("Clockwork Oracle: Scrambled Register Bus")
def oracle(o):
    cal=o["calibration.json"]["compound_traces"];pr=o["program.json"];n=o["calibration.json"]["registers"]
    names=["XOR","ADD","ROL","SWAP","MIX","MUL","XORMIX"]
    codes=sorted({i[0] for t in cal for i in t["instructions"]}|{i[0] for i in pr["instructions"]});assert len(codes)==7
    def step(r,op,a,b,inv=False):
        if op=="XOR": r[a]^=b
        elif op=="ADD": r[a]=(r[a]+(-b if inv else b))%256
        elif op=="ROL":
            s=(-b if inv else b)%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif op=="SWAP": r[a],r[b]=r[b],r[a]
        elif op=="MIX": r[a]=(r[a]+(-r[b] if inv else r[b]))%256
        elif op=="MUL":
            m=b|1
            if inv: m=pow(m,-1,256)
            r[a]=r[a]*m%256
        else: r[a]^=r[b]
    sols=[]
    for p in itertools.permutations(names):
        M=dict(zip(codes,p));cand=[set(range(n)) for _ in range(n)]
        try:
            for t in cal:
                r=list(bytes.fromhex(t["before"]))
                for c,a,b in t["instructions"]: step(r,M[c],a,b)
                e=bytes.fromhex(t["exported_after"])
                for s in range(n):
                    cand[s]={i for i in cand[s] if r[i]==e[s]}
                    if not cand[s]: raise StopIteration
        except (StopIteration,IndexError): continue
        sols.append((M,cand))
    assert len(sols)==1 and all(len(c)==1 for c in sols[0][1]),len(sols)
    M,cand=sols[0];perm=[min(c) for c in cand]
    e=bytes.fromhex(pr["exported_terminal"]);r=[0]*n
    for s,i in enumerate(perm): r[i]=e[s]
    for c,a,b in reversed(pr["instructions"]): step(r,M[c],a,b,True)
    return bytes(r).hex()+"|"+",".join(map(str,perm))+"|"+",".join(f"{c}:{M[c]}" for c in codes)
@solver("Integer Lifts")
def lifts(o):
    j=o["observations.json"];x=[int(v) for v in j["terminal"]]
    for i,k,c in reversed(j["operations"]):
        assert i!=k;x[i]-=c*x[k]**2
    a=",".join(map(str,x))
    assert hashlib.sha256(a.encode()).hexdigest()==j["answer_sha256"]
    return a
@solver("Mixed Radix")
def radix(o):
    j=o["observations.json"];B=j["bases"]
    def dig(x):
        out=[]
        for b in B: out.append(x%b);x//=b
        return out
    perm=[]
    for s in range(len(B)):
        c=[i for i in range(len(B)) if all(dig(int(x))[i]==e[s] for x,e in j["probes"])]
        assert len(c)==1;perm.append(c[0])
    d=[0]*len(B)
    for s,i in enumerate(perm): d[i]=j["target"][s]
    x=0;m=1
    for v,b in zip(d,B): x+=v*m;m*=b
    assert hashlib.sha256(str(x).encode()).hexdigest()==j["answer_sha256"]
    return str(x)
@solver("Subset Transcript")
def subset(o):
    j=o["observations.json"];W=j["weights"]
    def half(rng):
        out=[(0,0,0,())]
        for i in rng: out+=[(c+1,s+W[i],q+(i+1)**3,ids+(i,)) for c,s,q,ids in out]
        return out
    A={(c,s,q):ids for c,s,q,ids in half(range(17))};sols=[]
    for c,s,q,ids in half(range(17,34)):
        a=A.get((15-c,int(j["sum"])-s,int(j["check"])-q))
        if a is not None: sols.append(",".join(map(str,a+ids)))
    sols=[x for x in sols if hashlib.sha256(x.encode()).hexdigest()==j["answer_sha256"]]
    assert len(sols)==1
    return sols[0]
