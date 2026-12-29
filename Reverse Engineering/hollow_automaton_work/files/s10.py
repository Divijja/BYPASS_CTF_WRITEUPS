def codec(D,spec):
    card=D['archive-card.json'];cal=D['codec-calibration.json']
    T=[None]*len(cal['possible_characters'])
    for w in cal['witnesses']:T[w['index']]=collections.Counter(w['observations']).most_common(1)[0][0]
    assert sorted(T)==cal['possible_characters']
    blocks={}
    for k,v in D.items():
        if not k.startswith('weaves'):continue
        raw=base64.b64decode(v['base64']);crc=int.from_bytes(raw[:4],'big');n=int.from_bytes(raw[4:6],'big');par=raw[6];s=raw[7:]
        if len(s)%2:continue
        tab=list(T);out=[];ok=True
        for c,i in zip(s[::2],s[1::2]):
            if not c or i>=len(tab):ok=False;break
            for _ in range(c):
                ch=tab.pop(i);tab.insert(0,ch);out.append(ch)
        if not ok or len(out)!=n:continue
        L=bytes(out);order=sorted(range(n),key=lambda i:(L[i],i))
        for r in range(n):
            p=r;t=bytearray()
            for _ in range(n):p=order[p];t.append(L[p])
            if zlib.crc32(bytes(t))==crc:blocks[crc,par,bytes(t)]=1
    res=[]
    def back(i,crc,msgs):
        for (c,par,t) in blocks:
            if c==crc and t[:3]==b'%02d|'%i:
                if i==0:res.append([t]+msgs)
                else:
                    for (c2,_,t2) in blocks:
                        if c2&255==par and t2[:3]==b'%02d|'%(i-1):back(i-1,c2,[t]+msgs)
    back(card['parts']-1,card['terminal_crc32'],[])
    for m in res:
        a=b''.join(t[3:] for t in m)
        if hashlib.sha256(a).hexdigest()==card['archive_sha256']:return a.decode()
    raise Exception('codec %d %d'%(len(blocks),len(res)))
SOLVERS['Textile Codec']=codec
def projcalc(D,spec):
    d=D['projection.json'];W,h=d['width'],d['height'];ms=d['measurements']
    m=cp_model.CpModel();x=[m.NewIntVar(0,d['max_cell'],'') for _ in range(W*h)]
    for r in range(h):m.Add(sum(x[r*W:(r+1)*W])==d['row_totals'][r])
    for c in range(W):m.Add(sum(x[c::W])==d['column_totals'][c])
    ok=[]
    for q in ms:
        b=m.NewBoolVar('');ok.append(b);e=sum(a*v for a,v in zip(q['mask'],x))
        m.Add(e==q['reading']).OnlyEnforceIf(b);m.Add(e!=q['reading']).OnlyEnforceIf(b.Not())
    m.Add(sum(ok)==len(ms)-7)
    S=cp_model.CpSolver();S.parameters.num_workers=8
    assert S.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return ''.join(str(S.Value(v)) for v in x)+'|'+','.join(sorted(q['id'] for q,b in zip(ms,ok) if not S.Value(b)))
SOLVERS['Projection Calc']=projcalc
