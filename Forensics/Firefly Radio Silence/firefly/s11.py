from chain import *
import base64,io,wave,numpy as np,collections
B=rec(11)
j=B[0]['observations'][0]['json'];print([ (k,len(v) if isinstance(v,list) else v) for k,v in j.items()])
P=257;n=17
rows=[]
for x,y in j['probes']:
    for i in range(n):rows.append([x[(i-k)%n] for k in range(n)]+[y[i]])
def solve(A):
    A=[r[:] for r in A];m=len(A[0])-1;r=0
    for c in range(m):
        p=next(i for i in range(r,len(A)) if A[i][c]);A[r],A[p]=A[p],A[r];iv=pow(A[r][c],-1,P);A[r]=[a*iv%P for a in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:f=A[i][c];A[i]=[(a-f*b)%P for a,b in zip(A[i],A[r])]
        r+=1
    print('inconsistent',sum(1 for row in A[r:] if row[-1]))
    return [A[i][-1] for i in range(m)]
k=solve(rows)
tg=[v for kk,v in j.items() if kk not in('p','probes') and isinstance(v,list)][0]
if not isinstance(tg[0],list):tg=[tg[i:i+n] for i in range(0,len(tg),n)]
out=[]
for y in tg:
    out+=solve([[k[(i-c)%n] for c in range(n)]+[y[i]] for i in range(n)])
a1=bytes(out).rstrip(b'\0').decode();print(a1)
for kk,v in j.items():
    if kk not in('p','probes'):print(kk,str(v)[:80])
if 'answer_sha256' in j:print(hashlib.sha256(a1.encode()).hexdigest()==j['answer_sha256'])
open('out/p11.txt','w').write(a1)
o={x['name']:x for x in B[1]['observations']};print(B[1]['specification'])
for f in ('training','recording'):
    w=wave.open(io.BytesIO(base64.b64decode(o[f+'.wav']['base64'])));x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float);np.save('out/'+f+'.npy',x);print(f,len(x),w.getframerate())
