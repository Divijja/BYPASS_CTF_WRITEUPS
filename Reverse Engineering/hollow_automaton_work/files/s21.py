def sable(D,spec):
    o=D['parallel-corpus.json'];N={};V={}
    isn=lambda w:w[:2] in('qu','za')
    for e in o['examples']:
        s,sn,v,ob,on,t=e['gloss'];w=e['utterance'].split()
        for x in w:
            if isn(x):
                val=(s,sn) if x[:2]=='qu' else (ob,on)
                if '?' not in val[0]: assert N.setdefault(x[2:],val)==val,(x,val,N[x[2:]])
            else:
                if v!='?':assert V.setdefault(x[:-2],v)==v
                V.setdefault('tense'+x[-2:],t);assert V['tense'+x[-2:]]==t
    out=[]
    for q in o['queries']:
        w=(q['utterance'] if isinstance(q,dict) else q).split()
        subj=next(x for x in w if x[:2]=='qu');obj=next(x for x in w if x[:2]=='za');vb=next(x for x in w if not isn(x))
        s,sn=N[subj[2:]];ob,on=N[obj[2:]]
        out.append('-'.join([s,sn,V[vb[:-2]],ob,on,V['tense'+vb[-2:]]]).lower())
    return '|'.join(out)
SOLVERS['Sable Grammar: Fractured Dialects']=sable
def orchard(D,spec):
    card=D['plate-card.json']
    def bmp(n):
        b=base64.b64decode(D[n]['base64']);off=int.from_bytes(b[10:14],'little');w=int.from_bytes(b[18:22],'little',signed=True);h=int.from_bytes(b[22:26],'little',signed=True)
        stride=(w*3+3)//4*4;a=np.frombuffer(b[off:off+stride*abs(h)],dtype=np.uint8).reshape(abs(h),stride)[:,:w*3].reshape(abs(h),w,3)
        return a[::-1] if h>0 else a
    frames=[]
    for p in range(4):
        E=bmp('plate-%d-exposed.bmp'%p);R_=bmp('plate-%d-reference.bmp'%p);h,w=E.shape[:2]
        pts=[[(int(x),int(y)) for y,x in zip(*np.nonzero((R_==np.array(c,dtype=np.uint8)).all(2)))] for c in card['fiducial_bgr']]
        S2=set(pts[2]);X=E^R_;found=[]
        for A in pts[0]:
            for B in pts[1]:
                ux,uy=B[0]-A[0],B[1]-A[1]
                if (ux and uy) or not (ux or uy):continue
                for vx,vy in((-uy,ux),(uy,-ux)):
                    if (A[0]+vx,A[1]+vy) not in S2:continue
                    if not all(0<=A[0]+i*ux+j*vx<w and 0<=A[1]+i*uy+j*vy<h for i in(0,15) for j in(0,15)):continue
                    for c in range(3):
                        bits=''.join(str(int(X[A[1]+y*uy+x*vy if False else A[1]+x*uy+y*vy, A[0]+x*ux+y*vx][(x+2*y+c)%3])&1) for y in range(1,16) for x in range(1,16))
                        f=bytes(int(bits[i:i+8],2) for i in range(0,208,8))
                        if f[1]==20 and f[0]<3 and zlib.crc32(f[:22])==int.from_bytes(f[22:],'big'):found.append(f)
        assert found,(p,[len(q) for q in pts]);frames+=set(found)
    res={(a+b+c).decode() for a,b,c in itertools.product(*[[f[2:22] for f in frames if f[0]==i] for i in range(3)]) if zlib.crc32(a+b+c)==card['combined_crc32']}
    assert len(res)==1,res;return res.pop()
SOLVERS['Glass Orchard: False Plates']=orchard
