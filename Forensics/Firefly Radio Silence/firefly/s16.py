from chain import *
import base64
B=rec(16)
j=B[0]['observations'][0]['json'];p=j['modulus']
pts=[(r['x'],r['unordered_pair']) for r in j['rows'] if r['unordered_pair']]
def lin(A,nv):
    r=0;pc=[]
    for col in range(nv):
        q=next((i for i in range(r,len(A)) if A[i][col]),None)
        if q is None:continue
        A[r],A[q]=A[q],A[r];iv=pow(A[r][col],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][col]:f=A[i][col];A[i]=[(u-f*v)%p for u,v in zip(A[i],A[r])]
        pc.append(col);r+=1
    s=[0]*nv
    for i,col in enumerate(pc):s[col]=A[i][-1]
    return s
ev=lambda c,x:sum(a*pow(x,k,p) for k,a in enumerate(c))%p
def bw(data,deg,e):
    A=[[pow(x,k,p) for k in range(deg+e+1)]+[-y*pow(x,k,p)%p for k in range(e)]+[y*pow(x,e,p)%p] for x,y in data]
    s=lin(A,deg+2*e+1);Q=s[:deg+e+1];E=s[deg+e+1:]+[1];F=[0]*(deg+1)
    for i in range(deg,-1,-1):
        F[i]=Q[i+e]
        for k in range(e+1):Q[i+k]=(Q[i+k]-F[i]*E[k])%p
    assert not any(Q)
    return F
S=bw([(x,sum(v)%p) for x,v in pts],7,9);P=bw([(x,v[0]*v[1]%p) for x,v in pts],14,9)
S2=[0]*15
for i in range(8):
    for k in range(8):S2[i+k]=(S2[i+k]+S[i]*S[k])%p
D2=[(a-4*b)%p for a,b in zip(S2,P)]
lead=next(r for r in range(1,p) if r*r%p==D2[14])
D=[0]*8;D[7]=lead
for i in range(6,-1,-1):
    k=7+i
    acc=sum(D[a]*D[k-a] for a in range(i+1,7) if 0<=k-a<8 and k-a>i)%p
    D[i]=(D2[k]-acc)*pow(2*lead,-1,p)%p
for k in range(15):assert sum(D[a]*D[k-a] for a in range(8) if 0<=k-a<8)%p==D2[k],k
h=(p+1)//2
f=[(a+b)*h%p for a,b in zip(S,D)];g=[(a-b)*h%p for a,b in zip(S,D)]
assert f[7] and g[7] and f[7]!=g[7]
bad=sorted(x for x,v in pts if sorted(v)!=sorted([ev(f,x),ev(g,x)]));print(len(bad))
a1='|'.join(','.join(map(str,c)) for c in sorted([f,g]))+'|'+','.join(map(str,bad));print(a1)
# textile
card=B[1]['observations'][0]['json'];cal=B[1]['observations'][1]['json']
print(B[1]['specification']);print([k for k in cal])
chars=cal['possible_characters'];table=[None]*len(chars)
for w in cal['witnesses']:
    v=max(set(w['observations']),key=w['observations'].count);assert w['observations'].count(v)>=3;table[w['index']]=v
assert sorted(table)==sorted(chars)
blocks={}
for ob in B[1]['observations'][2:]:
    d=base64.b64decode(ob['base64']);crc,size,par=struct.unpack('>IHB',d[:7]);st=d[7:]
    if len(st)%2:continue
    t=list(table);L=bytearray();ok=True
    for i in range(0,len(st),2):
        c,ix=st[i],st[i+1]
        if c==0 or ix>=len(t):ok=False;break
        for _ in range(c):
            ch=t.pop(ix);t.insert(0,ch);L.append(ch)
    if not ok or len(L)!=size:continue
    n=len(L);nxt=sorted(range(n),key=lambda i:(L[i],i))
    for row in range(n):
        i=nxt[row];out=bytearray()
        for _ in range(n):out.append(L[i]);i=nxt[i]
        if zlib.crc32(out)==crc:
            blocks[(par,crc,bytes(out))]=1;break
print(len(blocks))
def dfs(i,par,acc):
    if i==card['parts']:
        return acc if hashlib.sha256(acc[0]).hexdigest()==card['archive_sha256'] or hashlib.sha256(acc[1]).hexdigest()==card['archive_sha256'] else None
    for (pp,crc,pl) in blocks:
        if pp==par and pl[:3]==b'%02d|'%i and (i<card['parts']-1 or crc==card['terminal_crc32']):
            r=dfs(i+1,crc&255,(acc[0]+pl[3:],acc[1]+pl))
            if r:return r
r=dfs(0,0,(b'',b''));assert r
a2=r[0].decode();print(a2)
save(16,[a1,a2])
B=rec(17) if False else None
ct=records()[16]
pt=bytes(a^b for a,b in zip(ct,hashlib.shake_256(b'QB'+struct.pack('>I',17)+prev(17)).digest(len(ct))))
print(pt)
try:
    q=zlib.decompress(pt);print(q)
except Exception as ex:print(ex)
