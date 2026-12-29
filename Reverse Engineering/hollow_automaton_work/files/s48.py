def vault(D,spec):
    L=D['left-register.json']['records'];R_=D['right-register.json'];cal=R_['calibration'];tr=[]
    for j in range(5):
        _,i,s,off=max((n,i,s,off) for i in range(5) for s in(1,-1) for off,n in [collections.Counter(b[j]-s*a[i] for a,b in cal).most_common(1)[0]])
        tr.append((i,s,off))
    assert sorted(t[0] for t in tr)==list(range(5))
    out=[];used=set()
    for l in L:
        v=[s*l['signature'][i]+off for i,s,off in tr]
        m=[r['id'] for r in R_['records'] if sum(a==b for a,b in zip(v,r['signature']))>=4]
        assert len(m)==1;used.add(m[0]);out.append((l['id'],m[0]))
    assert len(used)==len(L)
    return ','.join('%s:%s'%x for x in sorted(out))
SOLVERS['Matching Vault']=vault
def prism(D,spec):
    cal=D['calibration.json'];cap=D['capture.json'];p=cal['modulus'];N=6
    perm=[collections.Counter(i for l in cal['channel_labels'] for i in range(N) if l['canonical'][i]==l['exported'][k]).most_common(1)[0][0] for k in range(N)]
    assert sorted(perm)==list(range(N))
    def un(e):
        c=[0]*N
        for k,i in enumerate(perm):c[i]=e[k]
        return c
    S=[(s['id'],s['stimulus'],un(s['exported'])) for s in cal['samples']]
    M=[ransac([list(x)+[1,y[i]] for _,x,y in S],p,N+1,cal['sample_faults']) for i in range(N)]
    bad=sorted(n for n,x,y in S if any((sum(a*b for a,b in zip(M[i],x))+M[i][N])%p!=y[i] for i in range(N)))
    assert len(bad)==cal['sample_faults'],len(bad)
    prev=cap['initial_feedback'];al=cap['alphabet'];out=''
    for blk in cap['blocks']:
        y=un(blk);z=gauss_any([M[i][:N]+[(y[i]-M[i][N])%p] for i in range(N)],p,N)
        pl=[(a-b)%p for a,b in zip(z,prev)];out+=''.join(al[v] for v in pl);prev=y
    crc=int(cap['crc32'])
    for c in(out,out.rstrip(al[0])):
        for k in range(len(c),0,-1):
            if zlib.crc32(c[:k].encode())==crc:return c[:k]+'|'+','.join(bad)
    raise Exception('prism '+out)
SOLVERS['Prism Matrix']=prism
