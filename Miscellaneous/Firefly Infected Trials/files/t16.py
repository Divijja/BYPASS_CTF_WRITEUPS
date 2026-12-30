from t0 import *
x=data(16);p=x['p'];m={}
for L in set(x['program']):
    pts=[(a,b) for l,a,b in x['probes'] if l==L];(x1,y1),(x2,y2)=pts[:2]
    a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p;assert all((a*u+b)%p==v for u,v in pts);m[L]=(a,b)
v=x['terminal']
for L in x['program'][::-1]:a,b=m[L];v=(v-b)*pow(a,-1,p)%p
y=data(16,1);s=[int(t) for t in y['terminal']]
for i,j,c in y['operations'][::-1]:assert i!=j;s[i]-=c*s[j]**2
a1,a2=str(v),','.join(map(str,s))
for z,a in((x,a1),(y,a2)):assert hashlib.sha256(a.encode()).hexdigest()==z['answer_sha256']
answer(16,[a1,a2])
