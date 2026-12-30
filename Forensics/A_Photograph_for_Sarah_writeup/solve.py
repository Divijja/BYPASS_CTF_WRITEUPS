"""A Photograph for Sarah: solves the whole challenge from the original BMP.

Usage:  python solve.py path/to/A_Photograph_for_Sarah.bmp    (needs numpy and pillow)
"""
import base64, collections, hashlib, hmac, io, itertools, json, random, struct, sys, zlib
import numpy as np
from PIL import Image


def open_page(notebook, n, answer):
    """Decrypt notebook page n with the previous stage's answer."""
    page = notebook['pages'][n - 1]
    raw = base64.b64decode(page['body'])
    key = hashlib.sha256(answer.encode() + bytes.fromhex(notebook['salt'])).digest()
    stream, counter = b'', 0
    while len(stream) < len(raw):
        stream += hmac.new(key, struct.pack('>HI', n, counter), hashlib.sha256).digest()
        counter += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(raw, stream)))
    assert hashlib.sha256(plain).hexdigest() == page['sha256']
    return plain


# ----------------------------------------------------------------------
# Stage 0: native token
def stage_00(path):
    d = open(path, 'rb').read()
    t = d[17838:]
    s = t[10:].decode('latin1')
    j, end = json.JSONDecoder().raw_decode(s)

    im = Image.open(path).convert('L')
    token = b''
    for p in j['panels']:
        i = p['panel']
        ref = lambda x, y: im.getpixel((i * 39 + x, y))
        neg = lambda x, y: im.getpixel((i * 39 + 20 + x, y))
        cal = p['calibration']
        # coordinate transform: brute force each output row
        rows = []
        for k in (2, 3):
            sols = [(a, b, c) for a in range(19) for b in range(19) for c in range(19)
                    if all((a * q[0] + b * q[1] + c) % 19 == q[k] for q in cal)]
            assert len(sols) == 1, (i, sols[:5])
            rows.append(sols[0])
        (a, b, c), (e, f, g) = rows
        T = lambda x, y: ((a * x + b * y + c) % 19, (e * x + f * y + g) % 19)
        pairs = [(ref(q[0], q[1]), neg(q[2], q[3])) for q in cal]
        br = [(m, o) for m in range(1, 251) for o in range(251)
              if all((m * u + o) % 251 == v for u, v in pairs)]
        assert len(br) == 1, (i, br[:5])
        m, o = br[0]
        inv = pow(m, -1, 251)
        bits = ''
        for x, y in p['readout']:
            adj = (neg(*T(x, y)) - o) * inv % 251
            diff = (adj - ref(x, y) + 125) % 251 - 125
            assert diff in (1, -1), (i, x, y, diff)
            bits += '1' if diff == 1 else '0'
        chunk = int(bits, 2).to_bytes(len(bits) // 8, 'big')
        token += chunk
    return (token.hex())


# ----------------------------------------------------------------------
# Stage 1: fiducial plates
def stage_01(page):
    plates = {}
    for e in json.loads(page)['evidence']:
        if 'base64' in e: plates[e['name']] = base64.b64decode(e['base64'])
    cols = [(51,249,13),(74,17,241),(251,69,42)]
    frames = []
    for pl in range(4):
        r = Image.open(io.BytesIO(plates['plate-%d-reference.bmp' % pl])).convert('RGB').load()
        x = Image.open(io.BytesIO(plates['plate-%d-exposed.bmp' % pl])).convert('RGB').load()
        pts = [[(i,j) for j in range(128) for i in range(128) if r[i,j]==c] for c in cols]
        for o,a,b in itertools.product(*pts):
            u=(a[0]-o[0],a[1]-o[1]); v=(b[0]-o[0],b[1]-o[1])
            if u[0]*v[0]+u[1]*v[1] or (u[0] and u[1]) or (v[0] and v[1]) or abs(sum(u))!=abs(sum(v)) or not sum(u): continue
            if not all(0<=o[k]+15*u[k]+15*v[k]<128 for k in (0,1)): continue
            for c in range(3):
                bits=''
                for Y in range(1,16):
                    for X in range(1,16):
                        p=(o[0]+X*u[0]+Y*v[0], o[1]+X*u[1]+Y*v[1])
                        ch=(X+2*Y+c)%3   # BGR index
                        bits+=str((x[p][2-ch]^r[p][2-ch])&1)
                f=int(bits[:208],2).to_bytes(26,'big')
                if f[1]==20 and f[0]<3 and zlib.crc32(f[:22])==int.from_bytes(f[22:],'big'):
                    frames.append((pl,c,f[0],f[2:22]))
    for t in itertools.product(*[[f[3] for f in frames if f[2]==i] for i in range(3)]):
        m=b''.join(t)
        if zlib.crc32(m)==721460532: return (m.decode())


# ----------------------------------------------------------------------
# Stage 2: star match
def stage_02(page):
    o=json.loads(page)
    cat=o['evidence'][0]['json']['stars']; pl=o['evidence'][1]['json']
    ids=[c[0] for c in cat]; C=np.array([complex(c[1],c[2]) for c in cat])
    D=np.array([complex(*p) for p in pl['detected_stars']]); F=np.array([complex(*p) for p in pl['fiducials']])
    cand=[ids.index(i) for i in pl['possible_fiducial_ids']]
    res={}
    for refl in (False,True):
        K=np.conj(C) if refl else C
        Kc=K[cand]
        for i,j in itertools.permutations(range(len(cand)),2):
            a=(F[1]-F[0])/(Kc[j]-Kc[i])
            if not 0.75<abs(a)<2.5: continue
            b=F[0]-a*Kc[i]
            T=a*Kc+b
            dist=np.abs(F[2:,None]-T[None,:])
            if (dist.min(1)<25).all():
                m=[i,j]+list(dist.argmin(1))
                if len(set(m))<5: continue
                A=np.c_[Kc[m],np.ones(5)]
                a2,b2=np.linalg.lstsq(A,F,rcond=None)[0]
                # match all detections, iterate
                for it in range(6):
                    T=a2*K+b2
                    allD=np.r_[D,F]
                    dd=np.abs(T[None,:]-allD[:,None])
                    nn=dd.argmin(1); md=dd[np.arange(len(allD)),nn]
                    ok=md<= (8 if it<3 else 4.0)
                    if ok.sum()<3: break
                    a2,b2=np.linalg.lstsq(np.c_[K[nn[ok]],np.ones(ok.sum())],allD[ok],rcond=None)[0]
                nd=ok[:len(D)].sum(); nf=ok[len(D):].sum()
                if nf==5 and nd>=30:
                    stars=sorted(ids[k] for k in nn[:len(D)][ok[:len(D)]])
                    fid=sorted(ids[k] for k in nn[len(D):])
                    res[(tuple(stars),tuple(fid))]=(refl,abs(a2),nd,md[ok].max(),all(ids.index(f) in cand for f in fid))
    for k,v in res.items():
        return (','.join(k[0])+'|'+','.join(k[1]))


# ----------------------------------------------------------------------
# Stage 3: two instruments
def stage_03(page):
    o=json.loads(page); ev={e['name']:e['json'] for e in o['evidence']}
    cal=ev['calibration.json']; A=ev['instrument-a.json']; B=ev['instrument-b.json']
    fp=cal['feature_pairs']
    perm=[max(range(8),key=lambda c:sum(p['sensor_b'][i]==p['canonical'][c] for p in fp)) for i in range(8)]
    q=cal['quantum']; gc=cal['gain_calibration']
    gs=[(g,b) for g in cal['gain_options'] for b in range(cal['bias_bounds'][0],cal['bias_bounds'][1]+1)
        if sum((g*r['level']+b)//q*q!=r['reading'] for r in gc)<=cal['gain_faults']]
    XA=np.array([[1]+r['features'] for r in A['rows']]); ya=np.array([r['reading'] for r in A['rows']])
    XB=np.zeros((len(B['rows']),9),int); XB[:,0]=1
    for k,r in enumerate(B['rows']):
        for i,c in enumerate(perm): XB[k,1+c]=r['features'][i]
    yb=np.array([r['reading'] for r in B['rows']])
    models=set(); random.seed(1)
    for t in range(100000):
        s=random.sample(range(len(ya)),9)
        try: m=np.linalg.solve(XA[s],ya[s])
        except np.linalg.LinAlgError: continue
        r=np.rint(m).astype(int)
        if np.abs(m-r).max()<1e-6 and np.abs(r).max()<=27: models.add(tuple(r))
    for m in models:
        m=np.array(m)
        ra=[r['id'] for r,ok in zip(A['rows'],XA@m==ya) if not ok]
        for g,b in gs:
            rb=[r['id'] for r,ok in zip(B['rows'],(g*(XB@m)+b)//q*q==yb) if not ok]
            if len(ra)==A['bad_count'] and len(rb)==B['bad_count']:
                return (','.join(map(str,m))+'|'+','.join(map(str,perm))+'|%d,%d|'%(g,b)+','.join(sorted(ra+rb)))


# ----------------------------------------------------------------------
# Stage 4: mural tiles
def stage_04(page):
    o=json.loads(page)
    card=o['evidence'][0]['json']; N=card['size']; th=card['threshold']
    tiles={}
    for e in o['evidence'][1:]:
        tiles[e['name'].split('/')[1][:-4]]=np.array(Image.open(io.BytesIO(base64.b64decode(e['base64']))).convert('RGB')).astype(int)
    def edges(a):
        return [a[0,1:-1], a[1:-1,-1], a[-1,1:-1][::-1], a[1:-1,0][::-1]]  # T R B L clockwise
    ori=[(t,k,edges(np.rot90(a,-k))) for t,a in tiles.items() for k in range(4)]
    E=np.array([x[2] for x in ori]); n=len(ori)
    dark=(E.max(axis=(2,3))<=6)
    def compat(s1,s2):
        d=np.stack([np.abs(E[i,s1][None]-E[:,s2][:,::-1]).sum(axis=(1,2)) for i in range(n)])
        return (d<=th)&~dark[:,s1][:,None]&~dark[:,s2][None,:]
    H=compat(1,3); V=compat(2,0)
    tid=np.array([list(tiles).index(x[0]) for x in ori])
    dom=[]
    for r in range(N):
        for c in range(N):
            m=(dark[:,0]==(r==0))&(dark[:,2]==(r==N-1))&(dark[:,3]==(c==0))&(dark[:,1]==(c==N-1))
            if r==0 and c==0: m&=np.array([x[0]==card['anchor'] for x in ori])
            dom.append(m)
    sols=[]
    def solve(dom,done):
        if len(sols)>1: return
        if len(done)==N*N: sols.append(dict(done)); return
        p=min((i for i in range(N*N) if i not in done), key=lambda i:dom[i].sum())
        r,c=divmod(p,N)
        for o_ in np.flatnonzero(dom[p]):
            nd=[d&(tid!=tid[o_]) for d in dom]
            nd[p]=np.zeros(n,bool); nd[p][o_]=True
            if c<N-1: nd[p+1]=nd[p+1]&H[o_]
            if c>0: nd[p-1]=nd[p-1]&H[:,o_]
            if r<N-1: nd[p+N]=nd[p+N]&V[o_]
            if r>0: nd[p-N]=nd[p-N]&V[:,o_]
            done[p]=o_
            if all(nd[i].any() for i in range(N*N) if i not in done): solve(nd,done)
            del done[p]
    sys.setrecursionlimit(1000)
    solve(dom,{})
    return (','.join('%s:%d'%ori[sols[0][i]][:2] for i in range(N*N)))


# ----------------------------------------------------------------------
# Stage 5: gf2 affine
def stage_05(page):
    o=json.loads(page); d=o['evidence'][0]['json']
    T=d['traces']; W=20; F=d['max_faults_per_output_bit']; random.seed(0)
    def rref(rows,n):
        piv={}
        for v,b in rows:
            for p,(pv,pb) in piv.items():
                if v>>p&1: v^=pv; b^=pb
            if not v: continue
            p=v.bit_length()-1
            for q in list(piv):
                if piv[q][0]>>p&1: piv[q]=(piv[q][0]^v,piv[q][1]^b)
            piv[p]=(v,b)
        if len(piv)<n: return None
        return sum(piv[i][1]<<i for i in range(n))
    M=[]
    for j in range(W):
        while True:
            s=random.sample(T,30)
            sol=rref([(x|1<<W,y>>j&1) for x,y in s],W+1)
            if sol is None: continue
            e=sum((bin((x|1<<W)&sol).count('1')&1)!=(y>>j&1) for x,y in T)
            if e<=F: break
        M.append(sol)
    out=[]
    for y in d['capture']:
        out.append(rref([(M[j]&((1<<W)-1), (y>>j&1)^(M[j]>>W&1)) for j in range(W)],W))
    return (','.join('%05x'%x for x in out))


# ----------------------------------------------------------------------
# Stage 6: survey frames
def stage_06(page):
    o=json.loads(page); ev={e['name']:e['json'] for e in o['evidence']}
    R=ev['beacon-ranges.json']; C=ev['relative-control.json']
    Ms=[]
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1,-1),repeat=3):
            m=np.zeros((3,3),int)
            for i in range(3): m[i,p[i]]=s[i]
            Ms+= [k*m for k in C['scales']]
    known={'F0':(np.eye(3,dtype=int),np.zeros(3,int))}
    glob=lambda f,x: known[f][0]@np.array(x)+known[f][1]
    while len(known)<5:
        best=None
        for f in C['frames']:
            if f in known: continue
            L=[];G=[]
            for t in C['ties']:
                for me,ot in (('a','b'),('b','a')):
                    if t[me]==f and t[ot] in known: L.append(t[me+'_local']); G.append(glob(t[ot],t[ot+'_local']))
            if not L: continue
            L=np.array(L);G=np.array(G)
            for M in Ms:
                T=G-L@M.T
                v,c=collections.Counter(map(tuple,T)).most_common(1)[0]
                if not best or c>best[0]: best=(c,f,M,np.array(v))
        known[best[1]]=(best[2],best[3])
    bad=[t['id'] for t in C['ties'] if (glob(t['a'],t['a_local'])!=glob(t['b'],t['b_local'])).any()]
    S=R['stations']; P=np.array([glob(s['frame'],s['local']) for s in S]); r=np.array([s['squared_range'] for s in S])
    random.seed(0); found={}
    lo,hi=R['bounds']
    for it in range(100000):
        i=random.sample(range(len(S)),4)
        A=2*(P[i[1:]]-P[i[0]]); b=(P[i[1:]]**2).sum(1)-(P[i[0]]**2).sum()-r[i[1:]]+r[i[0]]
        try: x=np.linalg.solve(A,b)
        except np.linalg.LinAlgError: continue
        x=np.rint(x).astype(int)
        ok=((P-x)**2).sum(1)==r
        if ok.sum()>=10: found[tuple(x)]=ok
    for x,ok in found.items():
        if ok.sum()==R['genuine_ranges'] and all(lo<=v<=hi for v in x):
            # page 7 only opens with EVERY non-fitting station (false beacon + altered)
            bad_r=sorted(S[k]['id'] for k in range(len(S)) if not ok[k])
            return ('%d,%d,%d|'%x+','.join(sorted(bad))+'|'+','.join(bad_r))


# ----------------------------------------------------------------------
# Stage 7: polynomial shards
def stage_07(page):
    o=json.loads(page); card=o['evidence'][0]['json']; p=257; K=8
    G=collections.defaultdict(list)
    for e in o['evidence'][1:]:
        b=base64.b64decode(e['base64']); tag=b[:10]; x=b[10]
        G[tag].append((e['name'].split('/')[1][:-4], x, [int.from_bytes(b[11+2*i:13+2*i],'big') for i in range(20)]))
    def solve(pts,col):
        M=[[pow(x,i,p) for i in range(K)]+[v[col]] for _,x,v in pts]
        for c in range(K):
            r=next(r for r in range(c,K) if M[r][c]); M[c],M[r]=M[r],M[c]
            inv=pow(M[c][c],-1,p); M[c]=[a*inv%p for a in M[c]]
            for r in range(K):
                if r!=c and M[r][c]:
                    f=M[r][c]; M[r]=[(a-f*b)%p for a,b in zip(M[r],M[c])]
        return [M[i][K] for i in range(K)]
    ev=lambda c,x: sum(a*pow(x,i,p) for i,a in enumerate(c))%p
    chunks={}; badids=[]
    for tag,pts in G.items():
        res=None
        for bad in itertools.combinations(range(len(pts)),2):
            good=[q for i,q in enumerate(pts) if i not in bad]
            c=solve(good[:K],0)
            if all(ev(c,x)==v[0] for _,x,v in good):
                cs=[solve(good[:K],j) for j in range(20)]
                if all(ev(cs[j],x)==v[j] for _,x,v in good for j in range(20)):
                    res=(bad,cs);break
        if not res: continue
        bad,cs=res
        data=bytes(cs[j][i] for i in range(K) for j in range(20))
        idx,L=data[0],data[1]
        if zlib.crc32(data[:2+L])!=int.from_bytes(data[2+L:6+L],'big') or any(data[6+L:]): continue
        chunks[idx]=data[2:2+L].decode(); badids+=[pts[i][0] for i in bad]
    return (''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(badids)))


# ----------------------------------------------------------------------
# Stage 8: detector grid
def stage_08(page):
    o=json.loads(page); d=o['evidence'][0]['json']; m=d['measurements']
    A=np.array([x['mask'] for x in m],float); b=np.array([x['reading'] for x in m],float)
    T=[];t=[]
    for r in range(6): v=np.zeros(36); v[r*6:r*6+6]=1; T.append(v); t.append(d['row_totals'][r])
    for c in range(6): v=np.zeros(36); v[c::6]=1; T.append(v); t.append(d['column_totals'][c])
    T=np.array(T);t=np.array(t)
    random.seed(0)
    for it in range(200000):
        s=random.sample(range(len(m)),30)
        x=np.linalg.lstsq(np.r_[T,A[s]],np.r_[t,b[s]],rcond=None)[0]
        g=np.rint(x)
        if g.min()<0 or g.max()>3 or (T@g!=t).any(): continue
        bad=np.flatnonzero(A@g!=b)
        if len(bad)<=d['faults']:
            return (''.join(str(int(v)) for v in g)+'|'+','.join(sorted(m[i]['id'] for i in bad))); break


# ----------------------------------------------------------------------
# Stage 9: interaction model
def stage_09(page):
    o=json.loads(page); d=o['evidence'][0]['json']; R=d['rows']
    F=np.array([r['features'] for r in R]); y=np.array([r['output'] for r in R],float); random.seed(0)
    for it in range(20000):
        s=random.sample(range(len(R)),10)
        for i,j in itertools.combinations(range(6),2):
            A=np.c_[np.ones(len(R)),F,F[:,i]*F[:,j]]
            x=np.linalg.lstsq(A[s],y[s],rcond=None)[0]; g=np.rint(x)
            if np.abs(g).max()>d['bound'] or np.abs(x-g).max()>1e-6: continue
            bad=np.flatnonzero(A@g!=y)
            if len(bad)==d['corrupt_rows']:
                return ('%d,%d|'%(i,j)+','.join(str(int(v)) for v in g)+'|'+','.join(sorted(R[k]['id'] for k in bad))); break
        else: continue


# ----------------------------------------------------------------------
# Stage 10: registry match
def stage_10(page):
    o=json.loads(page); ev={e['name']:e['json'] for e in o['evidence']}
    L=ev['left-register.json']['records']; Rr=ev['right-register.json']; R=Rr['records']; cal=Rr['calibration']
    ax=[]
    for i in range(5):
        c,key=max((collections.Counter(r[i]-s*l[k] for l,r in cal).most_common(1)[0][::-1], (k,s)) for k in range(5) for s in (1,-1))
        ax.append((key[0],key[1],c[1]))
    pairs=[]
    for l in L:
        t=[s*l['signature'][k]+off for k,s,off in ax]
        m=[r['id'] for r in R if sum(a==b for a,b in zip(t,r['signature']))>=4]
        assert len(m)==1,(l,m)
        pairs.append((l['id'],m[0]))
    assert len({b for a,b in pairs})==len(pairs)
    return (','.join('%s:%s'%p for p in sorted(pairs)))


# ----------------------------------------------------------------------
# Stage 11: placement qap
def stage_11(page):
    o=json.loads(page); d=o['evidence'][0]['json']; n=11
    D=np.array(d['distance']); W=np.array(d['interaction'])
    P=np.array([[10**8 if v is None else v for v in r] for r in d['placement']])
    tail=np.array(list(itertools.permutations(range(8))),np.int8)
    best=10**12; res=[]
    for head in itertools.permutations(range(n),3):
        if any(P[i,head[i]]>=10**8 for i in range(3)): continue
        rest=np.array([s for s in range(n) if s not in head])
        S=rest[tail]
        cost=np.full(len(S),sum(P[i,head[i]] for i in range(3))+sum(W[i,j]*D[head[i],head[j]] for i in range(3) for j in range(i+1,3)),np.int64)
        for a in range(8):
            i=a+3; col=S[:,a]
            cost+=P[i,col]
            for h in range(3): cost+=W[h,i]*D[head[h],col]
            for b in range(a): cost+=W[b+3,i]*D[S[:,b],col]
        m=cost.min()
        if m<best: best=m;res=[]
        if m==best: res+=[list(head)+S[k].tolist() for k in np.flatnonzero(cost==m)]
    assert len(res)==1
    return (','.join(map(str,res[0]))+'|%d'%best)


# ----------------------------------------------------------------------
# Stage 12: point clouds
def stage_12(page):
    o=json.loads(page); d=o['evidence'][0]['json']; G=d['global']; out=[]
    for s in sorted(d['scans'],key=lambda s:s['id']):
        hits=[]
        for p in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                c=collections.Counter(tuple(g[i]-sg[i]*l[p[i]] for i in range(3)) for g in G for l in s['points'])
                t,n=c.most_common(1)[0]
                if n>=d['matching_points']: hits.append((p,sg,t,n))
        p,sg,t,n=hits[0]
        out.append(s['id']+':'+','.join(map(str,p+sg+t)))
    return (';'.join(out))


# ----------------------------------------------------------------------
# Stage 13: row masks
def stage_13(page):
    d = json.loads(page)['evidence'][0]['json']
    flat = []
    for y, pixels, mask in sorted(d['rows']):
        if y % 2:                       # odd rows were scanned in reverse
            pixels = pixels[::-1]
        flat += [v ^ mask ^ 17 for v in pixels]
    answer = ''.join(d['alphabet'][flat[i]] for i in d['indices'])
    assert hashlib.sha256(answer.encode()).hexdigest().startswith(d['answer_sha256'])
    return answer


# ----------------------------------------------------------------------
# Stage 14: film archive
def stage_14(page):
    o=json.loads(page); ev={e['name']:e for e in o['evidence']}; c=ev['card.json']['json']
    im=Image.open(io.BytesIO(base64.b64decode(ev['film.ppm']['base64']))).convert('RGB')
    m={v:k['nibble'] for k in c['calibration'] for v in k['samples']}
    W,H=im.size; nib=[]
    for y in range(H):
        row=[m[im.getpixel((x,y))[0]] for x in range(W)]
        s=c['row_left_shifts'][y]; nib+=row[-s:]+row[:-s]
    data=bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib),2))[:c['size']]
    assert hashlib.sha256(data).hexdigest()==c['archive_sha256']
    return (data[256:304].decode('ascii'))


# ----------------------------------------------------------------------
# Stage 15: scanline shifts
def stage_15(page):
    o=json.loads(page); d=o['evidence'][0]['json']; A=d['alphabet']; W=d['width']; s=''
    for ref,b,c in d['scans']:
        miss=[sum(b[i]!=ref[(i+k)%W] for i in range(W)) for k in range(W)]
        k=min(range(W),key=miss.__getitem__); assert miss[k]==15,miss[k]
        s+=A[k-1]
    return (s)


# ----------------------------------------------------------------------
# Stage 16: parity fiducials
def stage_16(page):
    d = json.loads(page)['evidence'][0]['json']
    raw = base64.b64decode(d['rgb'])
    bits = ''
    for x, y in d['fiducials']:
        i = (y * 32 + x) * 3
        bits += str(sum(v & 1 for v in raw[i:i + 3]) & 1)
    answer = int(bits, 2).to_bytes(len(bits) // 8, 'big')
    assert hashlib.sha256(answer).hexdigest() == d['answer_sha256']
    return answer.decode()


# ----------------------------------------------------------------------
# Stage 17: ultrametric tree
def stage_17(page):
    o=json.loads(page); d=o['evidence'][0]['json']
    M=collections.defaultdict(list)
    for a,b,h in d['replicates']: M[frozenset((a,b))].append(h)
    D={k:sorted(v)[len(v)//2] for k,v in M.items()}
    assert all(collections.Counter(v)[D[k]]>=5 for k,v in M.items())
    cl={l:{l} for l in d['leaves']}; out=[]
    for h in sorted(set(D.values())):
        pr=[k for k,v in D.items() if v==h]
        a,b=tuple(pr[0]); A,B=cl[a],cl[b]
        assert A is not B and len(pr)==len(A)*len(B) and all(D[frozenset((x,y))]==h for x in A for y in B)
        C=A|B
        for x in C: cl[x]=C
        out.append('%d:%s'%(h,','.join(sorted(C))))
    assert len(out)==len(d['leaves'])-1
    return (';'.join(out))


# ----------------------------------------------------------------------
# Stage 18: exact cover
def stage_18(page):
    o=json.loads(page); d=o['evidence'][0]['json']; W,H=d['width'],d['height']
    free=frozenset((x,y) for x in range(W) for y in range(H))-{tuple(h) for h in d['holes']}
    P={}
    for k,cells in d['pieces'].items():
        a=tuple(d['anchors'][k]); pl=set()
        for swap in (0,1):
            for sx in (1,-1):
                for sy in (1,-1):
                    s=[((y if swap else x)*sx,(x if swap else y)*sy) for x,y in cells]
                    for cx,cy in s:
                        q=frozenset((x-cx+a[0],y-cy+a[1]) for x,y in s)
                        if q<=free: pl.add(q)
        P[k]=list(pl)
    sols=[]
    def go(rem,used,sol):
        if len(sols)>1: return
        if not rem:
            if len(sol)==len(P): sols.append(dict(sol))
            return
        cover={c:[] for c in rem}
        for k,l in P.items():
            if k in sol: continue
            ok=[q for q in l if q<=rem]
            if not ok: return
            for q in ok:
                for c in q: cover[c].append((k,q))
        c=min(cover,key=lambda c:len(cover[c]))
        for k,q in cover[c]:
            sol[k]=q; go(rem-q,used,sol); del sol[k]
    go(free,None,{})
    assert len(sols)==1
    return ('|'.join(k+':'+','.join('%d.%d'%c for c in sorted(sols[0][k],key=lambda c:(c[1],c[0]))) for k in sorted(P)))


# ----------------------------------------------------------------------
# Stage 19: phase mesh
def stage_19(page):
    o=json.loads(page); d=o['evidence'][0]['json']; p=d['modulus']; N=d['nodes']; R=d['readings']
    a,v=d['anchor']; adj=collections.defaultdict(dict)
    for r in R: adj[r['a']][r['b']]=r['delta']; adj[r['b']][r['a']]=(-r['delta'])%p
    ph={n:(v+adj[a].get(n,0))%p for n in N}
    for it in range(50):
        for n in N:
            if n==a: continue
            ph[n]=collections.Counter((ph[m]-adj[n][m])%p for m in adj[n]).most_common(1)[0][0]
    bad=[r['id'] for r in R if (ph[r['b']]-ph[r['a']]-r['delta'])%p]
    assert len(bad)==d['faults']
    return (','.join(str(ph[n]) for n in N)+'|'+','.join(sorted(bad)))


# ----------------------------------------------------------------------
# Stage 20: damaged copies
def stage_20(page):
    o=json.loads(page); d=o['evidence'][0]['json']; A=d['alphabet']; n=d['original_length']
    def ed(a,b):
        p=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            q=[i]
            for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
            p=q
        return p[-1]
    out={}
    for r in d['records']:
        C=r['copies']; res=set()
        for c in sorted(C,key=len,reverse=True):
            if len(c)==n+1: base=[c[:i]+c[i+1:] for i in range(len(c))]
            else: base=[c[:i]+x+c[i:] for i in range(len(c)+1) for x in A]
            for s in set(base):
                for i in range(n):
                    for x in A:
                        t=s[:i]+x+s[i+1:]
                        if zlib.crc32(t.encode())==r['crc32'] and all(ed(t,k)<=2 for k in C): res.add(t)
            if res: break
        assert len(res)==1,(r['index'],res)
        out[r['index']]=res.pop()
    return (''.join(out[i] for i in sorted(out)))


# ----------------------------------------------------------------------
def main(path):
    data = open(path, 'rb').read()
    notebook = json.JSONDecoder().raw_decode(data[17848:].decode('latin1'))[0]['notebook']
    stages = [stage_01, stage_02, stage_03, stage_04, stage_05, stage_06, stage_07, stage_08, stage_09, stage_10, stage_11, stage_12, stage_13, stage_14, stage_15, stage_16, stage_17, stage_18, stage_19, stage_20]
    answer = stage_00(path)
    for n in range(1, 21):
        print('solving page', n, flush=True)
        answer = stages[n - 1](open_page(notebook, n, answer))
    print(open_page(notebook, 21, answer).decode())


if __name__ == '__main__':
    main(sys.argv[1])
