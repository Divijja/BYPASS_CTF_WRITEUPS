from lib import *
import numpy as np
E=load(16,open('a15').read())['sensor.json'];I=E['impulses'];N=len(I);R=E['readings']
t=np.array([r['tick'] for r in R]);s=np.array([r['sensor'] for r in R]);n=len(R);c=E['corrupt_count']
vs=np.arange(*[E['final_velocity_bounds'][0],E['final_velocity_bounds'][1]+1])
found=[]
for d in range(E['divisors'][0],E['divisors'][1]+1):
    x=np.full(len(vs),int(E['final_position']));v=vs.copy();H=np.zeros((N+1,len(vs)),np.int64);H[N]=x
    for i in range(N-1,-1,-1):
        x=x-v;v=v-I[i]+x//d;H[i]=x
    ok=(abs(x)<=E['initial_x_bounds'][1])&(abs(v)<=E['initial_v_bounds'][1])
    for j in np.nonzero(ok)[0]:
        for k in range(E['clock_shifts'][0],E['clock_shifts'][1]+1):
            idx=t+k+1
            if idx.min()<0 or idx.max()>N: continue
            for g in E['gain_options']:
                b=s-g*H[idx,j];u,cn=np.unique(b,return_counts=True)
                if cn.max()==n-c:
                    bias=int(u[cn.argmax()])
                    found.append(f'{x[j]},{v[j]},{d},{vs[j]},{k},{g},{bias}|'+','.join(map(str,sorted(t[b!=bias].tolist()))))
print(len(found),found)
# tick numbering (0- or 1-based) is ambiguous: keep the clock shift that decrypts page 17
for w in found:
    f=w.split(',')
    for k in (int(f[4]),int(f[4])+1):
        a=','.join(f[:4]+[str(k)]+f[5:])
        try: note(17,a)
        except Exception: continue
        open('a16','w').write(a);show(17,a);raise SystemExit
