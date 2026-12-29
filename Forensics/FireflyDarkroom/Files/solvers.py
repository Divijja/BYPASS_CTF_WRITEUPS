import base64,hashlib,random,itertools,json,re,io,zlib

def calibration_film(txt,F):
    c=F['card.json']; ppm=base64.b64decode(F['film.ppm']['base64'])
    m=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',ppm); w,h=int(m[1]),int(m[2]); px=ppm[m.end():]
    red=px[0::3]
    proto={x['nibble']:sorted(x['samples'])[1] for x in c['calibration']}
    nib=[]
    for r,s in enumerate(c['row_left_shifts']):
        row=red[r*w:(r+1)*w]; row=[row[(i-s)%w] for i in range(w)]
        nib+=[min(proto,key=lambda n:abs(proto[n]-v)) for v in row]
    data=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib)-1,2))[:c['size']]
    assert hashlib.sha256(data).hexdigest()==c['archive_sha256'],'film hash'
    print('   film',data[:8])
    return data[256:304].decode()

def inv_solve(A,b,p):
    n=len(A[0]); M=[list(r)+[v] for r,v in zip(A,b)]
    for c in range(n):
        piv=next((r for r in range(c,len(M)) if M[r][c]%p),None)
        if piv is None: return None
        M[c],M[piv]=M[piv],M[c]; iv=pow(M[c][c],-1,p); M[c]=[x*iv%p for x in M[c]]
        for r in range(len(M)):
            if r!=c and M[r][c]%p: f=M[r][c]; M[r]=[(x-f*y)%p for x,y in zip(M[r],M[c])]
    return [M[i][n] for i in range(n)]

def composite_register(txt,F):
    o=F['observations.json']; p=o['p']; P=o['probes']; n=len(P[0][0]); rows=[]
    rng=random.Random(1)
    for j in range(len(P[0][1])):
        best=(0,None)
        for it in range(3000):
            S=rng.sample(P,n+1)
            sol=inv_solve([x+[1] for x,y in S],[y[j] for x,y in S],p)
            if sol is None: continue
            sc=sum((sum(a*b for a,b in zip(sol,x+[1]))-y[j])%p==0 for x,y in P)
            if sc>best[0]: best=(sc,sol)
            if sc>=len(P)-5: break
        assert best[0]>=len(P)-5,(j,best[0],len(P)); rows.append(best[1])
    A=[r[:n] for r in rows]; b=[r[n] for r in rows]; out=[]
    for t in o['target']:
        out+=inv_solve(A,[(y-c)%p for y,c in zip(t,b)],p)
    while out and out[-1]==0: out.pop()
    msg=bytes(out).decode()
    assert hashlib.sha256(msg.encode()).hexdigest()==o['answer_sha256'],('hash',msg)
    return msg

def unwritten_parities(txt,F):
    c=F['parity-card.json']; w=int(c['width']); N=w*w
    eq=[(sum(1<<i for i in q['cells']),q['parity']) for q in c['parities']]+[(1<<int(i),v) for i,v in c['known'].items()]
    piv={}
    for m,b in eq:
        for p,(pm,pb) in piv.items():
            if m>>p&1: m^=pm; b^=pb
        if not m: assert b==0; continue
        p=m.bit_length()-1
        for q,(qm,qb) in list(piv.items()):
            if qm>>p&1: piv[q]=(qm^m,qb^b)
        piv[p]=(m,b)
    assert len(piv)==N,(len(piv),N)
    s=''.join(str(piv[i][1]) for i in range(N))
    assert zlib.crc32(s.encode())==int(c['checksum']),'crc'
    return s

def walking_survey(txt,F):
    c=F['observations.json']; g=c['base']; H=len(g); W=len(g[0]); obs=c['observations']; hits=[]
    D=[(1,0),(0,1),(-1,0),(0,-1)]
    for dirs in itertools.permutations(D):
        x=y=0; path=[(0,0)]
        for m in c['moves']: x+=dirs[m][0]; y+=dirs[m][1]; path.append((x,y))
        off=len(path)-len(obs)
        assert off in(0,1),('len',len(path),len(obs))
        for sy in range(H):
            for sx in range(W):
                if all(0<=sx+a<W and 0<=sy+b<H for a,b in path):
                    bad=sum(g[sy+b][sx+a]!=v for (a,b),v in zip(path[off:],obs))
                    if bad==7: hits.append(f'{sx},{sy}|{sx+x},{sy+y}')
    for h in set(hits):
        if hashlib.sha256(h.encode()).hexdigest()==c['answer_sha256']: return h
    raise Exception('no hit %s'%hits[:5])

def anonymous_scans(txt,F):
    from collections import Counter
    c=F['clouds.json']; G=c['global']; k=c['matching_points']; out=[]
    for s in sorted(c['scans'],key=lambda s:s['id']):
        found=[]
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                L=[tuple(sg[a]*p[perm[a]] for a in range(3)) for p in s['points']]
                cnt=Counter((g[0]-l[0],g[1]-l[1],g[2]-l[2]) for g in G for l in L)
                t,n=cnt.most_common(1)[0]
                if n>=k: found.append(list(perm)+list(sg)+list(t))
        assert len(found)==1,(s['id'],found)
        out.append(s['id']+':'+','.join(map(str,found[0])))
    return ';'.join(out)

def overlapping_export(txt,F):
    c=F['observations.json']
    for d in (-1,1):
        cell={}; ok=True
        for start,rot,fr in c['records']:
            n=len(fr)
            for j in range(n):
                v=fr[(j+d*rot)%n]
                if cell.setdefault((start+j)%101,v)!=v: ok=False
        if not ok: continue
        a=','.join(str(cell[i]) for i in c['indices'])
        if hashlib.sha256(a.encode()).hexdigest()==c['answer_sha256']: return a
    raise Exception('overlap')

def meridian_ash_broken_datum(txt,F):
    from collections import Counter
    c=F['control-points.json']; sv=F['surveys.json']; T={}; badc=[]
    for fr in 'ABC':
        ties=[t for t in c['ties'] if t['frame']==fr]; res=[]
        for perm in ((0,1),(1,0)):
            for sg in itertools.product((1,-1),repeat=2):
                for k in c['scales']:
                    f=lambda l,perm=perm,sg=sg,k=k:(k*sg[0]*l[perm[0]],k*sg[1]*l[perm[1]])
                    cnt=Counter((t['global'][0]-f(t['local'])[0],t['global'][1]-f(t['local'])[1]) for t in ties)
                    for tr,n in cnt.most_common(3):
                        if n>=c['valid_per_frame']: res.append((n,perm,sg,k,tr))
        assert len(res)==1,('frame',fr,res)
        n,perm,sg,k,tr=res[0]
        g=lambda l,perm=perm,sg=sg,k=k,tr=tr:(k*sg[0]*l[perm[0]]+tr[0],k*sg[1]*l[perm[1]]+tr[1])
        T[fr]=g; badc+=[t['id'] for t in ties if g(t['local'])!=tuple(t['global'])]
    st=[(s['id'],T[s['frame']](s['local']),s['square_range']) for s in sv['stations']]
    lim=sv['limit']; sols={}
    for (_,p,r),(_,q,u) in itertools.combinations(st,2):
        dx,dy=q[0]-p[0],q[1]-p[1]; d=(dx*dx+dy*dy)**.5
        if not d: continue
        a=(r-u+d*d)/(2*d); h2=r-a*a
        if h2<-1: continue
        h=max(h2,0)**.5
        for sgn in (1,-1):
            x=round(p[0]+(a*dx-sgn*h*dy)/d); y=round(p[1]+(a*dy+sgn*h*dx)/d)
            if abs(x)<=lim and abs(y)<=lim and (x-p[0])**2+(y-p[1])**2==r and (x-q[0])**2+(y-q[1])**2==u and (x,y) not in sols:
                sols[x,y]=sum((x-s[0])**2+(y-s[1])**2==w for _,s,w in st)
    top=sorted(sols.items(),key=lambda z:-z[1])[:4]; print('   beacons',top)
    good=[p for p,n in sols.items() if n==sv['valid_ranges']]; assert len(good)==1,top
    x,y=good[0]
    badr=[i for i,s,w in st if (x-s[0])**2+(y-s[1])**2!=w]
    return f"{x},{y}|{','.join(sorted(badc))}|{','.join(sorted(badr))}"

def network_projection(txt,F):
    from ortools.sat.python import cp_model as cp
    c=F['network.json']; N=len(c['nodes']); cal=c['label_calibration']; perm=[]
    for i in range(N):
        sc=[sum(o[0][v]==o[1][i] for o in cal) for v in range(N)]
        v=max(range(N),key=sc.__getitem__); assert sc[v]>=len(cal)-2; perm.append(v)
    assert sorted(perm)==list(range(N))
    m=cp.CpModel(); E={(a,b):m.NewBoolVar(f'{a}_{b}') for a in range(N) for b in range(a+1,N)}
    A=lambda a,b:E[min(a,b),max(a,b)]
    miss=[]
    for i,v in enumerate(perm):
        row=[]
        for t in c['probe_tests']:
            ok=m.NewBoolVar(''); e=sum(t['probe'][u]*A(v,u) for u in range(N) if u!=v); val=t['measured'][i]
            m.Add(e==val).OnlyEnforceIf(ok); m.Add(e!=val).OnlyEnforceIf(ok.Not()); row.append(ok.Not()); miss.append(ok.Not())
        m.Add(sum(row)<=c['max_corrupt_per_channel'])
    m.Minimize(sum(miss))
    s=cp.CpSolver(); s.parameters.num_workers=8; s.parameters.max_time_in_seconds=500
    r=s.Solve(m); print('   net',s.StatusName(r))
    ed=[f"{c['nodes'][a]}>{c['nodes'][b]}" for (a,b),v in E.items() if s.Value(v)]
    return ','.join(sorted(ed))+'|'+','.join(map(str,perm))

def relative_datum(txt,F):
    from collections import Counter
    c=F['relative-control.json']; rf=F['beacon-ranges.json']
    T={c['global_frame']:lambda l:tuple(l)}; need=c['genuine_per_pair']
    while len(T)<len(c['frames']):
        prog=False
        for f in c['frames']:
            if f in T: continue
            for g in list(T):
                pairs=[(t['a_local'],t['b_local']) if t['a']==g else (t['b_local'],t['a_local']) for t in c['ties'] if {t['a'],t['b']}=={f,g}]
                if not pairs: continue
                res=[]
                G=[T[g](a) for a,b in pairs]
                for perm in itertools.permutations(range(3)):
                    for sg in itertools.product((1,-1),repeat=3):
                        for k in c['scales']:
                            L=[[k*sg[i]*b[perm[i]] for i in range(3)] for a,b in pairs]
                            cnt=Counter(tuple(x[i]-y[i] for i in range(3)) for x,y in zip(G,L))
                            tr,n=cnt.most_common(1)[0]
                            if n>=need: res.append((perm,sg,k,tr))
                if len(res)==1:
                    perm,sg,k,tr=res[0]
                    T[f]=lambda l,perm=perm,sg=sg,k=k,tr=tr:tuple(k*sg[i]*l[perm[i]]+tr[i] for i in range(3))
                    prog=True; break
        assert prog,list(T)
    badc=[t['id'] for t in c['ties'] if T[t['a']](t['a_local'])!=T[t['b']](t['b_local'])]
    st=[(s['id'],T[s['frame']](s['local']),s['squared_range']) for s in rf['stations']]
    lo,hi=rf['bounds']; rng=random.Random(2); sols={}
    for it in range(40000):
        S=rng.sample(st,4); p0,r0=S[0][1],S[0][2]
        A=[[2*(p[i]-p0[i]) for i in range(3)] for _,p,r in S[1:]]
        b=[r0-r+sum(p[i]**2-p0[i]**2 for i in range(3)) for _,p,r in S[1:]]
        P=2**61-1; x=inv_solve(A,b,P)
        if x is None: continue
        x=tuple(v if v<P//2 else v-P for v in x)
        if all(lo<=v<=hi for v in x) and x not in sols:
            sols[x]=sum(sum((x[i]-p[i])**2 for i in range(3))==r for _,p,r in st)
    good=[x for x,n in sols.items() if n==rf['genuine_ranges']]
    print('   beacons',sorted(sols.items(),key=lambda z:-z[1])[:3]); assert len(good)==1
    x=good[0]; badr=[i for i,p,r in st if sum((x[j]-p[j])**2 for j in range(3))!=r]
    return f"{x[0]},{x[1]},{x[2]}|{','.join(sorted(badc))}|{','.join(sorted(badr))}"

def rotated_bit_bus(txt,F):
    o=F['observations.json']; P=o['probes']; inv={}
    for i in range(32):
        best=min((sum((x>>j&1)^m!=(y>>i&1) for x,y in P),j,m) for j in range(32) for m in (0,1))
        inv[i]=best[1:]
    assert len({j for j,m in inv.values()})==32
    out=b''.join(sum(((y>>i&1)^m)<<j for i,(j,m) in inv.items()).to_bytes(4,'little') for y in o['target']).rstrip(b'\0').decode()
    assert hashlib.sha256(out.encode()).hexdigest()==o['answer_sha256']
    return out

def shifted_scanlines(txt,F):
    o=F['observations.json']; w=o['width']; al=o['alphabet']; out=''
    for ref,b,c in o['scans']:
        sc=[sum(b[i]!=ref[(i+s)%w] for i in range(w)) for s in range(w)]
        s=min(range(w),key=sc.__getitem__); assert sc[s]<=15,(sc[s]); out+=al[s-1]
    assert hashlib.sha256(out.encode()).hexdigest()==o['answer_sha256']
    return out

def mosaic_of_salt_damaged_tesserae(txt,F):
    import numpy as np
    c=F['mural-card.json']; N=int(c['size']); th=int(c['threshold']); ids=[]; E=[]; dark=[]
    for name,v in F.items():
        if not name.endswith('.ppm'): continue
        d=base64.b64decode(v['base64']); m=re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s',d)
        a=np.frombuffer(d[m.end():],np.uint8).reshape(int(m[2]),int(m[1]),3).astype(int)
        ids.append(name.split('/')[1][:-4])
        for k in range(4):
            r=np.rot90(a,-k)
            e=[r[0,1:-1],r[1:-1,-1],r[-1,1:-1][::-1],r[1:-1,0][::-1]]
            E.append(e); dark.append([bool(x.max()<=6) for x in e])
    n=len(ids); Ea=np.array(E); M=4*n
    D=np.array(dark)
    H=np.array([np.abs(Ea[i,1]-Ea[:,3,::-1]).sum(axis=(1,2))<=th for i in range(M)]) & ~D[:,1,None] & ~D[None,:,3]
    V=np.array([np.abs(Ea[i,2]-Ea[:,0,::-1]).sum(axis=(1,2))<=th for i in range(M)]) & ~D[:,2,None] & ~D[None,:,0]
    cells=N*N; dom=[]
    for p in range(cells):
        y,x=divmod(p,N)
        ok=(D[:,0]==(y==0))&(D[:,2]==(y==N-1))&(D[:,3]==(x==0))&(D[:,1]==(x==N-1))
        dom.append(ok)
    a0=ids.index(c['anchor']); msk=np.zeros(M,bool); msk[4*a0:4*a0+4]=1; dom[0]=dom[0]&msk
    sols=[]; tile=np.arange(M)//4
    nb=[[(q,T) for q,T in ((p+1,H) if p%N<N-1 else (None,0),(p-1,H.T) if p%N else (None,0),(p+N,V) if p+N<cells else (None,0),(p-N,V.T) if p>=N else (None,0)) if q is not None] for p in range(cells)]
    def rec(dom,asg):
        if len(sols)>1: return
        if len(asg)==cells: sols.append(dict(asg)); return
        p=min((q for q in range(cells) if q not in asg),key=lambda q:dom[q].sum())
        for o in np.flatnonzero(dom[p]):
            nd=[d&(tile!=o//4) for d in dom]; nd[p]=np.zeros(M,bool); nd[p][o]=1
            for q,T in nb[p]: nd[q]=nd[q]&T[o]
            asg[p]=o
            if all(nd[q].any() for q in range(cells) if q not in asg): rec(nd,asg)
            del asg[p]
    rec(dom,{}); assert len(sols)==1,len(sols)
    return ','.join(f'{ids[sols[0][p]//4]}:{sols[0][p]%4}' for p in range(cells))

def interference_spectrum(txt,F):
    from ortools.sat.python import cp_model as cp
    j=F['spectrum-graph.json']; C=j['costs']; n=len(C)
    m=cp.CpModel(); x=[[m.NewBoolVar('') for k in range(4)] for i in range(n)]
    for r in x: m.AddExactlyOne(r)
    for a,b in j['edges']:
        for k in range(4): m.AddBoolOr([x[a][k].Not(),x[b][k].Not()])
    obj=sum(C[i][k]*x[i][k] for i in range(n) for k in range(4))
    def go():
        s=cp.CpSolver(); s.parameters.num_workers=8
        assert s.Solve(m)==cp.OPTIMAL; return s
    m.Minimize(obj); s=go(); best=int(s.ObjectiveValue()); m.Add(obj==best); out=''
    for i in range(n):
        ch=sum(k*x[i][k] for k in range(4)); m.Minimize(ch); s=go(); v=int(s.ObjectiveValue()); m.Add(ch==v); out+=str(v)
    return f'{best}|{out}'

def scarred_inscription(txt,F):
    j=F['inscriptions.json']; al=j['alphabet']; L=j['original_length']; out=''
    for r in sorted(j['records'],key=lambda r:r['index']):
        cps=r['copies']; crc=int(r.get('crc32',r.get('checksum'))); found=set()
        def step(row,c,s):
            new=[row[0]+1]
            for i,ch in enumerate(s,1): new.append(min(new[-1]+1,row[i]+1,row[i-1]+(ch!=c)))
            return new
        def dfs(p,rows):
            if len(p)==L:
                if all(x[-1]<=2 for x in rows) and zlib.crc32(p.encode())==crc: found.add(p)
                return
            for c in al:
                nr=[]
                for row,s in zip(rows,cps):
                    n=step(row,c,s)
                    if min(n)>2: break
                    nr.append(n)
                else: dfs(p+c,nr)
        dfs('',[list(range(len(s)+1)) for s in cps])
        assert len(found)==1,(r['index'],found); out+=found.pop()
    return out

def matching_vault(txt,F):
    from collections import Counter
    L=F['left-register.json']['records']; J=F['right-register.json']; R=J['records']; cal=J['calibration']; ax=[]
    for i in range(5):
        res=[]
        for p in range(5):
            for s in (1,-1):
                t,n=Counter(b[i]-s*a[p] for a,b in cal).most_common(1)[0]
                if n>=len(cal)-J['calibration_faults']: res.append((n,p,s,t))
        assert len(res)==1,(i,res); ax.append(res[0][1:])
    tl={l['id']:[s*l['signature'][p]+t for p,s,t in ax] for l in L}; out=[]
    for i,v in sorted(tl.items()):
        m=[r['id'] for r in R if sum(a==b for a,b in zip(v,r['signature']))>=4]
        assert len(m)==1,(i,m); out.append(f'{i}:{m[0]}')
    assert len({x.split(':')[1] for x in out})==len(L)
    return ','.join(out)

def anonymous_landmarks(txt,F):
    from collections import Counter
    o=F['observations.json']; B=o['base']; P=o['plate']; res=set()
    for perm in ((0,1),(1,0)):
        for sg in itertools.product((1,-1),repeat=2):
            for k in (2,3,4,5):
                T=[(l,(k*sg[0]*(x,y)[perm[0]],k*sg[1]*(x,y)[perm[1]])) for l,x,y in B]
                for t,n in Counter((p[0]-q[0],p[1]-q[1]) for p in P for _,q in T).most_common(3):
                    if n>=20:
                        S={tuple(p) for p in P}
                        res.add(','.join(sorted(l for l,q in T if (q[0]+t[0],q[1]+t[1]) in S)))
    for r in res:
        if hashlib.sha256(r.encode()).hexdigest()==o['answer_sha256']: return r
    raise Exception(f'no {res}')

def serpentine_film(txt,F):
    o=F['observations.json']; w=o['width']; rows=sorted(o['rows'])
    img=[]
    for y,px,m in rows:
        v=[p^(m^17) for p in px]; img+=v[::-1] if y%2 else v
    a=''.join(o['alphabet'][img[i]] for i in o['indices'])
    assert hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256'],a
    return a

def glass_orchard_false_plates(txt,F):
    from PIL import Image
    c=F['plate-card.json']; frames=[]
    cols=[tuple(x[::-1]) for x in c['fiducial_bgr']]
    for n in range(4):
        im={k:Image.open(io.BytesIO(base64.b64decode(F[f'plate-{n}-{k}.bmp']['base64']))).convert('RGB') for k in ('exposed','reference')}
        W,H=im['reference'].size; r=im['reference'].load(); e=im['exposed'].load()
        pts=[[(x,y) for y in range(H) for x in range(W) if r[x,y]==col] for col in cols]
        S2=set(pts[2])
        for o in pts[0]:
            for a in pts[1]:
                ux,uy=a[0]-o[0],a[1]-o[1]
                if (ux and uy) or not(ux or uy): continue
                for v in ((-uy,ux),(uy,-ux)):
                    if (o[0]+v[0],o[1]+v[1]) not in S2: continue
                    cells=[(o[0]+x*ux+y*v[0],o[1]+x*uy+y*v[1]) for y in range(1,16) for x in range(1,16)]
                    if not all(0<=p<W and 0<=q<H for p,q in cells): continue
                    for off in range(3):
                        bits=''
                        for i,(p,q) in enumerate(cells[:208]):
                            x,y=i%15+1,i//15+1; ch=2-(x+2*y+off)%3
                            bits+=str((r[p,q][ch]^e[p,q][ch])&1)
                        b=int(bits,2).to_bytes(26,'big')
                        if b[1]==20 and b[0]<3 and zlib.crc32(b[:22])==int.from_bytes(b[22:],'big'):
                            frames.append((b[0],b[2:22]))
    frames=list(set(frames)); print('   frames',frames)
    good={(x[1]+y[1]+z[1]).decode() for x in frames for y in frames for z in frames if (x[0],y[0],z[0])==(0,1,2) and zlib.crc32(x[1]+y[1]+z[1])==int(c['combined_crc32'])}
    assert len(good)==1
    return good.pop()

def interaction_ghost(txt,F):
    import numpy as np
    j=F['samples.json']; R=j['rows']; X=np.array([r['features'] for r in R]); y=np.array([r['output'] for r in R]); n=len(R); need=n-j['corrupt_rows']
    rng=np.random.default_rng(1); mats={p:np.column_stack([np.ones(n),X,X[:,p[0]]*X[:,p[1]]]) for p in itertools.combinations(range(6),2)}
    print('   rows',n)
    for it in range(20000):
        for p,M in mats.items():
            S=rng.choice(n,8,replace=False)
            try: s=np.linalg.solve(M[S],y[S])
            except np.linalg.LinAlgError: continue
            r=np.rint(s)
            if np.abs(s-r).max()>1e-6 or np.abs(r).max()>j['bound']: continue
            ok=M@r==y
            if ok.sum()==need:
                return f"{p[0]},{p[1]}|"+','.join(str(int(v)) for v in r)+'|'+','.join(sorted(R[i]['id'] for i in range(n) if not ok[i]))
    raise Exception('nofit')

def sequence_alignment(txt,F):
    j=F['alignment.json']; a,b=j['first'],j['second']; S,D,I=j['substitution'],j['deletion'],j['insertion']; n,m=len(a),len(b)
    V=[[10**18]*(m+1) for _ in range(n+1)]; V[n][m]=0
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            if i<n: V[i][k]=min(V[i][k],D[a[i]]+V[i+1][k])
            if k<m: V[i][k]=min(V[i][k],I[b[k]]+V[i][k+1])
            if i<n and k<m: V[i][k]=min(V[i][k],S[a[i]][b[k]]+V[i+1][k+1])
    i=k=0; ops=''
    while i<n or k<m:
        if i<n and V[i][k]==D[a[i]]+V[i+1][k]: ops+='D'; i+=1
        elif k<m and V[i][k]==I[b[k]]+V[i][k+1]: ops+='I'; k+=1
        else: ops+='M'; i+=1; k+=1
    return f'{V[0][0]}|{ops}'

def trajectory_forge(txt,F):
    j=F['tracks.json']; fr=sorted(j['frames'],key=lambda f:f['tick']); x0,y0=j['anchored_position']
    P=[(f['tick'],{tuple(p) for p in f['points']}) for f in fr]; vl,vh=j['velocity_bounds']; al,ah=j['acceleration_bounds']; sols=[]
    for vx in range(vl,vh+1):
     for vy in range(vl,vh+1):
      for ax in range(al,ah+1):
       for ay in range(al,ah+1):
        path=[]
        for t,S in P:
            q=(x0+vx*t+ax*t*(t-1)//2, y0+vy*t+ay*t*(t-1)//2)
            if q not in S: break
            path.append(q)
        else: sols.append((vx,vy,ax,ay,path))
    assert len(sols)==1,len(sols); vx,vy,ax,ay,path=sols[0]
    return f'{x0},{y0},{vx},{vy},{ax},{ay}|'+';'.join(f'{a},{b}' for a,b in path)

def circular_multiplication(txt,F):
    o=F['observations.json']; p=o['p']; n=len(o['probes'][0][0])
    A=[];b=[]
    for x,y in o['probes']:
        for i in range(n): A.append([x[(i-j)%n] for j in range(n)]); b.append(y[i])
    k=inv_solve(A,b,p)
    assert all(sum(u*v for u,v in zip(r,k))%p==c for r,c in zip(A,b)),'faulty probes'
    out=[]
    for t in o['target']:
        out+=inv_solve([[k[(i-j)%n] for j in range(n)] for i in range(n)],t,p)
    m=bytes(out).rstrip(b'\0').decode()
    assert hashlib.sha256(m.encode()).hexdigest()==o['answer_sha256']
    return m

def cold_constellation_twin_plates(txt,F):
    import numpy as np
    c=F['catalog.json']; p=F['plate.json']
    ids=[s[0] for s in c['stars']]; Z=np.array([s[1]+1j*s[2] for s in c['stars']]); D=np.array([x+1j*y for x,y in p['detected_stars']]); Fd=np.array([x+1j*y for x,y in p['fiducials']])
    cand=[ids.index(i) for i in p['possible_fiducial_ids']]; lo,hi=p['scale_bounds']; tol=p['matching_tolerance']
    for refl in (False,True):
        C=Z.conj() if refl else Z; Cc=C[cand]
        for i,j in itertools.combinations(range(5),2):
            a=(Fd[j]-Fd[i])/(Cc[None,:]-Cc[:,None]+np.eye(len(cand))*1e-9)
            u,v=np.nonzero((np.abs(a)>=lo*.99)&(np.abs(a)<=hi*1.01))
            A=a[u,v]; B=Fd[i]-A*Cc[u]
            score=np.zeros(len(A),int)
            for k in range(5):
                if k in(i,j): continue
                score+=(np.abs(A[:,None]*Cc[None,:]+B[:,None]-Fd[k]).min(1)<12)
            for h in np.flatnonzero(score==3):
                a1,b1=A[h],B[h]
                for it in range(6):
                    d=np.abs(a1*C[:,None]+b1-np.concatenate([D,Fd])[None,:]); s,t=np.nonzero(d<(12 if it<3 else tol))
                    if len(s)<10: break
                    M=np.column_stack([C[s],np.ones(len(s))]); a1,b1=np.linalg.lstsq(M,np.concatenate([D,Fd])[t],rcond=None)[0]
                else:
                    d=np.abs(a1*C[:,None]+b1-D[None,:]); gen=sorted({ids[x] for x in np.nonzero(d<=tol)[0]})
                    df=np.abs(a1*C[:,None]+b1-Fd[None,:]); fid=sorted(ids[x] for x in np.nonzero(df<=tol)[0])
                    if len(fid)==5 and len(gen)>=40:
                        print('   constellation',len(gen),abs(a1),refl,set(fid)<=set(p['possible_fiducial_ids']),set(gen)&set(fid))
                        gen=[g for g in gen if g not in fid]; assert len(gen)==p['genuine_stars'],len(gen)
                        return ','.join(gen)+'|'+','.join(fid)
    raise Exception('nofit')

def binary_lattice(txt,F):
    import numpy as np
    j=F['binary-calibration.json']; w=j['width']; T=np.array(j['traces']); X,Y=T[:,0],T[:,1]; masks=[];cons=[]
    for i in range(w):
        f=np.zeros(1<<w,np.int32); np.add.at(f,X,1-2*((Y>>i)&1)); h=1
        while h<len(f):
            g=f.reshape(-1,2*h); a=g[:,:h].copy(); g[:,:h]=a+g[:,h:]; g[:,h:]=a-g[:,h:]; h*=2
        k=int(np.abs(f).argmax()); assert (len(T)-abs(f[k]))//2<=j['max_faults_per_output_bit']
        masks.append(k); cons.append(int(f[k]<0))
    out=[]
    for y in j['capture']:
        eq=[[(m>>b)&1 for b in range(w)] for m in masks]; x=inv_solve(eq,[((y>>i)&1)^cons[i] for i in range(w)],2)
        out.append(format(sum(v<<b for b,v in enumerate(x)),'05x'))
    return ','.join(out)

def phase_mesh(txt,F):
    from collections import Counter
    j=F['phase-mesh.json']; p=j['modulus']; a0,v0=j['anchor']; N=j['nodes']; adj={n:[] for n in N}; d={}
    for r in j['readings']:
        a,b,x=r['a'],r['b'],r['delta']; adj[b].append((a,x)); adj[a].append((b,-x%p)); d[a,b]=x; d[b,a]=-x%p
    ph={n:v0 if n==a0 else Counter((v0+d[a0,k]+d[k,n])%p for k in N if (a0,k) in d and (k,n) in d).most_common(1)[0][0] for n in N}
    for it in range(30):
        for n in N:
            if n!=a0: ph[n]=Counter((ph[a]+x)%p for a,x in adj[n]).most_common(1)[0][0]
    bad=sorted(r['id'] for r in j['readings'] if (ph[r['b']]-ph[r['a']])%p!=r['delta'])
    assert len(bad)==j['faults'],len(bad)
    return ','.join(str(ph[n]) for n in N)+'|'+','.join(bad)

def three_plane_watermark(txt,F):
    o=F['observations.json']; d=base64.b64decode(o['rgb']); w=o['width']
    for swap in (False,True):
        bits=''
        for a,b in o['fiducials']:
            x,y=(b,a) if swap else (a,b); i=3*(y*w+x); bits+=str((d[i]^d[i+1]^d[i+2])&1)
        s=bytes(int(bits[i:i+8],2) for i in range(0,len(bits)//8*8,8)).rstrip(b'\0')
        if hashlib.sha256(s).hexdigest()==o['answer_sha256']: return s.decode()
    raise Exception('wm')

def perspective_survey(txt,F):
    from fractions import Fraction as Q
    o=F['observations.json']; C=[(x,y,Q(u),Q(v)) for x,y,u,v in o['control']]; rng=random.Random(3)
    def eqs(x,y,u,v): return [([x,y,1,0,0,0,-u*x,-u*y],101*u),([0,0,0,x,y,1,-v*x,-v*y],101*v)]
    def solveq(E):
        M=[[Q(a) for a in r]+[Q(b)] for r,b in E]; n=8
        for c in range(n):
            piv=next((r for r in range(c,n) if M[r][c]),None)
            if piv is None: return None
            M[c],M[piv]=M[piv],M[c]; M[c]=[a/M[c][c] for a in M[c]]
            for r in range(n):
                if r!=c and M[r][c]: f=M[r][c]; M[r]=[a-f*b for a,b in zip(M[r],M[c])]
        return [r[n] for r in M]
    def app(h,x,y):
        den=h[6]*x+h[7]*y+101
        return None if den==0 else ((h[0]*x+h[1]*y+h[2])/den,(h[3]*x+h[4]*y+h[5])/den)
    for it in range(3000):
        h=solveq([e for c in rng.sample(C,4) for e in eqs(*c)])
        if h is None or sum(app(h,x,y)==(u,v) for x,y,u,v in C)<len(C)-5: continue
        t=tuple(Q(v) for v in o['photograph'])
        hits=[f'{x},{y}' for x in range(1,12) for y in range(1,12) if app(h,x,y)==t]
        assert len(hits)==1 and hashlib.sha256(hits[0].encode()).hexdigest()==o['answer_sha256'],hits
        return hits[0]
    raise Exception('nofit')

def hidden_dendrite(txt,F):
    from collections import defaultdict,Counter
    j=F['echo-ranges.json']; d=defaultdict(list)
    for a,b,h in j['replicates']: d[tuple(sorted((a,b)))].append(h)
    W={k:Counter(v).most_common(1)[0][0] for k,v in d.items()}
    cl={l:frozenset([l]) for l in j['leaves']}; out=[]
    for h,(a,b) in sorted((h,k) for k,h in W.items()):
        if cl[a]!=cl[b]:
            A,B=cl[a],cl[b]; assert all(W[tuple(sorted((x,y)))]==h for x in A for y in B)
            U=A|B
            for x in U: cl[x]=U
            out.append(f"{h}:{','.join(sorted(U))}")
    assert len(out)==len(j['leaves'])-1
    return ';'.join(out)

def sheared_codebook(txt,F):
    c=F['capture.json']; j=F['codebook-calibration.json']; T=j['training']
    def enc(n):
        d=[(n>>s)&1 for s in (3,2,1,0)]; w=[0]*8; w[3],w[5],w[6],w[7]=d
        for p in (1,2,4): w[p]=sum(w[i] for i in range(1,8) if i&p)&1
        return w[1:]
    perm=[];pol=[]
    for k in range(7):
        sc,i,q=max((sum(enc(n)[i]^q==o[k] for n,o in T),i,q) for i in range(7) for q in (0,1)); perm.append(i); pol.append(q)
    assert sorted(perm)==list(range(7))
    wc=int(c['word_count']); bits=c['bits']; tag={t['tag']:t['actual_plane'] for t in j['plane_tags']}
    pl={tag[t]:bits[i*wc:(i+1)*wc] for i,t in enumerate(c['planes'])}
    nib=[]
    for w in range(wc):
        cw=[0]*7
        for k in range(7): cw[perm[k]]=int(pl[k][w])^pol[k]
        best=min(range(16),key=lambda n:sum(a!=b for a,b in zip(enc(n),cw))); nib.append(best)
    b=bytes(nib[i]*16+nib[i+1] for i in range(0,wc,2))
    assert zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big'),b
    return f"{b[:-4].decode()}|{','.join(map(str,perm))}|{''.join(map(str,pol))}"

def stripe_morgue(txt,F):
    j=F['rack-card.json']; p=int(j['field']); deg=int(j['degree']); L=int(j['classification_tag_bytes']); G={}
    for n,v in F.items():
        if not n.startswith('shards/'): continue
        d=base64.b64decode(v['base64'])
        G.setdefault(d[:L],[]).append((n[7:-4],d[L],[int.from_bytes(d[L+1+2*i:L+3+2*i],'big') for i in range(20)]))
    chunks={}; bad=[]
    for tag,sh in G.items():
        sols=[]
        for ex in itertools.combinations(range(len(sh)),2):
            good=[s for i,s in enumerate(sh) if i not in ex]
            V=[[pow(x,e,p) for e in range(deg+1)] for _,x,_ in good]; co=[]
            for col in range(20):
                sol=inv_solve(V[:deg+1],[r[col] for _,_,r in good[:deg+1]],p)
                if any(sum(a*b for a,b in zip(sol,V[i]))%p!=good[i][2][col] for i in range(deg+1,len(good))): break
                co.append(sol)
            else: sols.append((ex,co))
        assert len(sols)==1,(tag,len(sh),len(sols))
        ex,co=sols[0]; bad+=[sh[i][0] for i in ex]
        b=bytes(co[c][r] for r in range(8) for c in range(20))
        n=b[1]; assert zlib.crc32(b[:2+n])==int.from_bytes(b[2+n:6+n],'big'); chunks[b[0]]=b[2:2+n].decode()
    assert sorted(chunks)==list(range(len(chunks)))
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))

def coupled_placement(txt,F):
    from ortools.sat.python import cp_model as cp
    j=F['placement.json']; D=j['distance']; P=j['placement']; W=j['interaction']; n=len(P)
    m=cp.CpModel(); x=[[m.NewBoolVar('') for s in range(n)] for i in range(n)]
    for i in range(n): m.AddExactlyOne(x[i]); m.AddExactlyOne([x[s][i] for s in range(n)])
    pos=[sum(s*x[i][s] for s in range(n)) for i in range(n)]; idx=[]
    obj=[]
    for i in range(n):
        for s in range(n):
            if P[i][s] is None: m.Add(x[i][s]==0)
            else: obj.append(P[i][s]*x[i][s])
    for a,b in itertools.combinations(range(n),2):
        if not W[a][b]: continue
        y={}
        for s in range(n):
            for t in range(n):
                if s!=t: y[s,t]=m.NewBoolVar('')
        for s in range(n):
            m.Add(sum(y[s,t] for t in range(n) if t!=s)==x[a][s]); m.Add(sum(y[t,s] for t in range(n) if t!=s)==x[b][s])
        obj+= [W[a][b]*D[s][t]*v for (s,t),v in y.items()]
    m.Minimize(sum(obj)); s=cp.CpSolver(); s.parameters.num_workers=8; assert s.Solve(m)==cp.OPTIMAL; cost=int(s.ObjectiveValue())
    a=[next(k for k in range(n) if s.Value(x[i][k])) for i in range(n)]
    return ','.join(map(str,a))+f'|{cost}'

def transposed_bitplanes(txt,F):
    c=F['card.json']; planes=[]
    for k in range(c['planes']):
        d=base64.b64decode(F[f'planes/{k}.rle']['base64']); bits=[]
        for i in range(0,len(d),5): bits+=[d[i]]*int.from_bytes(d[i+1:i+5],'little')
        planes.append(bits)
    exp=[sum(planes[k][i]<<k for k in range(8)) for i in range(c['size'])]
    inv={}
    for k in range(8):
        sc,j,q=max((sum(((a>>j)&1)^q==((b>>k)&1) for a,b in c['samples']),j,q) for j in range(8) for q in (0,1)); inv[k]=(j,q)
    assert len({j for j,q in inv.values()})==8
    data=bytes(sum((((e>>k)&1)^q)<<j for k,(j,q) in inv.items()) for e in exp)
    assert hashlib.sha256(data).hexdigest()==c['archive_sha256'],'digest'
    return data[256:304].decode()

def polyform_foundry(txt,F):
    from ortools.sat.python import cp_model as cp
    j=F['foundry.json']; W,H=j['width'],j['height']; holes={tuple(h) for h in j['holes']}; cells={(x,y) for x in range(W) for y in range(H)}-holes
    opts={}
    for i,sh in j['pieces'].items():
        s=set()
        for sw in (0,1):
            for a in (1,-1):
                for b in (1,-1):
                    T=[(a*(y if sw else x),b*(x if sw else y)) for x,y in sh]
                    for dx in range(-9,18):
                        for dy in range(-9,18):
                            c=frozenset((x+dx,y+dy) for x,y in T)
                            if c<=cells and tuple(j['anchors'][i]) in c: s.add(c)
        opts[i]=list(s)
    m=cp.CpModel(); v={(i,k):m.NewBoolVar('') for i in opts for k in range(len(opts[i]))}
    for i in opts: m.AddExactlyOne(v[i,k] for k in range(len(opts[i])))
    for c in cells: m.AddExactlyOne(v[i,k] for i,k in v if c in opts[i][k])
    s=cp.CpSolver(); assert s.Solve(m)==cp.OPTIMAL
    return '|'.join(i+':'+','.join(f'{x}.{y}' for x,y in sorted(next(opts[i][k] for k in range(len(opts[i])) if s.Value(v[i,k])),key=lambda c:(c[1],c[0]))) for i in sorted(opts))

def fracture_plane(txt,F):
    from functools import lru_cache
    j=F['polygon.json']; n=j['vertices']; C=j['diagonal_cost']
    def edge(a,b): return (0,()) if b-a==1 or (a==0 and b==n-1) else (C[a][b],((a,b),))
    @lru_cache(None)
    def f(a,b):
        if b-a<2: return (0,())
        best=None
        for k in range(a+1,b):
            l=f(a,k); r=f(k,b); e1=edge(a,k); e2=edge(k,b)
            c=(l[0]+r[0]+e1[0]+e2[0], tuple(sorted(l[1]+r[1]+e1[1]+e2[1])))
            if best is None or c<best: best=c
        return best
    c,d=f(0,n-1); assert len(d)==n-3
    return f"{c}|{','.join(f'{a}-{b}' for a,b in d)}"
