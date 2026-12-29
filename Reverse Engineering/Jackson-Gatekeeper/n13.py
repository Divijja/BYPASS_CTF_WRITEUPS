from lib import *
E=load(13,open('a12').read())['observations.json'];p=E['p'];F={}
for l in set(q[0] for q in E['probes']):
    Q=[(x,y) for n,x,y in E['probes'] if n==l]
    (x,y),(u,v)=Q[:2];a=(y-v)*pow(x-u,-1,p)%p;b=(y-a*x)%p
    assert all((a*x+b)%p==y for x,y in Q);F[l]=(a,b)
s=int(E['terminal'])
for l in reversed(E['program']): a,b=F[l];s=(s-b)*pow(a,-1,p)%p
w=str(s);print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a13','w').write(w);show(14,w)
