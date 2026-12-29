from lib import *
E=load(10,open('a9').read())['observations.json'];p=E['p'];Q=E['probes']
(s,u,n),(t,v,m)=Q[:2];det=(s*v-t*u)%p;i=pow(det,-1,p);a=(n*v-m*u)*i%p;b=(s*m-t*n)*i%p
print(a,b,sum((a*x+b*y)%p==z for x,y,z in Q),len(Q))
S=int(E['terminal'])
for u in reversed(E['inputs']): S=(S-b*u)*pow(a,-1,p)%p
w=str(S);print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a10','w').write(w);show(11,w)
