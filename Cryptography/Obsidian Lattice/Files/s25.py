from chain import *; from util import *
import zlib,struct,collections
A,B=load(25)['cryptograms']
o=obs(A)['observations.json'];r=[int(x) for x in o['terminal']]
for i,j,c in reversed(o['operations']): assert i!=j; r[i]-=c*r[j]**2
a1=','.join(map(str,r));print(a1,sha(a1)==o['answer_sha256'])
o=obs(B);card=o['archive-card.json']
tab=[None]*95
for w in o['codec-calibration.json']['witnesses']: tab[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
assert sorted(tab)==list(range(32,127))
def ibwt(L,pr):
    n=len(L);order=sorted(range(n),key=lambda i:L[i]) # stable
    out=bytearray();p=order[pr]
    for _ in range(n):
        out.append(L[p]);p=order[p]
    return bytes(out)
C=set()
for k,v in o.items():
    if not k.startswith('weaves'): continue
    b=base64.b64decode(v);crc,size,par=struct.unpack('>IHB',b[:7]);body=b[7:]
    if len(body)%2: continue
    T=tab[:];L=bytearray();ok=True
    for i in range(0,len(body),2):
        n,idx=body[i],body[i+1]
        if n==0 or idx>=95 or len(L)>size: ok=False;break
        for _ in range(n):
            ch=T.pop(idx);T.insert(0,ch);L.append(ch)
    if not ok or len(L)!=size: continue
    for pr in range(size):
        pt=ibwt(bytes(L),pr)
        if zlib.crc32(pt)==crc: C.add((int(pt[:2]),par,crc,pt))
print(len(C),sorted(collections.Counter(c[0] for c in C).items()))
def dfs(i,par,acc):
    if i==card['parts']:
        s=b''.join(acc)
        return s if sha(s)==card['archive_sha256'] else None
    for idx,p,crc,pt in C:
        if idx==i and p==par and (i<card['parts']-1 or crc==card['terminal_crc32']):
            r=dfs(i+1,crc&255,acc+[pt[3:]])
            if r: return r
a2=dfs(0,0,[])
print(a2)
submit(25,[a1,a2.decode()])
