from lib import *
j=json.load(open('n2.txt'));e=j['evidence'][0]['json'];F=[(f['tick'],[tuple(p) for p in f['points']]) for f in e['frames']]
S=[set(p) for _,p in F];sol=set()
(t1,P1),(t2,P2)=F[1],F[-1]
for x0 in set(F[0][1]):
  for p in P1:
    for q in P2:
      r=[]
      for o in(0,1):
        # v*t+a*t(t-1)/2
        A,B=t1,t1*(t1-1)//2;C,D=t2,t2*(t2-1)//2;d=A*D-B*C
        u,w=p[o]-x0[o],q[o]-x0[o];v,a=u*D-B*w,A*w-C*u
        if v%d or a%d:break
        r.append((v//d,a//d))
      else:
        (vx,ax),(vy,ay)=r
        pts=[(x0[0]+vx*t+ax*t*(t-1)//2,x0[1]+vy*t+ay*t*(t-1)//2) for t,_ in F]
        if all(z in s for z,s in zip(pts,S)): sol.add((x0+(vx,vy,ax,ay),tuple(pts)))
print(len(sol))
for s,p in sol:
    a=','.join(map(str,s))+'|'+';'.join(f'{x},{y}' for x,y in p);print(a);t=unlock(3,a)
    if t: open('a2','w').write(a);show(t,6000)
