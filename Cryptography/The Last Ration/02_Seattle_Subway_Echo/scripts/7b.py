import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
from collections import Counter
A,B=load(7);c=A['observations'][0]['json'];L=[base64.b64decode(o['base64']) for o in A['observations'][1:]]
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in c['calibration']];pl=[]
for j in range(8):
    t=Counter((k,a[k]^b[j]) for a,b in cal for k in range(8)).most_common(2);pl.append(t[0][0]);print(t,end=' ')
o=bytearray(8*len(L[0]))
for j,(k,m) in enumerate(pl):
    for i,v in enumerate(L[j]):o[8*i+k]=v^m
o=bytes(o[:c['size']]);print(hashlib.sha256(o).hexdigest()==c['archive_sha256']);a1=o[256:304].decode()
print(B['specification'])
e=B['observations'][0]['json'];I=e['impulses'];n=len(I);print([(r['tick'],r['sensor']) for r in e['readings']],n)
rg=lambda k:np.arange(e[k][0],e[k][1]+1)
X0,V0,D=[q.ravel() for q in np.meshgrid(rg('initial_x_bounds'),rg('initial_v_bounds'),rg('divisors'),indexing='ij')]
x,v=X0.copy(),V0.copy()
for t in range(n):v=v+I[t]-x//D;x=x+v
ok=(x==e['final_position'])&(v>=e['final_velocity_bounds'][0])&(v<=e['final_velocity_bounds'][1]);X0,V0,D,vf=X0[ok],V0[ok],D[ok],v[ok];print(len(X0))
x,v=X0.copy(),V0.copy();H=[x]
for t in range(n):v=v+I[t]-x//D;x=x+v;H.append(x)
H=np.array(H).T;R=e['readings'];res=[]
for off in(0,1):
  for k in rg('clock_shifts'):
    q=[r for r in R if 0<=r['tick']+k+off<=n];ix=[r['tick']+k+off for r in q];s=np.array([r['sensor'] for r in q])
    for g in e['gain_options']:
        b=s-g*H[:,ix];b.sort(1)
        w=len(R)-e['corrupt_count']-2
        hit=(b[:,w-1:]==b[:,:b.shape[1]-w+1])
        for i in np.nonzero(hit.any(1))[0]:
            bi=int(b[i][hit[i].argmax()]);bad=[r['tick'] for r in R if r not in q or r['sensor']!=g*H[i,r['tick']+k+off]+bi]
            res.append((len(bad),off,(int(X0[i]),int(V0[i]),int(D[i]),int(vf[i]),int(k),g,bi),sorted(bad)))
res.sort();print(res[:6])
for r in res:
    a2=','.join(map(str,r[2]))+'|'+','.join(map(str,r[3]))
    if unlock(8,[a1,a2]):json.dump([a1,a2],open('a7.json','w'));print('OK',a2);show(8);break
