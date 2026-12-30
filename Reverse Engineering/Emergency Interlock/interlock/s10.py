import zlib
exec(open('nx.py').read())
e=json.load(open('n10.json'))['evidence'][0]['json'];n=e['width']**2
eqs=[(sum(1<<i for i in set(p['cells'])),p['parity']) for p in e['parities']]+[(1<<int(k),v) for k,v in e['known'].items()]
piv={}
for m,v in eqs:
    for b,(pm,pv) in piv.items():
        if m>>b&1:m^=pm;v^=pv
    if m:
        b=m.bit_length()-1
        for k,(pm,pv) in piv.items():
            if pm>>b&1:piv[k]=(pm^m,pv^v)
        piv[b]=(m,v)
    else:assert not v
free=[i for i in range(n) if i not in piv];print('rank',len(piv),'free',len(free),[k for k in e if k not in('known','parities')],{k:e[k] for k in e if k not in('known','parities')})
for f in range(1<<len(free)):
    x=sum(1<<free[i] for i in range(len(free)) if f>>i&1)
    for b,(m,v) in piv.items():
        if (bin(m&x&~(1<<b)).count('1')+v)&1:x|=1<<b
    s=''.join(str(x>>i&1) for i in range(n))
    c=e.get('crc32')
    if c is None or zlib.crc32(s.encode())==c:
        for r in range(13):print(s[r*13:r*13+13].replace('0','.').replace('1','#'))
        submit(11,s);break
