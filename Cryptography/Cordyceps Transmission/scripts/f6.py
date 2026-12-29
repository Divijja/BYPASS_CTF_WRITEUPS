from lib import *
import hashlib,collections
c=load(6)
O={o['name']:o for o in c[0]['observations']}
cal=O['codec-calibration.json']['json'];card=O['archive-card.json']['json']
table=[None]*len(cal['possible_characters'])
for w in cal['witnesses']:table[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
assert None not in table
def chain(blocks,n,term,sha,parentfirst=0):
    # blocks: (parent,ordinal or None,crc,data)
    by=collections.defaultdict(dict)
    for p,o,crc,d in blocks:by[(p,o)][(crc,d)]=1
    sys.setrecursionlimit(10000);strip=3 if n==16 else 0
    memo=set()
    def rec(i,p,acc):
        if i==n:
            if (acc[-1][0]==term) and hashlib.sha256(b''.join(d[strip:] for _,d in acc)).hexdigest()==sha:return acc
            return
        for key in list(by[(p,i%8 )])+list(by[(p,None)]):
            r=rec(i+1,key[0]&255,acc+[key])
            if r:return r
    r=rec(0,parentfirst,[])
    return [d for _,d in r]
blocks=[]
for o in c[0]['observations']:
    if not o['name'].startswith('weaves'):continue
    raw=base64.b64decode(o['base64'])
    crc,size,par=struct.unpack('>IHB',raw[:7]);run=raw[7:]
    idx=[]
    for i in range(0,len(run)-1,2):
        if not run[i]:break
        idx+=[run[i+1]]*run[i]
    else:
        if len(run)%2==0 and len(idx)==size and max(idx)<len(table):
            t=list(table);L=[]
            for k in idx:
                v=t.pop(k);t.insert(0,v);L.append(v)
            order=sorted(range(size),key=lambda i:(L[i],i))
            for prim in range(size):
                p=order[prim];out=[]
                for _ in range(size):
                    out.append(L[p]);p=order[p]
                b=bytes(out)
                if zlib.crc32(b)==crc:blocks.append((par,None,crc,b))
print(len(blocks))
parts=chain(blocks,16,card['terminal_crc32'],card['archive_sha256'])
a=b''.join(d[3:] for d in parts).decode()
O=c[1]['observations']
card2=[o for o in O if o['name'].endswith('card.json')][0]['json']
B=[]
for o in O:
    if not o['name'].startswith('fragments'):continue
    raw=base64.b64decode(o['base64'])
    for rev in 'AB':
        if rev=='A':par,od,n,crc=struct.unpack('<BBHI',raw[:8])
        else:crc,od,par,n=struct.unpack('>IBBH',raw[:8])
        pl=raw[8:]
        if n!=len(pl) or n%2:continue
        k=(par^(od*29))&255;x=bytes(v^k for v in pl)
        out=[]
        for i in range(0,n,2):
            cnt,val=(x[i],x[i+1]) if rev=='A' else (x[i+1],x[i])
            if not cnt:break
            out+=[val]*cnt
        else:
            prev=0;p=bytearray()
            for v in out:prev^=v;p.append(prev)
            if zlib.crc32(bytes(p))==crc:B.append((par,od%8,crc,bytes(p)))
print(len(B))
b=b''.join(chain(B,card2['blocks'],card2['terminal_crc32'],card2['archive_sha256'])).decode()
print(a);print(b)
nxt(6,a,b)
