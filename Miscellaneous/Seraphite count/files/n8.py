import json,zlib
exec(open('chain.py').read())
j=json.load(open('note8.json'))['evidence'][0]['json']
print({k:(v if k not in('known','parities','observations') else len(v)) for k,v in j.items()})
ky=[k for k in j if isinstance(j[k],list)][0]
print(j[ky][:3])
eqs=[]
for p in j[ky]:
    cells=p.get('cells',p.get('indices')); val=p.get('parity',p.get('xor',p.get('value')))
    eqs.append((sum(1<<c for c in set(cells)),val))
eqs+=[(1<<int(k),v) for k,v in j['known'].items()]
piv={}
for m,v in eqs:
    for b,(pm,pv) in piv.items():
        if m>>b&1: m^=pm;v^=pv
    if m:
        b=m.bit_length()-1
        for k,(pm,pv) in list(piv.items()):
            if pm>>b&1: piv[k]=(pm^m,pv^v)
        piv[b]=(m,v)
    else: assert not v
print(len(piv))
assert len(piv)==169
a=''.join(str(piv[i][1]) for i in range(169))
print(zlib.crc32(a.encode()))
json.dump(a,open('a8.json','w'))
unlock(9,a)
