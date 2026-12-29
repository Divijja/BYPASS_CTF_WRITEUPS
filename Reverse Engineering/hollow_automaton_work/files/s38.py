import wave
def tones(D,spec):
    card=D['terminal-card.json']
    def load(n):
        w=wave.open(io.BytesIO(base64.b64decode(D[n]['base64'])));return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float),w.getframerate()
    tr,fs=load('training.wav');rec,_=load('recording.wav');al=card['alphabet'];syms=card['training_symbols']
    F=np.array(card['nominal_frequency_candidates'],dtype=float);N=card['nominal_training_samples']
    d=len(tr)/len(syms);kappa=d/N
    def mags(seg):
        t=np.arange(len(seg))/fs
        return np.abs(np.exp(-2j*np.pi*np.outer(F/kappa,t))@seg)
    book={}
    for i,s in enumerate(syms):
        seg=tr[int(round(i*d))+8:int(round((i+1)*d))-8];m=mags(seg);a,b=sorted(np.argsort(m)[-2:]);book[s]=(int(F[a]),int(F[b]))
    print('kappa',kappa,len(tr),len(set(book.values())))
    inv={v:k for k,v in book.items()};assert len(inv)==32
    total=len(card['sync'])+card['payload_symbols']+7
    lo,hi=card['start_interval'];cand=[]
    for dlt in card['actual_duration_delta_candidates']:
        for name,(s,l) in {'sym':(d-dlt/2,d+dlt/2),'sym2':(d-dlt,d+dlt),'up':(d,d+dlt),'down':(d-dlt,d),'nom':(N-dlt,N+dlt),'sc':((N-dlt)*kappa,(N+dlt)*kappa)}.items():
            for first in((s,l),(l,s)):
                edges=np.concatenate([[0],np.cumsum([first[i%2] for i in range(total)])])
                if lo+edges[-1]>len(rec)+2:continue
                for st in range(lo,hi+1,4):
                    if st+edges[-1]>len(rec)+2:break
                    sc=0
                    for i in range(len(card['sync'])):
                        seg=rec[int(round(st+edges[i])):int(round(st+edges[i+1]))];t=np.arange(len(seg))/fs
                        fa,fb=book[card['sync'][i]]
                        sc+=sum(abs(np.exp(-2j*np.pi*f/kappa*t)@seg) for f in(fa,fb))/(np.linalg.norm(seg)*np.sqrt(len(seg))+1e-9)
                    cand.append((sc,st,edges,dlt,name))
    cand.sort(key=lambda c:-c[0])
    for sc,st,edges,dlt,name in cand[:600]:
        out=''
        for i in range(total):
            a_=int(round(st+edges[i]));b_=int(round(st+edges[i+1]));m=mags(rec[a_+6:b_-6]);a,b=sorted(np.argsort(m)[-2:])
            ch=inv.get((int(F[a]),int(F[b])))
            if ch is None:break
            out+=ch
            if i==5 and out!=card['sync']:break
        if len(out)==total:
            msg=out[6:-7];v=0
            for c in out[-7:]:v=v*32+al.index(c)
            if zlib.crc32(msg.encode())==v:
                print('tones',st,dlt,name)
                return msg+'|'+','.join('%d/%d'%book[c] for c in al)
    raise Exception('tones %s'%[(c[0],c[1],c[3],c[4]) for c in cand[:5]])
SOLVERS['Spectrum Card']=tones
def halfword(D,spec):
    o=D['observations.json']
    ops=sorted({i[0] for i in o['program']});assert len(ops)==7,ops
    def run(s,prog,m,inv=False):
        for op,a,b in (reversed(prog) if inv else prog):
            k=m[op]
            if k=='XOR':s[a]^=b
            elif k=='ADD':s[a]=(s[a]+(-b if inv else b))&65535
            elif k=='ROT':
                n=(-b if inv else b)%16;s[a]=((s[a]<<n)|(s[a]>>(16-n)))&65535
            elif k=='SWAP':s[a],s[b]=s[b],s[a]
            elif k=='MIX':s[a]=(s[a]+(-s[b] if inv else s[b]))&65535
            elif k=='MUL':s[a]=(s[a]*(pow(2*b+1,-1,65536) if inv else 2*b+1))&65535
            else:s[a]^=s[b]&0xfff0
        return s
    for p in itertools.permutations(['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']):
        m=dict(zip(ops,p))
        try:
            if all(run(list(a),pr,m)==b for a,pr,b in o['probes']):
                a=','.join(map(str,run(list(o['terminal']),o['program'],m,True)))
                if H(a)==o['answer_sha256']:return a
        except IndexError:pass
    raise Exception('halfword')
SOLVERS['Halfword Machine']=halfword
