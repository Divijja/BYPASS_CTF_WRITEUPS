from lib import *
f=dec(1,open('dispatch.bin','rb').read())
c1,c2=f['cryptograms']
o=obs(c1); card=o['card.json']
fr={}
for k,v in o.items():
    if k=='card.json':continue
    b=base64.b64decode(v);seq,pc,l,crc=struct.unpack('>HIHI',b[:12]);body=b[12:]
    if len(body)!=l: continue
    prev=0;out=bytearray()
    for x in body:
        q=x^prev^((pc^seq*41)&255);out.append(q);prev=q
    if zlib.crc32(out)==crc: fr.setdefault(seq,[]).append((pc,bytes(out),crc))
s=b'';last=0;i=0
while i in fr:
    m=[t for t in fr[i] if t[0]==last];_,d,last=m[0];s+=d;i+=1
print(len(s),card['size'],hashlib.sha256(s).hexdigest()==card['archive_sha256'],last==card['terminal_crc'])
a1=s[256:304].decode()
o=obs(c2);cap=o['captures.json'];res={}
for ch in o['channel-calibration.json']['channels']:
    p=ch['modulus'];tv=ch['test_vectors']
    for (x,y),(u,w) in itertools.combinations(tv,2):
        if (x-u)%p==0: continue
        g=(y-w)*pow(x-u,-1,p)%p;b=(y-g*x)%p
        if g and sum((g*a+b-c)%p==0 for a,c in tv)>=11: break
    v=next(r['captured'] for r in cap['records'] if r['channel']==ch['channel'])
    res[ch['channel']]=(p,(v-b)*pow(g,-1,p)%p)
ids=sorted(res)
while True:
    S=random.sample(ids,17);M=1;x=0
    for i in S:
        p,r=res[i];x+=M*((r-x)*pow(M,-1,p)%p);M*=p
    if x<2**150 and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==cap['sha256']: break
a2=f"{x}|"+','.join(i for i in ids if x%res[i][0]!=res[i][1])
print(a1,a2)
ans=(a1+'\n'+a2).encode();open('a1','wb').write(ans)
g=dec(2,ans);json.dump(g,open('f2.json','w'))
for c in g['cryptograms']:
    print(c['record'],'::',c['specification'],{k:str(v)[:200] for k,v in obs(c).items()})
