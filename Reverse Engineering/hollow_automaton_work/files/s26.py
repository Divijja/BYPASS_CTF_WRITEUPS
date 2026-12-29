def lifts(D,spec):
    o=D['observations.json'];s=[int(v) for v in o['terminal']]
    for i,j,c in reversed(o['operations']):
        assert i!=j;s[i]-=c*s[j]**2
    a=','.join(map(str,s));assert H(a)==o['answer_sha256'];return a
SOLVERS['Integer Lifts']=lifts
def direc(D,spec):
    card=D['directory-card.json'];B=collections.defaultdict(set)
    for k,v in D.items():
        if not k.startswith('fragments'):continue
        raw=base64.b64decode(v['base64'])
        for rev in 'AB':
            if rev=='A':par,ordn=raw[0],raw[1];ln=int.from_bytes(raw[2:4],'little');crc=int.from_bytes(raw[4:8],'little')
            else:crc=int.from_bytes(raw[:4],'big');ordn,par=raw[4],raw[5];ln=int.from_bytes(raw[6:8],'big')
            body=raw[8:];key=(par^(ordn*29))&255;body=bytes(c^key for c in body)
            if len(body)%2:continue
            pairs=[(body[i],body[i+1]) if rev=='A' else (body[i+1],body[i]) for i in range(0,len(body),2)]
            if any(not c for c,v_ in pairs):continue
            run=b''.join(bytes([v_])*c for c,v_ in pairs);out=bytearray();prev=0
            for d in run:prev^=d;out.append(prev)
            out=bytes(out)
            # payload_length may describe stored or plaintext bytes
            if zlib.crc32(out)==crc and ln in(len(body),len(out)):B[crc].add((ordn,par,out))
    n=card['blocks'];res=[]
    def back(i,crc,acc):
        for o,par,t in B.get(crc,()):
            if o!=i%8:continue
            if i==0:
                if par==0:res.append([t]+acc)
            else:
                for c2 in B:
                    if c2&255==par:back(i-1,c2,[t]+acc)
    back(n-1,card['terminal_crc32'],[])
    for r in res:
        a=b''.join(r)
        if hashlib.sha256(a).hexdigest()==card['archive_sha256']:return a.decode()
    raise Exception('direc %d %d'%(len(B),len(res)))
SOLVERS['Archive of Echoes: Broken Directory']=direc
