import ast,base64,zlib,hashlib,itertools
from collections import Counter
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def mark(j):
    d=j['observations'][0]['json'];w=int(d['width']);b=base64.b64decode(d['rgb']);bits=[]
    for x,y in L(d['fiducials']):
        i=(y*w+x)*3;bits.append((b[i]^b[i+1]^b[i+2])&1)
    return bytes(int(''.join(map(str,bits[k:k+8])),2) for k in range(0,len(bits),8)).decode()
def textile(j):
    o={x['name']:x for x in j['observations']};card=o['archive-card.json']['json'];cal=o['codec-calibration.json']['json']
    table=[None]*len(L(cal['possible_characters']))
    for w in L(cal['witnesses']):
        v,n=Counter(w['observations']).most_common(1)[0];assert n>=3;table[w['index']]=v
    miss=set(L(cal['possible_characters']))-set(table)
    gaps=[i for i,v in enumerate(table) if v is None]
    assert len(gaps)<=1,(len(gaps))
    for g in gaps: table[g]=miss.pop()
    assert len(set(table))==len(table)
    good={}
    for n,x in o.items():
        if not n.endswith('.dat'): continue
        b=base64.b64decode(x['base64']);crc=int.from_bytes(b[:4],'big');size=int.from_bytes(b[4:6],'big');prev=b[6];s=b[7:]
        if len(s)%2: continue
        idx=[]
        for c,i in zip(s[::2],s[1::2]):
            if not c or i>=len(table): idx=None;break
            idx+=[i]*c
        if idx is None or len(idx)!=size: continue
        t=table[:];last=[]
        for i in idx:
            v=t.pop(i);t.insert(0,v);last.append(v)
        nxt=sorted(range(size),key=lambda i:(last[i],i))
        for r in range(size):
            p=nxt[r];out=[]
            for _ in range(size):
                out.append(last[p]);p=nxt[p]
            out=bytes(out)
            if zlib.crc32(out)==crc and out[2:3]==b'|' and out[:2].isdigit():
                good.setdefault(int(out[:2]),set()).add((out,prev));break
    N=int(card['parts']);tc=int(card['terminal_crc32'])
    def chains(k,crclow,tail):
        if k<0: yield tail;return
        for out,prev in good.get(k,()):
            c=zlib.crc32(out)
            if (crclow is None and c==tc) or (crclow is not None and c&255==crclow):
                yield from chains(k-1,prev,[out]+tail)
    for ch in chains(N-1,None,[]):
        for cand in (b''.join(c[3:] for c in ch),b''.join(ch)):
            if hashlib.sha256(cand).hexdigest()==card['archive_sha256']:
                return b''.join(c[3:] for c in ch).decode()
    raise Exception(('nochain',{k:len(v) for k,v in good.items()}))
SOLVERS={'Three-Plane Watermark':mark,'Textile Codec':textile}
