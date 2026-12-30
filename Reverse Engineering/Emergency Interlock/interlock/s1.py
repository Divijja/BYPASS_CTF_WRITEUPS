import json,random,numpy as np
exec(open('notes.py').read())
tok='8a86e5f0e8dbc68f67321a9c75e0a7d636cbba9e551f7ba983b4bedbac2432f2e079937f7bf5bc6a5446e27e2cd2c9b243fa22a819703a5b2b3ac7739504d7552f9927711cbebc9e7acd6c032737199ee082a07f9d525275b068'
d=json.loads(dec(1,tok));ev={e['name']:e['json'] for e in d['evidence']}
A=ev['instrument-a.json']['rows'];B=ev['instrument-b.json']['rows'];C=ev['calibration.json']
X=np.array([[1]+r['features'] for r in A]);y=np.array([r['reading'] for r in A])
models={}
random.seed(1)
for it in range(60000):
    idx=random.sample(range(48),9)
    try: w=np.linalg.solve(X[idx],y[idx])
    except: continue
    wr=np.rint(w)
    if np.abs(w-wr).max()>1e-6 or np.abs(wr).max()>27: continue
    inl=tuple(np.nonzero(X@wr==y)[0])
    if len(inl)>=12: models[tuple(wr.astype(int))]=len(inl)
print(models)
perm=[]
P=C['feature_pairs']
for j in range(8):
    sc=[sum(p['sensor_b'][j]==p['canonical'][i] for p in P) for i in range(8)]
    perm.append(int(np.argmax(sc)));print(sorted(sc)[-2:],end=' ')
print(perm)
q=C['quantum']
XB=np.array([[1]+[0]*8 for r in B])
for k,r in enumerate(B):
    for j in range(8): XB[k,1+perm[j]]=r['features'][j]
yB=np.array([r['reading'] for r in B])
cands=[(g,b) for g in C['gain_options'] for b in range(-65,66) if sum((g*c['level']+b)//q*q!=c['reading'] for c in C['gain_calibration'])==C['gain_faults']]
print('gb',cands)
for w,n in models.items():
    for g,b in cands:
        ok=(g*(XB@np.array(w))+b)//q*q==yB
        if ok.sum()>30:
            bad=[A[i]['id'] for i in range(48) if X[i]@np.array(w)!=y[i]]+[B[i]['id'] for i in range(110) if not ok[i]]
            print(w,n,g,b,ok.sum(),len(bad))
            if ok.sum()==73 and len(bad)==62:
                ans=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{g},{b}|'+','.join(sorted(bad))
                try: print(dec(2,ans)); open('a1.txt','w').write(ans)
                except Exception as e: print('fail',e)
