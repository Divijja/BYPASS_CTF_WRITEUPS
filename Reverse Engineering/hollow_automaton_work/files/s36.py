def subset(D,spec):
    o=D['observations.json'];W=o['weights'];n=len(W)
    A=collections.defaultdict(list)
    for r in range(16):
        for c in itertools.combinations(range(17),r):A[r,sum(W[i] for i in c),sum((i+1)**3 for i in c)].append(c)
    for r in range(16):
        for c in itertools.combinations(range(17,n),15-r):
            for l in A.get((r,o['sum']-sum(W[i] for i in c),o['check']-sum((i+1)**3 for i in c)),[]):
                a=','.join(map(str,l+c))
                if H(a)==o['answer_sha256']:return a
    raise Exception('subset')
SOLVERS['Subset Transcript']=subset
def echo(D,spec):
    o=D['compound-traces.json'];rec=D['recording.json'];S_=o['states'];I=o['input_symbols'];T=o['traces']
    out={}
    for t in T:
        k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
    assert len(out)==len(S_)*len(I),len(out)
    nx={}
    for s in S_:
        for a in I:
            obs=[(t['inputs'][1],t['outputs'][1]) for t in T if t['start']==s and t['inputs'][0]==a]
            sc=sorted(((sum(out[c,b]==v for b,v in obs),c) for c in S_),reverse=True)
            assert sc[0][0]>sc[1][0],(s,a,sc[:3],len(obs));nx[s,a]=sc[0][1]
    s=rec['initial'];res=''
    for v in rec['encoded']:
        a=next(a for a in I if out[s,a]==v);res+=a;s=nx[s,a]
    assert s==rec['terminal']
    crc=rec['crc32'];tab='\n'.join('%s,%s,%d,%s'%(q,a,out[q,a],nx[q,a]) for q in sorted(S_) for a in I)
    assert zlib.crc32(res.encode())==crc or zlib.crc32(bytes(rec['encoded']))==crc,'crc'
    return res+'|'+H(tab)
SOLVERS['State Echo']=echo
