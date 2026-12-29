def serial(D,spec):
    o=D['observations.json'];p=o['p'];pr=collections.defaultdict(list)
    for c,x,y in o['probes']:pr[c].append((x,y))
    f={}
    for c,l in pr.items():
        (x1,y1),(x2,y2)=next((a,b) for a,b in itertools.combinations(l,2) if (a[0]-b[0])%p)
        a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p;assert all((a*x+b)%p==y%p for x,y in l);f[c]=(a,b)
    v=int(o['terminal'])
    for c in reversed(o['program']):v=(v-f[c][1])*pow(f[c][0],-1,p)%p
    assert H(str(v))==o['answer_sha256'];return str(v)
SOLVERS['Serial Operators']=serial
def film(D,spec):
    o=D['observations.json'];W=o['width'];al=o['alphabet']
    for usemask,rev in itertools.product((0,1,2),(1,0)):
        img={}
        for y,px,m in o['rows']:
            row=px[::-1] if (y%2 and rev) else px
            img[y]=[v^[m^17,m,0][usemask] for v in row]
        flat=[v for y in sorted(img) for v in img[y]]
        a=''.join(al[flat[i]%32] for i in o['indices'])
        if H(a)==o['answer_sha256']:return a
    raise Exception('film')
SOLVERS['Serpentine Film']=film
