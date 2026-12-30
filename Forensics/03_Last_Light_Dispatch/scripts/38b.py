import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(38);e=A['observations'][0]['json'];F=[(f['tick'],[tuple(p) for p in f['points']]) for f in e['frames']]
S=[set(p) for _,p in F];sol=set();x0=tuple(e['anchored_position'])
(t1,P1)=F[1];(t2,P2)=F[-1]
for p in P1:
    for q in P2:
        r=[]
        for o in(0,1):
            A_,B_=t1,t1*(t1-1)//2;C_,D_=t2,t2*(t2-1)//2;d=A_*D_-B_*C_
            u,w=p[o]-x0[o],q[o]-x0[o];v,a=u*D_-B_*w,A_*w-C_*u
            if v%d or a%d:break
            r.append((v//d,a//d))
        else:
            (vx,ax),(vy,ay)=r
            if not all(-20<=z<=20 for z in(vx,vy)) or not all(-3<=z<=3 for z in(ax,ay)):continue
            pts=[(x0[0]+vx*t+ax*t*(t-1)//2,x0[1]+vy*t+ay*t*(t-1)//2) for t,_ in F]
            if all(z in s for z,s in zip(pts,S)):sol.add((x0+(vx,vy,ax,ay),tuple(pts)))
print(len(sol));(s,p),=sol;a1=','.join(map(str,s))+'|'+';'.join(f'{x},{y}' for x,y in p)
O=B['observations'];card=O[0]['json'];P=card['field'];d=card['degree'];G=defaultdict(list)
for o in O[1:]:
    b=base64.b64decode(o['base64']);tag=b[:10];x=b[10];vals=struct.unpack('>20H',b[11:51]);G[tag].append((o['name'].split('/')[-1][:-4],x,vals))
bad=[];chunks={}
for tag,sh in G.items():
    found=None
    for drop in itertools.combinations(range(len(sh)),2):
        keep=[s for i,s in enumerate(sh) if i not in drop];co=[]
        for c in range(20):
            w,N=solve([[pow(s[1],i,P) for i in range(d+1)] for s in keep],[s[2][c] for s in keep],P)
            if w is None:break
            co.append(w)
        else:found=(drop,co);break
    drop,co=found;bad+=[sh[i][0] for i in drop]
    data=bytes(co[c][r] for r in range(d+1) for c in range(20))
    idx,ln=data[0],data[1];txt=data[2:2+ln];cr=data[2+ln:6+ln]
    assert zlib.crc32(data[:2+ln])==int.from_bytes(cr,'big');chunks[idx]=txt.decode()
a2=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad));print(a1[:80],a2);fin(38,a1,a2)
