from chain import *
import base64
B=rec(12)
c=B[0]['observations'][0]['json'];d=base64.b64decode(B[0]['observations'][1]['base64'])
print({k:v for k,v in c.items() if k!='calibration'},d[:40])
h=d.split(b'\n',3);w,ht=map(int,h[1].split());px=h[3]
assert len(px)==w*ht*3
proto={}
for e in c['calibration']:
    for s in e['samples']:proto[s]=e['nibble']
sh=[v for k,v in c.items() if 'shift' in k][0]
syms=[]
for r in range(ht):
    row=[proto.get(px[(r*w+i)*3]) for i in range(w)]
    s=sh[r]%w;row=row[-s:]+row[:-s] if s else row;syms+=row
assert None not in syms[:c['size']*2]
raw=bytes(syms[i]*16+syms[i+1] for i in range(0,c['size']*2,2))
print(hashlib.sha256(raw).hexdigest()==c['archive_sha256']);a1=raw[256:304].decode();print(a1)
j=B[1]['observations'][0]['json'];p=j['p']
inv={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(inv[(a,b)],y) for a,b,y in j['shares']];n=len(pts);deg=11;e=9
A=[]
for x,y in pts:
    # Q(x) = y E(x), E monic degree e
    A.append([pow(x,k,p) for k in range(deg+e+1)]+[-y*pow(x,k,p)%p for k in range(e)]+[y*pow(x,e,p)%p])
m=len(A[0])-1;r=0;pc=[]
for col in range(m):
    q=next((i for i in range(r,len(A)) if A[i][col]),None)
    if q is None:continue
    A[r],A[q]=A[q],A[r];iv=pow(A[r][col],-1,p);A[r]=[v*iv%p for v in A[r]]
    for i in range(len(A)):
        if i!=r and A[i][col]:f=A[i][col];A[i]=[(u-f*v)%p for u,v in zip(A[i],A[r])]
    pc.append(col);r+=1
sol=[0]*m
for i,col in enumerate(pc):sol[col]=A[i][-1]
Q=sol[:deg+e+1];E=sol[deg+e+1:]+[1];Q=Q[:];F=[0]*(deg+1)
for i in range(deg,-1,-1):
    F[i]=Q[i+e]
    for k in range(e+1):Q[i+k]=(Q[i+k]-F[i]*E[k])%p
assert not any(Q)
print(n,sum(sum(F[k]*pow(x,k,p) for k in range(12))%p!=y for x,y in pts))
a2=','.join(map(str,F));print(a2)
save(12,[a1,a2]);show(rec(13),700)
