import sqlite3,sys,json,hashlib,zlib,struct,os
sys.stdout.reconfigure(encoding='utf-8')
S=os.path.dirname(os.path.abspath(__file__))+'/../out'
c=sqlite3.connect(S+'/evidence.sqlite')
A={}
for s,p,t,pl,k in c.execute('select * from archive order by sequence,part'):
    if zlib.crc32(pl)==k:A.setdefault(s,{}).setdefault(p,set()).add(pl)
def rec(seq,prev):
    ct=b''.join(next(iter(A[seq][p])) for p in sorted(A[seq]))
    ks=hashlib.shake_256(b'BI'+seq.to_bytes(4,'big')+prev.encode()).digest(len(ct))
    r=zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
    assert r[:4]==b'PLR4'
    i=4;out=[]
    while i<len(r):
        hl,n=struct.unpack('>II',r[i:i+8]);i+=8;h=json.loads(r[i:i+hl]);i+=hl;F={}
        for _ in range(n):
            nl,sz=struct.unpack('>HI',r[i:i+6]);i+=6;nm=r[i:i+nl].decode();i+=nl;F[nm]=r[i:i+sz];i+=sz
        out.append((h,F))
    return out
def prevfor(seq):
    return 'DISPATCH-7F28A63F4593D42F905D8196743FA30CE3D93266E8DAFF88' if seq==1 else open(S+f'/a{seq-1}.txt').read()
def load(seq):return rec(seq,prevfor(seq))
def save(seq,ans):
    open(S+f'/a{seq}.txt','w',newline='').write(ans);print('answer',seq,ans[:300])
def show(seq):
  for k,(h,F) in enumerate(load(seq)):
    print('=== part',k,h.get('record'),'\n',h.get('specification'))
    print({k:v for k,v in h.items() if k not in('record','specification')})
    for nm,b in F.items():
        print('--',nm,len(b))
        try:
            j=json.loads(b)
            def sh(x,d=0):
                if isinstance(x,dict):return '{'+', '.join(f'{k}: {sh(v,d+1)}' for k,v in list(x.items())[:12])+'}'
                if isinstance(x,list):return f'[{len(x)}x '+', '.join(sh(v,d+1) for v in x[:3])+']'
                return repr(x)[:90]
            print(sh(j)[:1500])
        except Exception:print(b[:700])
