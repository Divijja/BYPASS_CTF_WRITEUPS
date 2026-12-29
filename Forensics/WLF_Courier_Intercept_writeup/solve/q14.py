exec(open('chain.py').read())
E=json.loads(open('page14.json').read())['evidence'];c=E[0]['json']
pl=[]
for e in E[1:]:
    b=base64.b64decode(e['base64']);o=[]
    for bit,cnt in struct.iter_unpack('<BI',b): o+=[bit]*cnt
    pl.append(o)
print([len(x) for x in pl])
mp=[]
for j in range(8):
    r=sorted((sum(((a>>i&1)^q)!=(b>>j&1) for a,b in c['samples']),i,q) for i in range(8) for q in range(2));print(r[:2]);mp.append(r[0][1:])
assert len({i for i,q in mp})==8
for msb in (0,1):
    out=bytearray()
    for k in range(len(pl[0])):
        v=0
        for n in range(8):
            j=7-n if msb else n;i,q=mp[j];v|=(pl[n][k]^q)<<i
        out.append(v)
    if hashlib.sha256(out).hexdigest()==c['archive_sha256']:
        ans=out[256:304].decode();print(ans);open('ans14.txt','w').write(ans);r=page(15,ans);print(r[:9000],len(r))
