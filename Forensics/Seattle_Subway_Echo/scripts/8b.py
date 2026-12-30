import sys;sys.path.insert(0,'.')
from el import *
import random,base64
from collections import Counter
A,B=load(8);e=A['observations'][0]['json'];w=e['width'];T=e['traces'];random.seed(3);rows=[]
def fit(j):
    eq=[(i|1<<w,o>>j&1) for i,o in T]
    while True:
        random.shuffle(eq);piv={}
        for m,b in eq:
            for q in sorted(piv,reverse=True):
                if m>>q&1:m^=piv[q][0];b^=piv[q][1]
            if m:piv[m.bit_length()-1]=(m,b)
            if len(piv)==w+1:break
        s=0
        for q in sorted(piv):
            m,b=piv[q]
            if ((m&s).bit_count()&1)^b:s|=1<<q
        if sum(((m&s).bit_count()&1)!=b for m,b in eq)<=e['max_faults_per_output_bit']:return s
rows=[fit(j) for j in range(w)]
def inv(y):
    piv={}
    for j in range(w):
        m=rows[j]&(1<<w)-1;b=(y>>j&1)^(rows[j]>>w)
        for q in sorted(piv,reverse=True):
            if m>>q&1:m^=piv[q][0];b^=piv[q][1]
        assert m;piv[m.bit_length()-1]=(m,b)
    s=0
    for q in sorted(piv):
        m,b=piv[q]
        if ((m&s).bit_count()&1)^b:s|=1<<q
    return s
a1=','.join(f'{inv(y):05x}' for y in e['capture']);print(a1)
print(B['specification']);O=B['observations'];card=O[0]['json'];tab={x['index']:Counter(x['observations']).most_common(1)[0][0] for x in O[1]['json']['witnesses']}
M=[tab[i] for i in range(95)];assert len(set(M))==95
G={}
for o in O[2:]:
    d=base64.b64decode(o['base64']);crc,sz,par=struct.unpack('>IHB',d[:7]);r=d[7:]
    if len(r)%2 or 0 in r[::2] or sum(r[::2])!=sz or max(r[1::2])>94:continue
    m=M[:];t=[]
    for c,i in zip(r[::2],r[1::2]):
        
        for _ in range(c):ch=m.pop(i);m.insert(0,ch);t.append(ch)
    n=len(t);ord_=sorted(range(n),key=lambda i:(t[i],i))
    for p in range(n):
        q=p;s=[]
        for _ in range(n):q=ord_[q];s.append(t[q])
        s=bytes(s)
        if zlib.crc32(s)==crc and s[2:3]==b'|':
            G.setdefault(int(s[:2]),{}).setdefault((s,crc,par),[]).append(o['name']);break
print({k:[(x[0][:20],hex(x[1]),x[2],len(v)) for x,v in g.items()] for k,g in sorted(G.items())})
ch=[]
def rec(i,prev,acc):
    if i==card['parts']:
        if prev==card['terminal_crc32']:ch.append(acc)
        return
    for (s,c,p) in G.get(i,{}):
        if i==0 or p==prev&255:rec(i+1,c,acc+[s])
rec(0,0,[]);print(len(ch))
for c in ch:
    a2=b''.join(s[3:] for s in c).decode()
    print([hashlib.sha256(z).hexdigest()==card['archive_sha256'] for z in(b''.join(c),a2.encode(),b'\n'.join(c))])
    if unlock(9,[a1,a2]):json.dump([a1,a2],open('a8.json','w'));print('OK');show(9);break
