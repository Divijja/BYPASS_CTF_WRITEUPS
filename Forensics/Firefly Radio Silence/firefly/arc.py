import zlib,hashlib,struct,json
d=open('out/inner.wav','rb').read()
i=d.index(b'nARC',1686500);n=int.from_bytes(d[i+4:i+8],'little');p=d[i+8:i+8+n]
nib=[p[j]&15 for j in range(0,n,2)]
s=bytes(nib[j]*16+nib[j+1] for j in range(0,len(nib)-1,2))
open('out/stream.bin','wb').write(s)
o=0;recs=[]
while o+4<=len(s):
    L=int.from_bytes(s[o:o+4],'little')
    if L==0 or o+4+L>len(s):break
    recs.append(s[o+4:o+4+L]);o+=4+L
print(len(s),o,len(recs),[len(r) for r in recs])
prev=open('out/dispatch.bin','rb').read()
ct=recs[0]
for dom in [b'QB']:
    pt=bytes(a^b for a,b in zip(ct,hashlib.shake_256(dom+struct.pack('>I',1)+prev).digest(len(ct))))
    q=zlib.decompress(pt);print(len(q),q[:4])
    k=q.index(b'{"') if b'{"' in q else None
    l=int.from_bytes(q[4:8],'little')
    l=int.from_bytes(q[4:8],"little");print(l,q[8:8+l].decode());print("REST",len(q)-8-l,q[8+l:8+l+200])
    open('out/r1.bin','wb').write(q)
