# Outer capture: IPv4 reassembly -> control manifest -> 7 XOR-masked streams -> inner pcap
import sys,struct,collections,zlib,json,hashlib
d=open(sys.argv[1],'rb').read()
o=24;F=collections.defaultdict(list);n=0
while o<len(d):
    s,u,l,_=struct.unpack('<IIII',d[o:o+16]); ip=d[o+30:o+16+l]; o+=16+l; n+=1
    h=(ip[0]&15)*4; tot,ipid,fl=struct.unpack('>HHH',ip[2:8])
    F[(ip[12:16],ip[16:20],ip[9],ipid)].append(((fl&0x1fff)*8,fl>>13&1,ip[h:tot],n,s+u/1e6))
D=[]
for k,v in F.items():
    D.append((k,v))
for k,v in D:
    if k[0]==bytes([192,0,2,1]):
        u=b''.join(x[2] for x in sorted(v))
        t=u[16:].decode()
        open('man.json','w').write(t)
        j=json.loads(t)
        for key,val in j.items():
            if key!='flows': print(key,':',val)
        for f in j['flows']: print({a:(b if a!='calibration' else len(b)) for a,b in f.items()})
j=json.load(open('man.json'));streams=[]
for f in j['flows']:
    a,b=f['calibration'][0];M=bytes(x^y for x,y in zip(bytes.fromhex(a),bytes.fromhex(b)))
    ch=collections.defaultdict(set)
    for k,v in D:
        if '.'.join(map(str,k[0]))!=f['src'] or '.'.join(map(str,k[1]))!=f['dst']: continue
        u=bytearray()
        for off,m,x,_,_t in sorted(v):
            u[off:off+len(x)]=x
        sp,dp,l,_c=struct.unpack('>HHHH',u[:8]);p=bytes(u[8:l])
        if (sp,dp)!=(f['sport'],f['dport']) or p[:3]!=b'SR9': continue
        sid,seq,ep,bl=struct.unpack('>BHBH',p[3:9])
        if sid!=f['stream'] or ep!=f['epoch'] or len(p)!=13+bl or zlib.crc32(p[:-4])!=int.from_bytes(p[-4:],'big'): continue
        i=(seq-f['first_seq'])%65536
        ch[i].add(bytes(c^M[(i+n)%8] for n,c in enumerate(p[9:-4])))
    idx=sorted(ch)
    out=b''.join(next(iter(ch[i])) for i in idx)
    print(f['stream'],len(idx),idx[:3],idx[-1],max(map(len,ch.values())),len(out),f['length'],hashlib.sha256(out).hexdigest()==f['sha256'])
    streams.append(out)
r=bytearray()
for i in range(max(map(len,streams))):
    for s in streams:
        if i<len(s): r.append(s[i])
assert len(r)==j['compressed_bytes']
z=zlib.decompress(bytes(r));open('out.bin','wb').write(z);assert hashlib.sha256(z).hexdigest()==j['archive_sha256'];print('inner pcap verified:',len(z),'bytes')
