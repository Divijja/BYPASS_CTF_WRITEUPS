def inscr(D,spec):
    o=D['inscriptions.json'];A=o['alphabet'];L=o['original_length'];out=[]
    def ed(a,b):
        prev=list(range(len(b)+1))
        for i,c in enumerate(a,1):
            cur=[i]
            for j,d in enumerate(b,1):cur.append(min(prev[j]+1,cur[-1]+1,prev[j-1]+(c!=d)))
            prev=cur
        return prev[-1]
    def neigh(s):
        for i in range(L):
            for c in A:
                if c!=s[i]:yield s[:i]+c+s[i+1:]
        for i in range(L):
            d=s[:i]+s[i+1:]
            for j in range(L):
                for c in A:yield d[:j]+c+d[j:]
    for r in sorted(o['records'],key=lambda r:r['index']):
        cps=r['copies']
        score=lambda s:sum(min(ed(s,c),6) for c in cps)
        starts=[]
        for c in cps:
            if len(c)==L-1:starts+=[c[:i]+a+c[i:] for i in range(L) for a in A]
            else:starts+=[c[:i]+c[i+1:] for i in range(len(c))]
        starts=sorted(set(starts),key=score)[:30]
        found=None;seen=set()
        frontier=starts
        for it in range(8):
            for s in frontier:
                if zlib.crc32(s.encode())==r['crc32']:found=s;break
            if found:break
            nxt=set()
            for s in frontier[:6]:
                for t in neigh(s):
                    if zlib.crc32(t.encode())==r['crc32'] and all(ed(t,c)<=2 for c in cps):found=t;break
                    if t not in seen:seen.add(t);nxt.add(t)
                if found:break
            if found:break
            nxt=list(nxt);nxt=random.sample(nxt,min(len(nxt),3000));frontier=sorted(nxt,key=score)[:30]
        assert found,(r['index'],)
        assert all(ed(found,c)<=2 for c in cps);out.append(found)
    return ''.join(out)
SOLVERS['Scarred Inscription']=inscr
def lattice(D,spec):
    o=D['binary-calibration.json'];W=o['width'];N=1<<W;inv=[];M=[];C=[]
    for bit in range(W):
        f=np.zeros(N,dtype=np.int64)
        for x,y in o['traces']:f[x]+=1-2*((y>>bit)&1)
        h=1
        while h<N:
            g=f.reshape(-1,2*h);a=g[:,:h].copy();b=g[:,h:];g[:,:h]=a+b;g[:,h:]=a-b;h*=2
        m=int(np.argmax(np.abs(f)));M.append(m);C.append(0 if f[m]>0 else 1)
        assert (len(o['traces'])-abs(int(f[m])))//2<=o['max_faults_per_output_bit']
    out=[]
    for y in o['capture']:
        rows=[M[b]|((((y>>b)&1)^C[b])<<W) for b in range(W)]
        x,rank=gf2(rows,W);assert rank==W
        out.append('%05x'%sum(v<<i for i,v in enumerate(x)))
    return ','.join(out)
SOLVERS['Binary Lattice']=lattice
