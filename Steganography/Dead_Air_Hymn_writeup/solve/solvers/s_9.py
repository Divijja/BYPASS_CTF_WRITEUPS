import ast,zlib,collections
from fractions import Fraction
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def press(j):
    d=j['observations'][0]['json'];al=d['alphabet'];w=L(d['weights']);T=sum(w)
    x=Fraction(int(d['tag_hex'],16),2**int(d['denominator_power']));out=''
    cum=[0]
    for v in w: cum.append(cum[-1]+v)
    for _ in range(int(d['length'])):
        y=x*T;i=next(i for i in range(len(w)) if cum[i]<=y<cum[i+1])
        out+=al[i];x=(y-cum[i])/w[i]
    assert zlib.crc32(out.encode())==int(d['crc32'])
    return out
def vault(j):
    o={x['name']:x['json'] for x in j['observations']}
    lr=L(o['left-register.json']['records']);rd=o['right-register.json'];rr=L(rd['records']);cal=L(rd['calibration'])
    tr=[]
    for k in range(5):
        best=max((collections.Counter(b[k]-s*a[i] for a,b in cal).most_common(1)[0][::-1]+(i,s) for i in range(5) for s in (1,-1)))
        n,off,i,s=best;assert n>=len(cal)-int(rd['calibration_faults']);tr.append((i,s,off))
    assert len({t[0] for t in tr})==5
    res=[];used=set()
    for l in sorted(lr,key=lambda r:r['id']):
        v=[s*l['signature'][i]+off for i,s,off in tr]
        m=[r['id'] for r in rr if sum(a==b for a,b in zip(v,r['signature']))>=4]
        assert len(m)==1;res.append(l['id']+':'+m[0]);used.add(m[0])
    assert len(used)==len(lr)
    return ','.join(res)
SOLVERS={'Fractional Press':press,'Matching Vault':vault}
