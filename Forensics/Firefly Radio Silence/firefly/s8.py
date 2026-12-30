from chain import *
B=rec(8)
j=B[0]['observations'][0]['json'];print([k for k in j])
known={int(k):v for k,v in j['known'].items()}
key=[k for k in j if k not in('width','known','crc32','image_crc32')]
obs=[j[k] for k in key if isinstance(j[k],list)][0]
rows=[]
for o in obs:
    if isinstance(o,dict):
        v=list(o.values());cells=[x for x in v if isinstance(x,list)][0];par=[x for x in v if isinstance(x,int)][-1]
    else: cells,par=o[0],o[1]
    m=0
    for c in cells:
        if c in known:par^=known[c]
        else:m^=1<<c
    rows.append((m,par))
piv={}
for m,p in rows:
    for b,(pm,pp) in piv.items():
        if m>>b&1:m^=pm;p^=pp
    if m:
        b=m.bit_length()-1
        for k,(pm,pp) in list(piv.items()):
            if pm>>b&1:piv[k]=(pm^m,pp^p)
        piv[b]=(m,p)
    else:assert p==0
unk=[i for i in range(169) if i not in known];print(len(unk),len(piv))
bits=''.join(str(known[i]) if i in known else str(piv[i][1]) for i in range(169))
crc=[j[k] for k in j if 'crc' in k];print(zlib.crc32(bits.encode()),crc);a1=bits
j=B[1]['observations'][0]['json']
al=j['alphabet'];w=j['weights'];tot=sum(w);cum=[sum(w[:i]) for i in range(len(w))]
num=int(j['tag_hex'],16);den=1<<j['denominator_power'];out=''
for _ in range(j['length']):
    t=num*tot
    i=max(i for i in range(len(w)) if cum[i]*den<=t)
    out+=al[i];num=t-cum[i]*den;den*=w[i]
print(out,zlib.crc32(out.encode())==j['crc32']);a2=out
save(8,[a1,a2]);show(rec(9),700)
