import sys,json,hashlib,zlib,struct;sys.path.append('.');import L
from collections import Counter
P=L.load(18);j=json.loads(P[0][1]['parity-card.json']);W=13;known={int(k):v for k,v in j['known'].items()}
piv={}
for c in j['parities']:
    m=0;v=next(c[k] for k in c if k!='cells')
    for i in c['cells']:
        if i in known:v^=known[i]
        else:m^=1<<i
    for col,(pm,pv) in piv.items():
        if m>>col&1:m^=pm;v^=pv
    if m:
        col=m.bit_length()-1
        for k,(pm,pv) in list(piv.items()):
            if pm>>col&1:piv[k]=(pm^m,pv^v)
        piv[col]=(m,v)
    else:assert v==0
assert len(piv)==169-len(known),(len(piv),169-len(known))
a0=''.join(str(known[i] if i in known else piv[i][1]) for i in range(169));assert zlib.crc32(a0.encode())==int(j['checksum'])
F=P[1][1];card=json.loads(F['archive-card.json']);cal=json.loads(F['codec-calibration.json'])
T=[None]*len(cal['witnesses'])
for w in cal['witnesses']:T[w['index']]=Counter(w['observations']).most_common(1)[0][0]
assert len(set(T))==len(T)
B=[]
for n,b in F.items():
    if not n.startswith('weaves'):continue
    crc,size,par=struct.unpack('>IHB',b[:7]);r=b[7:]
    try:
        tab=T[:];L_=bytearray()
        assert len(r)%2==0
        for i in range(0,len(r),2):
            c,x=r[i],r[i+1];assert c
            for _ in range(c):
                s=tab.pop(x);tab.insert(0,s);L_.append(s)
        assert len(L_)==size
    except (AssertionError,IndexError):continue
    order=sorted(range(size),key=lambda k:(L_[k],k))
    for row in range(size):
        i=row;o=bytearray()
        for _ in range(size):i=order[i];o.append(L_[i])
        if zlib.crc32(o)==crc:B.append((par,crc,bytes(o)));break
N=int(card['parts']);print(len(B),N)
def dfs(i,tag,acc,last):
    if i==N:
        msg=b''.join(d[3:] for d in acc)
        for x in (msg,b''.join(acc)):
            if hashlib.sha256(x).hexdigest()==card['archive_sha256']:return msg
        return None
    for p,c,d in set(B):
        if int(d[:2])==i or int(d[:2])==i+1:
            if (i==0 or p==tag) and (i>0 or p==0) and int(d[:2])==i+int(B and first):
                r=dfs(i+1,c&255,acc+[d],c)
                if r:return r
first=min(int(d[:2]) for p,c,d in B)
a1=dfs(0,0,[],None);assert a1,sorted({(d[:2],p,c&255) for p,c,d in B})
L.save(18,a0+'\n'+a1.decode())
