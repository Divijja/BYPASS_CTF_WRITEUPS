def codebook(D,spec):
    cal=D['codebook-calibration.json'];cap=D['capture.json']
    def ham(n):
        w=[0]*7;w[2],w[4],w[5],w[6]=[(n>>k)&1 for k in(3,2,1,0)]
        w[0]=w[2]^w[4]^w[6];w[1]=w[2]^w[5]^w[6];w[3]=w[4]^w[5]^w[6];return w
    perm=[];pol=[]
    for j in range(7):
        _,i,p=max((sum((ham(n)[i]^p)==o[j] for n,o in cal['training']),i,p) for i in range(7) for p in(0,1));perm.append(i);pol.append(p)
    assert sorted(perm)==list(range(7))
    tags={t['tag']:t['actual_plane'] for t in cal['plane_tags']};N=cap['word_count'];bits=cap['bits']
    W=[[0]*7 for _ in range(N)]
    for c,t in enumerate(cap['planes']):
        for k in range(N):W[k][tags[t]]=int(bits[c*N+k])
    nib=[]
    for o in W:
        w=[0]*7
        for j in range(7):w[perm[j]]=o[j]^pol[j]
        s=0
        for i,v in enumerate(w):
            if v:s^=i+1
        if s:w[s-1]^=1
        nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    by=bytes(nib[i]*16+nib[i+1] for i in range(0,N,2));assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'),by
    return by[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol))
SOLVERS['Sheared Codebook']=codebook
def severance(D,spec):
    o=D['partition.json'];n=o['vertices'];best=None
    groups=[v for k,v in o.items() if k not in('vertices','left_size','edges')];assert len(groups)==1,o.keys()
    G=[(g.get('vertices') or g.get('members'),g.get('left_count',g.get('left',g.get('count')))) for g in groups[0]]
    for c in itertools.combinations(range(1,n),o['left_size']-1):
        L=(0,)+c;s=set(L)
        if any(sum(v in s for v in m)!=k for m,k in G):continue
        w=sum(e for a,b,e in o['edges'] if (a in s)!=(b in s))
        if best is None or (w,L)<best:best=(w,L)
    return '%d|'%best[0]+','.join(map(str,best[1]))
SOLVERS['Balanced Severance']=severance
