import sys,json,re,zlib,hashlib,struct
t=open(sys.argv[1]).read()
C,_=json.JSONDecoder().raw_decode(t[t.index('CONTROL {')+8:])
v={};S=[]
for blk in re.split(r'^#',t[t.index('$enddefinitions'):],flags=re.M)[1:]:
    o=v.get('A')
    for l in blk.split('\n')[1:]:
        if not l or l[0]=='$':continue
        if l[0]=='b': a,b=l[1:].split();v[b]=int(a,2)
        else: v[l[1:]]=l[0]
    if v['A']=='1' and o!='1':S.append((v['B'],v['C'],v['D'],v['E']))
cal=[(c,d) for m,c,d,e in S if m==0]
P=[]
for i in range(8): # logical bit i
    P.append(min((sum((c>>i&1)^(d>>j&1)^x for c,d in cal),j,x) for j in range(8) for x in(0,1)))
print(len(cal),P,'errs',sum(p[0] for p in P))
anc=bytes(sum(((d>>j&1)^x)<<i for i,(_,j,x) in enumerate(P)) for m,c,d,e in S if m==1)
print(anc,zlib.crc32(anc)==C['anchor_crc32'],len(anc))
ar=b''.join(e.to_bytes(32,'big') for m,c,d,e in S if m==2)[:C['archive_bytes']]
recs=[];p=0
while p<len(ar):
    n=struct.unpack('>I',ar[p:p+4])[0];recs.append(ar[p+4:p+4+n]);p+=4+n
print(len(recs),[len(r) for r in recs])
import pickle;pickle.dump((C,anc.decode(),recs),open(sys.argv[2]+'/recs.pkl','wb'))
def opn(k,prev):
    r=recs[k-1];s=hashlib.shake_256(C['domain'].encode()+struct.pack('>I',k)+prev.encode()).digest(len(r))
    return zlib.decompress(bytes(a^b for a,b in zip(r,s)))
o=opn(1,anc.decode());open(sys.argv[2]+'/r1.bin','wb').write(o);print(len(o));print(o[:6000])
