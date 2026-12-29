def circular(D,spec):
    o=D['observations.json'];p=o['p'];N=17
    rows=[[x[(i-j)%N] for j in range(N)]+[y[i]] for x,y in o['probes'] for i in range(N)]
    k=gauss_any(rows,p,N);out=[]
    for t in o['target']:
        out+=gauss_any([[k[(i-j)%N] for j in range(N)]+[t[i]] for i in range(N)],p,N)
    a=bytes(out).rstrip(b'\0').decode();assert H(a)==o['answer_sha256'],a;return a
SOLVERS['Circular Multiplication']=circular
def postfix(D,spec):
    o=D['experiments.json']
    F={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,
       'ROL':lambda a,b:((a<<(b&7))|(a>>(8-(b&7))))&255,'MIX':lambda a,b:(3*a+5*b)&255}
    def ev(e,m):
        s=[]
        for t in e:
            if isinstance(t,str):b=s.pop();a=s.pop();s.append(F[m[t]](a,b))
            else:s.append(t)
        assert len(s)==1;return s[0]
    res=set()
    for perm in itertools.permutations(F):
        m=dict(zip(o['operators'],perm));bad=0
        for c in o['calibration']:
            bad+=ev(c['expression'],m)!=c['result']
            if bad>o['faults']:break
        if bad==o['faults']:
            by=bytes(ev(e['expression'] if isinstance(e,dict) else e,m) for e in o['program'])
            if zlib.crc32(by)==int(o['crc32']):res.add(by.decode()+'|'+','.join('%s:%s'%(k,m[k]) for k in sorted(m)))
    assert len(res)==1,res;return res.pop()
SOLVERS['Postfix Scriptorium']=postfix
