from chain import *
import base64,itertools,collections
B=rec(10)
c=B[0]['observations'][0]['json'];st={}
for o in B[0]['observations'][1:]:
    d=base64.b64decode(o['base64'])
    if zlib.crc32(d[:-4]).to_bytes(4,'big')!=d[-4:]:print('badcrc',o['name']);continue
    s,l=struct.unpack('>HB',d[:3]);st.setdefault(s,{})[l]=d[3:-4]
raw=b''
for s in sorted(st):
    g=st[s];miss=[l for l in range(7) if l not in g]
    for m in miss:
        if m<6:
            assert len(miss)==1
            g[m]=bytes(__import__('functools').reduce(lambda a,b:a^b,t) for t in zip(*g.values()))
    raw+=b''.join(g[l] for l in range(6))
raw=raw[:c['size']];print(hashlib.sha256(raw).hexdigest()==c['archive_sha256'])
a1=raw[256:304].decode()
P=257;groups={};
for o in B[1]['observations'][1:]:
    d=base64.b64decode(o['base64']);sid=o['name'].split('/')[1].split('.')[0]
    groups.setdefault(d[:10],[]).append((d[10],list(struct.unpack('>20H',d[11:])),sid))
def interp(pts):
    n=len(pts);A=[[pow(x,k,P) for k in range(n)]+list(v) for x,v in pts]
    for i in range(n):
        r=next(r for r in range(i,n) if A[r][i]);A[i],A[r]=A[r],A[i];inv=pow(A[i][i],-1,P);A[i]=[a*inv%P for a in A[i]]
        for r in range(n):
            if r!=i and A[r][i]:f=A[r][i];A[r]=[(a-f*b)%P for a,b in zip(A[r],A[i])]
    return [row[n:] for row in A]
chunks={};bad=[]
for tag,sh in groups.items():
    xs=[s[0] for s in sh];assert len(set(xs))==len(xs),tag
    found=None
    for ex in itertools.combinations(range(len(sh)),2):
        good=[s for i,s in enumerate(sh) if i not in ex]
        co=interp([(x,v) for x,v,_ in good[:8]])
        if all(sum(co[k][col]*pow(x,k,P) for k in range(8))%P==v[col] for x,v,_ in good[8:] for col in range(20)):
            found=(co,ex);break
    co,ex=found
    assert all(v<256 for r in co for v in r)
    fr=bytes(v for r in co for v in r);i,L=fr[0],fr[1];body=fr[:2+L]
    ok=zlib.crc32(body).to_bytes(4,'big')==fr[2+L:6+L]
    print(tag,len(sh),i,L,ok,[sh[e][2] for e in ex])
    if ok:chunks[i]=fr[2:2+L].decode();bad+=[sh[e][2] for e in ex]
print(sorted(chunks))
a2=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad));print(a1,a2)
save(10,[a1,a2]);show(rec(11),700)
