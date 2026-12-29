import ast,base64,zlib,hashlib
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def quad(j):
    d=j['observations'][0]['json'];bins=L(d['bins']);N=int(d['block_samples']);al=d['alphabet']
    def dec(x,thr):
        x=np.array(x,float).reshape(-1,N);out=[]
        for b in x:
            F=np.abs(np.fft.rfft(b));v=np.array([F[k] for k in bins]);i=np.argsort(v)[::-1]
            out.append((int(i[0]),) if v[i[1]]<thr*v[i[0]] else tuple(sorted((int(i[0]),int(i[1])))))
        return out
    for thr in (0.5,0.4,0.3,0.6,0.7,0.25):
        p=dec(L(d['pilot']),thr)
        if len(set(p))!=len(al): continue
        m=dict(zip(p,al));t=dec(L(d['target']),thr)
        if all(s in m for s in t):
            out=''.join(m[s] for s in t)
            if hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']: return out
    raise Exception('fail')
def echo(j):
    card=j['observations'][0]['json'];N=int(card['blocks']);tc=int(card['terminal_crc32'])
    valid=[]
    for o in j['observations'][1:]:
        b=base64.b64decode(o['base64']);h=b[:8];s=b[8:]
        for rev in 'AB':
            if rev=='A': par,ordn,ln,crc=h[0],h[1],int.from_bytes(h[2:4],'little'),int.from_bytes(h[4:8],'little')
            else: crc,ordn,par,ln=int.from_bytes(h[:4],'big'),h[4],h[5],int.from_bytes(h[6:8],'big')
            if ln!=len(s) or ln%2: continue
            w=bytes(c^((par^(ordn*29))&255) for c in s)
            out=bytearray();prev=0;bad=False
            for k in range(0,ln,2):
                c,v=(w[k],w[k+1]) if rev=='A' else (w[k+1],w[k])
                if not c: bad=True;break
                for _ in range(c): prev^=v;out.append(prev)
            if not bad and zlib.crc32(out)==crc: valid.append((ordn,par,crc,bytes(out)))
    res=[]
    def rec(pos,need_low,tail):
        if res: return
        if pos<0: res_ok(tail);return
        for o,par,crc,p in valid:
            if o==pos%8 and ((crc==tc) if need_low is None else crc&255==need_low):
                if pos==0 and par!=0: continue
                rec(pos-1,par,[p]+tail)
    def res_ok(tail):
        a=b''.join(tail)
        if hashlib.sha256(a).hexdigest()==card['archive_sha256']: res.append(a)
    rec(N-1,None,[])
    return res[0].decode()
SOLVERS={'Quadrature Watermark':quad,'Archive of Echoes: Broken Directory':echo}
