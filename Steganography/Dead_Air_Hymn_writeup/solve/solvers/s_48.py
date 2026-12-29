import ast,itertools,collections,zlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def scans(j):
    d=j['observations'][0]['json'];G=L(d['global']);out=[]
    for s in sorted(L(d['scans']),key=lambda s:s['id']):
        best=[]
        for p in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                c=collections.Counter()
                for l in s['points']:
                    a,b,e=sg[0]*l[p[0]],sg[1]*l[p[1]],sg[2]*l[p[2]]
                    for x,y,z in G: c[x-a,y-b,z-e]+=1
                t,n=c.most_common(1)[0]
                if n>=int(d['matching_points']): best.append(list(p)+list(sg)+list(t))
        assert len(best)==1,len(best)
        out.append(s['id']+':'+','.join(map(str,best[0])))
    return ';'.join(out)
def postfix(j):
    d=j['observations'][0]['json'];ops=L(d['operators']);cal=L(d['calibration']);F=int(d['faults'])
    fn={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:a*b&255,'XOR':lambda a,b:a^b,
        'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255,'MIX':lambda a,b:(3*a+5*b)&255}
    def ev(e,m):
        s=[]
        for t in e:
            if isinstance(t,str): b=s.pop();a=s.pop();s.append(fn[m[t]](a,b))
            else: s.append(t)
        assert len(s)==1;return s[0]
    sols=[dict(zip(ops,p)) for p in itertools.permutations(fn)]
    sols=[m for m in sols if sum(ev(c['expression'],m)!=c['result'] for c in cal)==F]
    assert len(sols)==1,len(sols);m=sols[0]
    by=bytes(ev(e,m) for e in L(d['program']));assert zlib.crc32(by)==int(d['crc32'])
    return by.decode()+'|'+','.join(f'{k}:{m[k]}' for k in sorted(ops))
SOLVERS={'Anonymous Scans':scans,'Postfix Scriptorium':postfix}
