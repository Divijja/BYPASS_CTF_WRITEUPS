import json,collections,hashlib,sys,base64,zlib,struct
sys.path.insert(0,'.');from lib import *
d=json.load(open('page3.json'));E={e['name']:e for e in d['evidence']}
W=E['codec-calibration.json']['json']['witnesses'];card=E['archive-card.json']['json']
T=[None]*95
for i,w in enumerate(W):
    v,n=collections.Counter(w['observations']).most_common(1)[0];assert n>=3;T[w['index']]=v
assert len(set(T))==95
def inv(L,p):
    order=sorted(range(len(L)),key=lambda i:(L[i],i));out=[];j=p
    for _ in L:
        j=order[j];out.append(L[j])
    return bytes(out)
blocks=[]
for n,e in E.items():
    if not n.endswith('.dat'):continue
    b=base64.b64decode(e['base64']);crc,size,prev=struct.unpack('>IHB',b[:7]);s=b[7:]
    if len(s)%2:continue
    t=list(T);L=[];ok=True
    for c,i in zip(s[::2],s[1::2]):
        if c==0 or i>=95:ok=False;break
        for _ in range(c):
            x=t.pop(i);t.insert(0,x);L.append(x)
        if len(L)>size:ok=False;break
    if not ok or len(L)!=size:continue
    for p in range(size):
        o=inv(L,p)
        if zlib.crc32(o)==crc:blocks.append((o.decode(),crc,prev));break
blocks=list(set(blocks));print(len(blocks))
for x in sorted(blocks):print(x)
def walk(crc,idx):
    for o,c,pr in blocks:
        if c==crc and int(o[:2])==idx:
            if idx==0: yield [(o,pr)]
            else:
                for cc in {b[1] for b in blocks if b[1]&255==pr}:
                    for ch in walk(cc,idx-1):yield ch+[(o,pr)]
for ch in walk(card['terminal_crc32'],15):
    ans=''.join(o[3:] for o,_ in ch)
    for cand in (ans,''.join(o for o,_ in ch)):
        if hashlib.sha256(cand.encode()).hexdigest()==card['archive_sha256']:
            print('MATCH',ans);json.dump(ans,open('a3.json','w'))
t=openpage(4,json.load(open('a3.json')));open('page4.json','w').write(t);d=json.loads(t)
print(d['description'])
for e in d['evidence']:
    print('##',e['name'],list(e),str(e.get('json',e))[:1200])
    if isinstance(e.get('json'),dict):print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in e['json'].items()})
print(len(d['evidence']))
