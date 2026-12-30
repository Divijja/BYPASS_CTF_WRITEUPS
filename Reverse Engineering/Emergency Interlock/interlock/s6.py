import random,zlib,numpy as np
exec(open('nx.py').read())
ev={e['name']:e['json'] for e in json.load(open('n6.json'))['evidence']}
tr=ev['impulse-calibration.json']['trials'];R=ev['shuffled-ring.json']
X=np.array([t[0] for t in tr]);y=np.array([t[1] for t in tr])
A=np.hstack([X[:,1:],np.ones((len(tr),1))]);z=y-X[:,0]
random.seed(1);found=set()
for it in range(20000):
    i=random.sample(range(len(tr)),9)
    try:w=np.linalg.solve(A[i],z[i])
    except:continue
    wr=np.rint(w)
    if np.abs(w-wr).max()<1e-6 and np.abs(wr[:8]).max()<=3 and abs(wr[8])<=50 and (A@wr==z).sum()>=30:found.add(tuple(int(v) for v in wr))
print(found)
for w in found:
    h,b=w[:8],w[8]
    s=R['samples']
    for r in range(len(s)):
        ring=s[r:]+s[:r];x=list(R['history_oldest_first'])
        for v in ring:
            x.append(v-b-sum(h[k]*x[-1-k] for k in range(8)))
            if not 0<=x[-1]<128:break
        else:
            m=bytes(x[8:])
            if zlib.crc32(m)==R['message_crc32']:
                ans=m.decode()+'|1,'+','.join(map(str,w));print(ans,r);submit(7,ans)
