exec(open('chain.py').read())
d=json.loads(open('page15.json').read())['evidence'][0]['json'];b=base64.b64decode(d['image']);R={}
i=b.find(b'\x9d\x53\x52')
while i>=0:
    if i+26<=len(b):
        L=b[i+25];end=i+26+L
        if end+20<=len(b):
            body=b[i+3:end];dg=b[end:end+16]
            if hashlib.sha256(body).digest()[:16]==dg and zlib.crc32(b[i+3:end+16])==struct.unpack('>I',b[end+16:end+20])[0]:
                R[dg]=(body[6:22],b[i+26:end],struct.unpack('>H',body[:2])[0])
    i=b.find(b'\x9d\x53\x52',i+1)
cur=bytes.fromhex(d['terminal']);out=[]
while cur!=bytes(16):
    par,pay,seq=R[cur];out.append((seq,pay));cur=par
print(len(R),[s for s,_ in out[::-1]])
ans=b''.join(p for _,p in out[::-1]).decode();print(ans,hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
open('ans15.txt','w').write(ans);r=page(16,ans);print(r[:9000],len(r))
