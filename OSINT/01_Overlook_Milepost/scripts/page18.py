from lib import *
e=json.load(open('n18.txt'))['evidence'][0]['json'];B,M,O=e['base'],e['moves'],e['observations'];n=len(B);r=[]
D=[(0,-1),(1,0),(0,1),(-1,0)]
for s in(1,-1):
  for k in range(4):
    for x0 in range(n):
      for y0 in range(n):
        x,y=x0,y0;bad=B[y][x]!=O[0]
        for m,o in zip(M,O[1:]):
            d=D[(s*m+k)%4];x+=d[0];y+=d[1]
            if not(0<=x<n and 0<=y<n):break
            bad+=B[y][x]!=o
        else:r.append((bad,x0,y0,x,y,s,k))
r.sort();print(r[:3]);_,p,q,x,y,*_=r[0]
for a in(f'{p},{q}|{x},{y}',f'{q},{p}|{y},{x}'):
    t=unlock(19,a)
    if t: open('a18','w').write(a);print(a);show(t,24000);break
