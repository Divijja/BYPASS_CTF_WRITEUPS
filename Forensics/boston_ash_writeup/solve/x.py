import sqlite3,sys,json,hashlib,zlib,struct,io
sys.stdout.reconfigure(encoding='utf-8')
S=sys.argv[1]
c=sqlite3.connect(S+'/evidence.sqlite')
cfg=json.loads(c.execute('select value from configuration').fetchone()[0])
J={}
for s,r,p,d,pl,k,st in c.execute('select * from journal'):
    if zlib.crc32(pl)==k and hashlib.sha256(struct.pack('>HH',s,r)+bytes.fromhex(p)+pl).hexdigest()[:32]==d:J[d]=(s,r,p,pl)
d=cfg['terminal'];chain=[]
while d!='0'*32:
    s,r,p,pl=J[d];chain.append(pl);d=p
j=b''.join(chain[::-1]);print('journal',len(chain),j[:200],j.hex())
A={}
for s,p,t,pl,k in c.execute('select * from archive order by sequence,part'):
    if zlib.crc32(pl)==k:A.setdefault(s,{}).setdefault(p,set()).add(pl)
seq=int(sys.argv[2]) if len(sys.argv)>2 else 1
def dec(seq,prev):
    ct=b''.join(next(iter(A[seq][p])) for p in sorted(A[seq]))
    ks=hashlib.shake_256(cfg['domain'].encode()+seq.to_bytes(4,'big')+prev.encode()).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
tok=open(S+'/dispatch.bin').read()
for cand in [tok,j.decode('latin1')]:
    try:
        r=dec(1,cand);print('ok with',cand[:80]);open(S+'/r1.bin','wb').write(r);print(len(r),r[:3000]);break
    except Exception as e:print('fail',e)
