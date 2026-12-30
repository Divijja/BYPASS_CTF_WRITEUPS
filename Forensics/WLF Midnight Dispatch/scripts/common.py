# Shared helpers: section loading, SHAKE256 chain decryption, record parsing
import struct,collections,zlib,hashlib,json
d=open('out.bin','rb').read();o=24;F=collections.defaultdict(list);n=0
while o<len(d):
    s,u,l,_=struct.unpack('<IIII',d[o:o+16]);ip=d[o+30:o+16+l];o+=16+l;n+=1
    h=(ip[0]&15)*4;tot,ipid,fl=struct.unpack('>HHH',ip[2:8])
    F[(ip[12:20],ip[9],ipid)].append(((fl&0x1fff)*8,fl>>13&1,ip[h:tot],n,s+u/1e6,ip[:h]))
M=[];bad=collections.Counter()
for k,v in F.items():
    seg={}
    for off,mf,x,i,t,_ in v: seg.setdefault(off,set()).add((mf,x))
    conf=any(len(s)>1 for s in seg.values())
    u=bytearray()
    for off in sorted(seg):
        mf,x=sorted(seg[off])[0]; u[off:off+len(x)]=x
    l=int.from_bytes(u[4:6],'big')
    bad[(len(v),tuple(sorted(seg)),conf,l==len(u))]+=1
    M.append((min(a[3] for a in v),k,bytes(u[8:l]),conf,v,struct.unpack('>HH',u[:4])))
S=collections.defaultdict(dict)
for m in M:
    p=m[2]
    if p[:4]!=b'LDA3' or zlib.crc32(p[:-4])!=int.from_bytes(p[-4:],'big'):continue
    r,i,t,L=struct.unpack('>HHHH',p[4:12]); assert len(p)==16+L; S[r][i]=p[12:-4]
S={r:b''.join(v[i] for i in range(len(v))) for r,v in S.items()}
def dec(seq,prev):
    c=S[seq];ks=hashlib.shake_256(b'SR'+seq.to_bytes(4,'big')+prev.encode()).digest(len(c))
    z=zlib.decompress(bytes(a^b for a,b in zip(c,ks)))
    assert z[:4]==b'LNP3';o=4;R=[]
    while o<len(z):
        n=struct.unpack('<I',z[o:o+4])[0];R.append(json.loads(z[o+4:o+4+n]));o+=4+n
    return R
INIT=open('init.txt').read()
import base64,pickle,itertools,math,re
def advance(n,answers,show=False):
    prev='\n'.join(answers); R=dec(n+1,prev); pickle.dump(R,open(f'r{n+1}.pkl','wb'))
    if show:
        for r in R:
            print('##',r['record']);print(r['specification'])
            for o in r['observations']:
                for k,v in o.items():
                    if k!='name': s=json.dumps(v);print(o['name'],k,len(s),s[:250])
def load(n):
    if n==1: return dec(1,INIT)
    if n==2: return dec(2,open('prev2.txt').read())
    return pickle.load(open(f'r{n}.pkl','rb'))
def obs(r,name): o=next(o for o in r['observations'] if o['name']==name);return o.get('json',o.get('base64',o.get('text')))
