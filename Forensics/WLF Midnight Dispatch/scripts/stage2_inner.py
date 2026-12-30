# Inner capture: LDA3 chunks -> 18 encrypted sections, LDP3 -> initial dispatch key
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
import itertools
P=collections.defaultdict(list)
for m in M:
    p=m[2]
    if p[:4]==b'LDP3':
        a,b,L=struct.unpack('>IHH',p[4:12]);P[a].append(p[12:12+L])
for c in itertools.product(*[P[i] for i in sorted(P)]):
    try: z=zlib.decompress(b''.join(c));open('init.txt','wb').write(z);print('dispatch:',z.decode())
    except Exception as e: pass
