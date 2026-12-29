from fractions import Fraction
def press(D,spec):
    o=D['press.json'];v=Fraction(int(o['tag_hex'],16),2**o['denominator_power']);W=o['weights'];T=sum(W);out=''
    for _ in range(o['length']):
        c=0
        for ch,w in zip(o['alphabet'],W):
            if v<Fraction(c+w,T):break
            c+=w
        out+=ch;v=(v*T-c)/w
    assert zlib.crc32(out.encode())==o['crc32'];return out
SOLVERS['Fractional Press']=press
def inventory(D,spec):
    o=D['inventory.json'];cl=[[i for i in o['items'] if i['class']==c] for c in range(5)]
    opt=[list(itertools.combinations(cl[c],o['class_counts'][c])) for c in range(5)]
    def merge(ls):
        return [(sum(i['mass'] for g in gs for i in g),sum(i['flux'] for g in gs for i in g),[i['id'] for g in gs for i in g]) for gs in itertools.product(*ls)]
    A={(m,f):ids for m,f,ids in merge(opt[:2])};res=[]
    for m,f,ids in merge(opt[2:]):
        k=(o['total_mass']-m,o['total_flux']-f)
        if k in A:res.append(','.join(sorted(A[k]+ids)))
    assert len(res)==1;return res[0]
SOLVERS['Twofold Inventory']=inventory
