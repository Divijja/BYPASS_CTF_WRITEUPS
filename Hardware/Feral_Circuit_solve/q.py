import sys,pickle,zlib
rows=pickle.load(open(sys.argv[1],'rb'))
m0=[(c,d) for m,c,d,e in rows if m==0]
mp=[];total=0
for lb in range(8):
    sc=[]
    for pb in range(8):
        diff=sum(((c>>lb)^(d>>pb))&1 for c,d in m0)
        sc.append((min(diff,80-diff),pb,int(diff>40)))
    sc.sort();mp.append(sc[0]);total+=sc[0][0]
    print(lb,sc[:2])
print(total)
def dec(x): return sum((((x>>pb)&1)^inv)<<lb for lb,(_,pb,inv) in enumerate(mp))
a=bytes(dec(d) for m,c,d,e in rows if m==1)
print(a,len(a),zlib.crc32(a))
blob=b''.join(e.to_bytes(32,'big') for m,c,d,e in rows if m==2)[:1575824]
open(sys.argv[2],'wb').write(blob)
i=0;rec=[]
while i<len(blob):
    n=int.from_bytes(blob[i:i+4],'big');rec.append(blob[i+4:i+4+n]);i+=4+n
print(len(rec),i,[len(r) for r in rec[:8]])
