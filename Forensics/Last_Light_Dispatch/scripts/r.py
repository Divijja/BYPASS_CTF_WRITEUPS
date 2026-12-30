import struct,collections,pickle
d=open('Last_Light_Dispatch.pcap','rb').read();i=24;fr=collections.defaultdict(list);order=[]
while i<len(d):
    ts,tu,cl,ol=struct.unpack('<IIII',d[i:i+16]);f=d[i+16:i+16+cl];i+=16+cl
    ip=f[14:];ih=(ip[0]&15)*4;tl,iid,fo=struct.unpack('>HHH',ip[2:8]);k=(ip[12:16],ip[16:20],ip[9],iid)
    if k not in fr:order.append((ts+tu/1e6,k))
    fr[k].append(((fo&0x1fff)*8,fo>>13&1,ip[ih:tl]))
U=[];bad=0
for t,k in order:
    L=sorted(fr[k]);b=bytearray();ok=True
    for off,mf,p in L:
        if off>len(b):ok=False;break
        b[off:off+len(p)]=p
    if not ok or L[-1][1]:bad+=1;continue
    if k[2]==17:
        sp,dp,ln=struct.unpack('>HHH',b[:6]);U.append((t,sp,dp,bytes(b[8:ln])))
print(len(U),bad,len(fr))
pickle.dump(U,open('u.pkl','wb'))
print(collections.Counter(u[3][:4] for u in U).most_common(10))
for u in U:
    if u[3][:4] in(b'LDC3',):print(u[0],u[3].decode(errors='replace'))
