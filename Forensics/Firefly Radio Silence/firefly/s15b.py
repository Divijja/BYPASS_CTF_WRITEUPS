from chain import *
import numpy as np
j=rec(15)[1]['observations'][0]['json'];r=np.array(j['recording'],float)
L=97;n=np.arange(L)
E=np.array([np.exp(-2j*np.pi*(14*n+sl*n*n/(2*L))/L) for sl in range(-16,17)])
S=np.array([np.abs(E@r[s:s+L])/(np.linalg.norm(r[s:s+L])*L**.5) for s in range(len(r)-L+1)])
sc=S.max(1)
print([(int(i),round(float(sc[i]),2),int(S[i].argmax())-16) for i in range(len(sc)) if sc[i]>.6 and sc[i]==sc[max(i-40,0):i+40].max()])
print(r[:200].astype(int).tolist()); print(np.abs(r).max(), np.abs(j['pilot']).max())
p=np.array(j['pilot'],float);al=j['alphabet']
ps=[int(np.abs(E@p[i*L:(i+1)*L]).argmax())-16 for i in range(32)]
assert len(set(ps))==32
m=dict(zip(ps,al))
rs=[int(S[i*L].argmax())-16 for i in range(48)]
a2=''.join(m.get(s,'?') for s in rs);print(a2,hashlib.sha256(a2.encode()).hexdigest()==j['answer_sha256'],min(S[i*L].max() for i in range(48)))
save(15,['Y5CNSJ2NZTNRA7XK9Q4KSWGLTEP9JHWA',a2]);show(rec(16),900)
