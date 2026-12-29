exec(open('chain.py').read())
ev_=json.loads(open('page13.json').read())['evidence'];c=ev_[0]['json'];R=ev_[1]['json']
AL=c['canonical_alphabet'];m={}
for e in c['examples']:
    std=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
    assert len(std)==len(e['encoded'])
    for a,b in zip(e['encoded'],std): assert m.setdefault(a,b)==b
parts={r['order']:r['content'] for r in R if zlib.crc32(r['content'].encode())==r['crc32']}
assert sorted(parts)==list(range(len(parts)))
s=''.join(parts[i] for i in sorted(parts));missing=set(s)-set(m);print(len(m),missing)
assert not missing
t=''.join(m[x] for x in s);b=base64.b32decode(t+'='*(-len(t)%8))
print(len(b),hashlib.sha256(b).hexdigest()==c['archive_sha256'])
ans=b[256:304].decode();print(ans)
open('ans13.txt','w').write(ans);r=page(14,ans);print(r[:9000],len(r))
