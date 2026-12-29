def mirror(D,spec):
    o=D['observations.json'];cands=[0];M=1;x=[0]
    for p,s,pr,a,b,q,c in o['rows']:
        vs=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v-q)%p==0 and (v**3+3*v+5-c)%p==0]
        assert vs
        x=[y+M*((v-y)*pow(M,-1,p)%p) for y in x for v in vs];M*=p
        if M>2**105:x=[y for y in x if y<2**105]
    for y in x:
        if H(str(y))==o['answer_sha256']:return str(y)
    raise Exception('mirror')
SOLVERS['Residue Mirror']=mirror
def traj(D,spec):
    o=D['tracks.json'];fr=sorted(o['frames'],key=lambda f:f['tick']);x0,y0=o['anchored_position']
    vb=o['velocity_bounds'];ab=o['acceleration_bounds'];sets=[{tuple(q) for q in f['points']} for f in fr];res=[]
    for vx,ax in itertools.product(range(vb[0],vb[1]+1),range(ab[0],ab[1]+1)):
        pos=[x0+vx*f['tick']+ax*f['tick']*(f['tick']-1)//2 for f in fr]
        xs=[{q[0] for q in s} for s in sets]
        if not all(p in s for p,s in zip(pos,xs)):continue
        for vy,ay in itertools.product(range(vb[0],vb[1]+1),range(ab[0],ab[1]+1)):
            pts=[(px,y0+vy*f['tick']+ay*f['tick']*(f['tick']-1)//2) for px,f in zip(pos,fr)]
            if all(p in s for p,s in zip(pts,sets)):res.append('%d,%d,%d,%d,%d,%d|'%(x0,y0,vx,vy,ax,ay)+';'.join('%d,%d'%p for p in pts))
    assert len(res)==1,res;return res[0]
SOLVERS['Trajectory Forge']=traj
