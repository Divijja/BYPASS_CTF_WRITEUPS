exec(open('chain.py').read())
j=json.loads(open('page4.json').read());E=j['evidence']
card=E[0]['json'];table=[None]*95
for w in E[1]['json']['witnesses']:
    table[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
table=bytes(table) if False else table
assert sorted(table)==list(range(32,127))
def ibwt(L,i):
    order=sorted(range(len(L)),key=lambda k:(L[k],k));r=bytearray()
    for _ in L:
        i=order[i];r.append(L[i])
    return bytes(r)
good={}
for e in E[2:]:
    b=base64.b64decode(e['base64']);crc,size,par=struct.unpack('>IHB',b[:7]);run=b[7:]
    if len(run)%2 or 0 in run[::2] or any(v>94 for v in run[1::2]) or sum(run[::2])!=size: continue
    t=list(table);L=bytearray()
    for c,ix in zip(run[::2],run[1::2]):
        for _ in range(c):
            ch=t.pop(ix);t.insert(0,ch);L.append(ch)
    for i in range(size):
        o=ibwt(L,i)
        if zlib.crc32(o)==crc and o[2:3]==b'|' and o[:2].isdigit():
            good[crc]=(int(o[:2]),par,o[3:].decode(),o);break
for c,v in sorted(good.items(),key=lambda x:x[1][0]): print(hex(c),v[0],v[1],v[2])
def walk(crc,need):
    idx,par,msg,o=good[crc]
    if idx!=need: return
    if need==0: yield [crc]; return
    for c,v in good.items():
        if c&255==par and v[0]==need-1:
            for ch in walk(c,need-1): yield ch+[crc]
for ch in walk(card['terminal_crc32'],15):
    msgs=''.join(good[c][2] for c in ch)
    for name,x in (('msg',msgs.encode()),('plain',b''.join(good[c][3] for c in ch))):
        if hashlib.sha256(x).hexdigest()==card['archive_sha256']:
            print('OK',name);open('ans4.txt','w').write(msgs);print(msgs);print(page(5,msgs))
