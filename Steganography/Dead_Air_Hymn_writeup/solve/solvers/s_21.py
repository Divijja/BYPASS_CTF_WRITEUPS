import ast,base64,zlib,hashlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def stripes(j):
    d=j['observations'][0]['json'];B=int(d['block_bytes']);st={}
    for o in j['observations'][1:]:
        b=base64.b64decode(o['base64']);assert zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big')
        st.setdefault(int.from_bytes(b[:2],'big'),{})[b[2]]=b[3:-4]
    out=b''
    for k in sorted(st):
        s=st[k];miss=[i for i in range(7) if i not in s];assert len(miss)==1
        x=bytearray(B)
        for v in s.values():
            for i in range(B): x[i]^=v[i]
        s[miss[0]]=bytes(x);out+=b''.join(s[i] for i in range(6))
    out=out[:int(d['size'])]
    assert hashlib.sha256(out).hexdigest()==d['archive_sha256']
    return out[256:304].decode()
def powers(j):
    d=j['observations'][0]['json'];inv={}
    for x,a,b in L(d['probes']): inv[b]=a
    return ','.join(str(inv[t]) for t in L(d['target']))
SOLVERS={'Erased Stripes':stripes,'Adjacent Powers':powers}
