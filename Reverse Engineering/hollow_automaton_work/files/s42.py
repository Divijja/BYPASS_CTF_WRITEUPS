def bitbus(D,spec):
    o=D['observations.json'];src=[];mask=[]
    for j in range(32):
        _,i,m=max((sum(((x>>i)&1)^m==(y>>j)&1 for x,y in o['probes']),i,m) for i in range(32) for m in(0,1));src.append(i);mask.append(m)
    assert sorted(src)==list(range(32))
    out=b''
    for y in o['target']:
        x=0
        for j in range(32):x|=(((y>>j)&1)^mask[j])<<src[j]
        out+=x.to_bytes(4,'little')
    for c in(out.rstrip(b'\0'),out):
        a=c.decode()
        if H(a)==o['answer_sha256']:return a
    raise Exception('bitbus '+out.decode())
SOLVERS['Rotated Bit Bus']=bitbus
def stripe(D,spec):
    o=D['rack-card.json'];p=o['field'];k=o['degree'];G=collections.defaultdict(list)
    for n,v in D.items():
        if n.startswith('shards/'):
            raw=base64.b64decode(v['base64']);x=raw[10];G[raw[:10]].append((x,[int.from_bytes(raw[11+2*i:13+2*i],'big') for i in range(20)],n.split('/')[1][:-4]))
    chunks={};bad=[]
    for tag,l in G.items():
        cols=[bw([(x,v[c]) for x,v,_ in l],p,k,o['corrupt_per_group']) for c in range(20)]
        fr=bytes(cols[c][r] for r in range(8) for c in range(20))
        idx,ln=fr[0],fr[1];body=fr[:2+ln];assert zlib.crc32(body)==int.from_bytes(fr[2+ln:6+ln],'big') and not any(fr[6+ln:])
        chunks[idx]=fr[2:2+ln].decode()
        b=[n for x,v,n in l if any(sum(cols[c][r]*pow(x,r,p) for r in range(k+1))%p!=v[c] for c in range(20))]
        assert len(b)==o['corrupt_per_group'];bad+=b
    assert sorted(chunks)==list(range(len(chunks)))
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
SOLVERS['Stripe Morgue']=stripe
