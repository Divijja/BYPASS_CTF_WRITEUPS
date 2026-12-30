def press(d):
    D=ev(d,'press.json');A=D['alphabet'];W=D['weights'];T=sum(W)
    from fractions import Fraction
    x=Fraction(int(D['tag_hex'],16),2**D['denominator_power']);out=''
    for _ in range(D['length']):
        c=0
        for s,w in zip(A,W):
            if x*T<c+w:break
            c+=w
        out+=s;x=(x*T-c)/w
    assert zlib.crc32(out.encode())==D['crc32'];return out
SOLVERS['press.json']=press

def linsolve(M,n):
    from fractions import Fraction
    M=[r[:] for r in M]
    for c in range(n):
        p=next((r for r in range(c,len(M)) if M[r][c]),None)
        if p is None:return None
        M[c],M[p]=M[p],M[c];M[c]=[v/M[c][c] for v in M[c]]
        for r in range(len(M)):
            if r!=c and M[r][c]:M[r]=[a-M[r][c]*b for a,b in zip(M[r],M[c])]
    return [M[i][n] for i in range(n)]
def homog(d):
    from fractions import Fraction as F
    import random
    D=ev(d,'observations.json');pts=[(x,y,F(u),F(v)) for x,y,u,v in D['control']]
    rows=lambda x,y,u,v:[[F(x),F(y),F(1),F(0),F(0),F(0),-u*x,-u*y,101*u],[F(0),F(0),F(0),F(x),F(y),F(1),-v*x,-v*y,101*v]]
    rnd=random.Random(1)
    for _ in range(5000):
        s=rnd.sample(pts,4);h=linsolve([r for p in s for r in rows(*p)],8)
        if not h:continue
        def m(x,y):
            q=h[6]*x+h[7]*y+101
            if q:return ((h[0]*x+h[1]*y+h[2])/q,(h[3]*x+h[4]*y+h[5])/q)
        if sum(m(p[0],p[1])==(p[2],p[3]) for p in pts)>=len(pts)-5:
            t=tuple(F(v) for v in D['photograph'])
            sols=[f"{x},{y}" for x in range(1,12) for y in range(1,12) if m(x,y)==t]
            assert len(sols)==1 and hashlib.sha256(sols[0].encode()).hexdigest()==D['answer_sha256'],sols
            return sols[0]
    raise Exception('no model')
SOLVERS['observations.json']=homog

def clocks(d):
    from fractions import Fraction as F
    D=ev(d,'observations.json');ch=collections.defaultdict(list)
    for c,t,l in D['tie_points']:ch[c].append((t,l))
    out=[]
    for c,l in json.loads(D['targets']) if isinstance(D['targets'],str) else D['targets']:
        P=ch[c];best=(0,None)
        for s in itertools.combinations(P,3):
            h=linsolve([[F(t*t),F(t),F(1),F(v)] for t,v in s],3)
            if not h or h[0]<=0 or any(x.denominator!=1 for x in h):continue
            n=sum(h[0]*t*t+h[1]*t+h[2]==v for t,v in P)
            if n>best[0]:best=(n,[int(x) for x in h])
        a,b,cc=best[1]
        import math
        r=math.isqrt(b*b-4*a*(cc-l))
        sols={t for t in ((-b+r)//(2*a),(-b-r)//(2*a)) if 0<=t<100000 and a*t*t+b*t+cc==l}
        if len(sols)!=1:sols={t for t in range(100000) if a*t*t+b*t+cc==l}
        assert len(sols)==1,(c,best,sols);out.append(str(sols.pop()))
    ans=','.join(out);assert hashlib.sha256(ans.encode()).hexdigest()==D['answer_sha256'];return ans
def observations(d):
    k=ev(d,'observations.json')
    if 'control' in k:return homog(d)
    if 'tie_points' in k:return clocks(d)
    print('UNKNOWN observations',list(k));raise Exception('unknown')
SOLVERS['observations.json']=observations

def offsets(d):
    import random
    D=ev(d,'observations.json');C=D['constraints'];C=json.loads(C) if isinstance(C,str) else C
    rnd=random.Random(2);nodes={x for c in C for x in c[:2]}
    for _ in range(20000):
        o=C[:];rnd.shuffle(o);par={x:(x,0) for x in nodes}
        def find(x):
            p,w=par[x]
            if p==x:return x,0
            r,w2=find(p);par[x]=(r,w+w2);return r,w+w2
        for a,b,v in o:
            ra,wa=find(a);rb,wb=find(b)
            if ra!=rb:par[rb]=(ra,wa+v-wb)
        if len({find(x)[0] for x in nodes})!=1:continue
        pos={x:find(x)[1] for x in nodes}
        if sum(pos[b]-pos[a]!=v for a,b,v in C)<=6:
            for rev in(False,True):
                ans=','.join(sorted(pos,key=pos.get,reverse=rev))
                if hashlib.sha256(ans.encode()).hexdigest()==D['answer_sha256']:return ans
    raise Exception('offsets fail')
_o=observations
def observations(d):
    if 'constraints' in ev(d,'observations.json'):return offsets(d)
    return _o(d)
SOLVERS['observations.json']=observations

def ring(d):
    D=ev(d,'observations.json');L=lambda v:json.loads(v) if isinstance(v,str) else v
    R=L(D['records']);I=L(D['indices'])
    for sg in(-1,1):
        cell=collections.defaultdict(collections.Counter)
        for s,r,f in R:
            for k in range(16):cell[(s+k)%101][f[(k+sg*r)%16]]+=1
        if all(i in cell for i in I):
            ans=','.join(str(cell[i].most_common(1)[0][0]) for i in I)
            if hashlib.sha256(ans.encode()).hexdigest()==D['answer_sha256']:return ans
    raise Exception('ring fail')
_o2=observations
def observations(d):
    if 'records' in ev(d,'observations.json'):return ring(d)
    return _o2(d)
SOLVERS['observations.json']=observations

def stripes(d):
    card=ev(d,'card.json');B=card['block_bytes'];S={}
    for e in d['evidence']:
        if 'base64' not in e or not e['name'].startswith('shards/'):continue
        b=base64.b64decode(e['base64'])
        if len(b)!=3+B+4 or zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'big'):continue
        S.setdefault(int.from_bytes(b[:2],'big'),{})[b[2]]=b[3:-4]
    out=b''
    for s in sorted(S):
        L=S[s];miss=[i for i in range(7) if i not in L];assert len(miss)<=1
        if miss:
            x=bytearray(B)
            for v in L.values():x=bytearray(a^c for a,c in zip(x,v))
            L[miss[0]]=bytes(x)
        out+=b''.join(L[i] for i in range(6))
    out=out[:card['size']]
    assert hashlib.sha256(out).hexdigest()==card['archive_sha256'],len(out)
    return out[256:304].decode()
SOLVERS['card.json']=stripes

def journal(d):
    import ast
    D=ev(d,'observations.json');L=lambda v:ast.literal_eval(v) if isinstance(v,str) else v
    init=L(D['initial']);J=L(D['journal'])
    for order in (sorted(J,key=lambda e:e[0]),J):
        try:
            fs={k:bytearray.fromhex(v) for k,v in init.items()};cp={}
            for e in order:
                op=e[1]
                if op=='xor':
                    n,o,h=e[2:]
                    for i,b in enumerate(bytes.fromhex(h)):fs[n][o+i]^=b
                elif op=='rename':fs[e[3]]=fs.pop(e[2])
                elif op=='checkpoint':cp[e[2]]={k:bytes(v) for k,v in fs.items()}
                elif op=='rollback':fs={k:bytearray(v) for k,v in cp[e[2]].items()}
                else:raise Exception('op '+op)
            ans=fs[D['target']].hex()
            if hashlib.sha256(ans.encode()).hexdigest()==D['answer_sha256']:return ans
        except KeyError:pass
    raise Exception('journal fail')
_o3=observations
def observations(d):
    if 'journal' in ev(d,'observations.json'):return journal(d)
    return _o3(d)
SOLVERS['observations.json']=observations

def lanes(d):
    import ast
    card=ev(d,'card.json');C=card['calibration'];n=card['width']
    C=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in C]
    files={int(e['name'].split('/')[1].split('.')[0]):base64.b64decode(e['base64']) for e in d['evidence'] if e['name'].startswith('lanes/')}
    W=len(files[0]);words=[bytearray(n) for _ in range(W)]
    for i in range(n):
        score,j,m=max((c,j,m) for j in range(n) for m,c in [collections.Counter(o[i]^w[j] for w,o in C).most_common(1)[0]])
        assert score>=len(C)-card['faults']
        for k in range(W):words[k][j]=files[i][k]^m
    out=b''.join(words)[:card['size']]
    assert hashlib.sha256(out).hexdigest()==card['archive_sha256']
    return out[256:304].decode()
def cards(d):
    c=ev(d,'card.json')
    if 'block_bytes' in c:return stripes(d)
    if 'calibration' in c:return lanes(d)
    raise Exception('unknown card')
SOLVERS['card.json']=cards

def frames(d):
    card=ev(d,'card.json');F={}
    for e in d['evidence']:
        if not e['name'].startswith('blocks/'):continue
        b=base64.b64decode(e['base64']);seq,pc,ln,crc=struct.unpack('>HIHI',b[:12]);c=b[12:]
        if len(c)!=ln:continue
        prev=0;p=bytearray()
        for x in c:
            prev=x^prev^((pc^(seq*41))&255);p.append(prev)
        if zlib.crc32(p)==crc:F[(seq,pc,crc)]=bytes(p)
    def walk(seq,pc):
        opts=[k for k in F if k[0]==seq and k[1]==pc]
        if not opts:yield [],pc
        for k in opts:
            for rest,end in walk(seq+1,k[2]):yield [F[k]]+rest,end
    for start in (0,1):
        for ch,end in walk(start,0):
            out=b''.join(ch)[:card['size']]
            if end==card['terminal_crc'] and hashlib.sha256(out).hexdigest()==card['archive_sha256']:return out[256:304].decode()
    raise Exception('frames fail %d'%len(F))
_c=cards
def cards(d):
    if 'terminal_crc' in ev(d,'card.json'):return frames(d)
    return _c(d)
SOLVERS['card.json']=cards

def affine(d):
    card=ev(d,'card.json');L=lambda v:json.loads(v) if isinstance(v,str) else v
    C=L(card['calibration'])
    c=next(base64.b64decode(e['base64']) for e in d['evidence'] if e['name']=='capture.bin')
    score,a,b=max((sum((a*x+b)%256==y for x,y in C),a,b) for a in range(1,256,2) for b in range(256))
    assert score>=len(C)-int(card['faults'])
    inv={(a*x+b)%256:x for x in range(256)};prev=int(card['initial_feedback']);out=bytearray()
    for y in c:out.append(inv[y]^prev);prev=y
    out=bytes(out)[:card['size']]
    assert hashlib.sha256(out).hexdigest()==card['archive_sha256']
    return out[256:304].decode()
_c2=cards
def cards(d):
    if 'initial_feedback' in ev(d,'card.json'):return affine(d)
    return _c2(d)
SOLVERS['card.json']=cards

def scan(d):
    D=ev(d,'observations.json');b=base64.b64decode(D['image']);R={}
    for m in re.finditer(re.escape(bytes.fromhex('9d5352')),b):
        s=m.end()
        if s+23>len(b):continue
        ln=b[s+22];e=s+23+ln
        if e+20>len(b):continue
        body=b[s:e];dg=b[e:e+16]
        if hashlib.sha256(body).digest()[:16]!=dg or zlib.crc32(body+dg)!=int.from_bytes(b[e+16:e+20],'big'):continue
        R[dg.hex()]=(int.from_bytes(b[s:s+2],'big'),b[s+6:s+22].hex(),b[s+23:e])
    cur=D['terminal'];out=[]
    while cur!='0'*32:
        seq,par,p=R[cur];out.append(p);cur=par
    ans=b''.join(out[::-1]).decode()
    assert hashlib.sha256(ans.encode()).hexdigest()==D['answer_sha256'];return ans
_o4=observations
def observations(d):
    if 'image' in ev(d,'observations.json'):return scan(d)
    return _o4(d)
SOLVERS['observations.json']=observations

def poly(d):
    D=ev(d,'observations.json');L=lambda v:json.loads(v) if isinstance(v,str) else v
    p=int(D['p']);xs=dict(L(D['lane_calibration']));S=collections.defaultdict(list)
    for s,l,v in L(D['packets']):S[s].append((xs[l],v))
    res=[]
    for s in sorted(S):
        P=S[s];cands=collections.Counter()
        for sub in itertools.combinations(P,6):
            M=[[pow(x,i,p) for i in range(6)]+[v] for x,v in sub]
            for c in range(6):
                r=next((r for r in range(c,6) if M[r][c]%p),None)
                if r is None:break
                M[c],M[r]=M[r],M[c];iv=pow(M[c][c],-1,p);M[c]=[a*iv%p for a in M[c]]
                for r in range(6):
                    if r!=c:M[r]=[(a-M[r][c]*b)%p for a,b in zip(M[r],M[c])]
            else:
                co=tuple(M[i][6] for i in range(6))
                cands[co]=sum(sum(k*pow(x,i,p) for i,k in enumerate(co))%p==v for x,v in P)
        res.append(cands.most_common(1)[0][0])
    for rv in(False,True):
        ans=''.join(chr(c) for co in res for c in (co[::-1] if rv else co))
        for a in (ans,ans.rstrip('\0')):
            if hashlib.sha256(a.encode()).hexdigest()==D['answer_sha256']:return a
    raise Exception('poly fail %r'%res)
_o5=observations
def observations(d):
    if 'packets' in ev(d,'observations.json'):return poly(d)
    return _o5(d)
SOLVERS['observations.json']=observations

def rows(d):
    D=ev(d,'observations.json');R=json.loads(D['rows']) if isinstance(D['rows'],str) else D['rows']
    G=collections.defaultdict(list)
    for s,k,pv,st,crc in R:G[(s,k,pv,crc)].append(st)
    res={}
    for (s,k,pv,crc),reps in sorted(G.items()):
        cols=[[v for v,_ in collections.Counter(c).most_common()] for c in zip(*reps)]
        for st in itertools.product(*cols):
            prev=pv;p=bytearray()
            for x in st:prev=x^prev^k;p.append(prev)
            if zlib.crc32(p)==crc:res.setdefault(s,bytes(p));break
    ans=b''.join(res[s] for s in sorted(res)).decode()
    for a in (ans,ans.rstrip('\0')):
        if hashlib.sha256(a.encode()).hexdigest()==D['answer_sha256']:return a
    raise Exception('rows fail')
_o6=observations
def observations(d):
    if 'rows' in ev(d,'observations.json'):return rows(d)
    return _o6(d)
SOLVERS['observations.json']=observations
