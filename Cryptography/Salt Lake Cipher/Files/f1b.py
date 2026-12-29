from ac import *; import zlib
o=folio(1)['cryptograms'][1]['observations'];cap=o[0]['json'];cal=o[1]['json']
def enc(n):
    d=[(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1]
    w=[0]*7
    for i,pos in enumerate((3,5,6,7)): w[pos-1]=d[i]
    for q in (1,2,4): w[q-1]=sum(w[i-1] for i in range(1,8) if i&q and i!=q)%2
    return w
code=[enc(n) for n in range(16)]
perm=[];pol=[]
for j in range(7):
    s=max((sum(w[j]==(code[n][k]^b) for n,w in cal['training']),k,b) for k in range(7) for b in (0,1))
    print(j,s,len(cal['training']));perm.append(s[1]);pol.append(s[2])
assert sorted(perm)==list(range(7))
W=cap['word_count'];bits=cap['bits']
tagpos={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
planes={tagpos[t]:bits[i*W:(i+1)*W] for i,t in enumerate(cap['planes'])}
nib=[]
for w in range(W):
    c=[0]*7
    for j in range(7): c[perm[j]]=int(planes[j][w])^pol[j]
    syn=0
    for i in range(7):
        if c[i]: syn^=i+1
    if syn: c[syn-1]^=1
    nib.append(c[2]*8+c[4]*4+c[5]*2+c[6])
b=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2))
print(b, zlib.crc32(b[:-4]).to_bytes(4,'big')==b[-4:])
check(1,1,b[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol)))
