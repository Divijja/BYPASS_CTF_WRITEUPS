import struct,sys,collections
d=open(sys.argv[1],'rb').read()
m=d[:4]; e='<' if m in (b'\xd4\xc3\xb2\xa1',b'\x4d\x3c\xb2\xa1') else '>'
print(m.hex(), struct.unpack(e+'I',d[20:24])[0])
def pk():
    o=24;n=0
    while o+16<=len(d):
        s,us,cl,ol=struct.unpack(e+'IIII',d[o:o+16]);o+=16
        yield n,s+us/1e6,d[o:o+cl];o+=cl;n+=1
P=list(pk())

import collections
fr=collections.defaultdict(dict);last={};D=[];other=[]
for n,t,p in P:
    if p[12:14]!=b'\x08\x00': other.append((n,p));continue
    ip=p[14:];h=(ip[0]&15)*4;tl=struct.unpack('>H',ip[2:4])[0]
    ident,ff=struct.unpack('>HH',ip[4:8]);off=(ff&0x1fff)*8;mf=ff&0x2000
    key=(ip[12:16],ip[16:20],ident,ip[9])
    if not mf and not off: D.append((n,t,ip[9],ip[12:16],ip[16:20],ip[h:tl],None));continue
    fr[key].setdefault(off,[]).append((n,t,ip[h:tl],mf))
def ip_s(b): return '.'.join(map(str,b))

def reasm():
    for k,v in fr.items():
        buf=b''
        for o,l in sorted(v.items()):
            vs={x[2] for x in l}
            if len(vs)>1: print('CONFLICT',ip_s(k[0]),k[2],o,[(x[0],x[2].hex()) for x in l])
            assert o==len(buf),(ip_s(k[0]),k[2],o,len(buf))
            buf+=l[0][2]
        yield min(x[0] for l in v.values() for x in l),k,buf
ALL=[(d_[0],ip_s(d_[3]),None,d_[5]) for d_ in D]+[(n,ip_s(k[0]),k[2],b) for n,k,b in reasm()]
ALL.sort()
