exec(open('chain.py').read())
j=json.loads(open('page3.json').read());p=257
src=open('q1.py').read()
exec(src[src.index('def solve'):src.index('S=bw')])
G={}
for e in j['evidence'][1:]:
    b=base64.b64decode(e['base64']);assert len(b)==51
    G.setdefault(b[:10],[]).append((e['name'].split('/')[1][:-4],b[10],struct.unpack('>20H',b[11:])))
chunks={};bad=set()
for tag,v in G.items():
    cols=[]
    for c in range(20):
        co=bw([(x,y[c]) for _,x,y in v],8,2);cols.append(co)
        bad|={n for n,x,y in v if ev(co,x)!=y[c]}
    fr=bytes(cols[c][r] for r in range(8) for c in range(20))
    L=fr[1];body=fr[:2+L];assert zlib.crc32(body)==struct.unpack('>I',fr[2+L:6+L])[0]
    chunks[fr[0]]=fr[2:2+L].decode()
    print(tag,len(v))
assert sorted(chunks)==list(range(len(G))) and len(bad)==2*len(G)
ans=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
open('ans3.txt','w').write(ans);print(ans);print(page(4,ans))
