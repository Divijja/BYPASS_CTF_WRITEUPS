from lib import *
from fractions import Fraction
c=load(17);d=ob(c[0]);P=d['modulus']
rows=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair']]
k=d['bad_pairs'];n=d['degree_each']
src=open('f11.py').read()
exec(src[src.index('def bw(rows,k,e)'):src.index('rows=[((r[')])
exec(src[src.index("S=bw("):src.index("bad=sorted(x")].replace('d=M[\'degree\'];k=M[\'corrupted_pairs\']','').replace('2*d','2*n').replace('d+1','n+1').replace('(d+1)','(n+1)').replace('range(d)','range(n)') if False else '')
d_=n
S=bw([(x,(u+v)%P) for x,(u,v) in rows],n+1,k);Q=bw([(x,u*v%P) for x,(u,v) in rows],2*n+1,k)
D=[0]*(2*n+1)
for i in range(n+1):
    for j in range(n+1):D[i+j]=(D[i+j]+S[i]*S[j])%P
D=[(a-4*q)%P for a,q in zip(D,Q)]
r=[0]*(n+1);r[n]=next(t for t in range(P) if t*t%P==D[2*n]);inv=pow(2*r[n],-1,P)
for i in range(n-1,-1,-1):
    r[i]=(D[n+i]-sum(r[a]*r[n+i-a] for a in range(i+1,n)))*inv%P
h=pow(2,-1,P)
f=[(a+b)*h%P for a,b in zip(S,r)];g=[(a-b)*h%P for a,b in zip(S,r)]
bad=sorted(x for x,(u,v) in rows if sorted([u,v])!=sorted([ev(f,x),ev(g,x)]));assert len(bad)==k
j=lambda l:','.join(map(str,l));u,v=sorted([f,g]);a=f'{j(u)}|{j(v)}|{j(bad)}'
e=ob(c[1]);al=e['alphabet'];W=e['weights'];T=sum(W)
x=Fraction(int(e['tag_hex'],16),2**e['denominator_power']);cum=[0]
for w in W:cum.append(cum[-1]+w)
out=''
for _ in range(e['length']):
    y=x*T;i=next(i for i in range(len(W)) if cum[i]<=y<cum[i+1]);out+=al[i];x=(y-cum[i])/W[i]
print(a,out,zlib.crc32(out.encode())==e['crc32'])
nxt(17,a,out)
