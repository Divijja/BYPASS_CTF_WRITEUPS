def choir(D,spec):
    card=D['receiver-card.json']
    def load(n):
        w=wave.open(io.BytesIO(base64.b64decode(D[n]['base64'])));a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float).reshape(-1,2);return a[:,0]-a[:,1],w.getframerate()
    pil,fs=load('pilot.wav');rec,_=load('receiver.wav')
    nz=np.nonzero(np.abs(pil)>0.02*np.abs(pil).max())[0]
    cuts=np.nonzero(np.diff(nz)>40)[0];starts=np.concatenate([[nz[0]],nz[cuts+1]]);ends=np.concatenate([nz[cuts],[nz[-1]]])
    lens=ends-starts+1;print('pilot bursts',list(zip(starts,lens)))
    assert len(lens)==2
    nom=card['nominal_pilot_samples'];kap=sum(lens)/sum(nom)
    for q in (round(kap*1000)/1000,round(kap*200)/200,kap): 
        d=[n*q for n in nom]
        al=card['alphabet'];lo=np.array(card['low_nominal_hz'])/q;hi=np.array(card['high_nominal_hz'])/q
        total=len(card['sync'])+card['payload_symbols']+7
        def sym(seg):
            t=np.arange(len(seg))/fs
            a=np.argmax(np.abs(np.exp(-2j*np.pi*np.outer(lo,t))@seg));b=np.argmax(np.abs(np.exp(-2j*np.pi*np.outer(hi,t))@seg))
            return al[a*8+b]
        for first in (0,1):
            edges=np.concatenate([[0],np.cumsum([d[(first+i)%2] for i in range(total)])])
            for st in range(card['start_interval'][0],card['start_interval'][1]+1,8):
                if st+edges[-1]>len(rec)+40:break
                out=''
                for i in range(total):
                    a_=int(round(st+edges[i]));b_=int(round(st+edges[i+1]));out+=sym(rec[a_+40:b_-40])
                    if i<6 and out[i]!=card['sync'][i]:break
                if len(out)==total:
                    msg=out[6:-7];v=0
                    for c in out[-7:]:v=v*32+al.index(c)
                    if zlib.crc32(msg.encode())==v:return msg
    raise Exception('choir')
SOLVERS['Phantom Choir: Detuned Pilot']=choir
def interaction(D,spec):
    o=D['samples.json'];p=1000003;B=o['bound'];n=o['features'];rows=o['rows'];res=[]
    for i,j in itertools.combinations(range(n),2):
        M=[[1]+r['features']+[r['features'][i]*r['features'][j],r['output']] for r in rows]
        M=[[v%p for v in r] for r in M];random.seed(12)
        for it in range(1500):
            s=solve_mod(random.sample(M,n+2),p,n+2)
            if s is None:continue
            c=[v if v<p//2 else v-p for v in s]
            if any(abs(v)>B for v in c) or not c[-1]:continue
            bad=[r['id'] for r in rows if c[0]+sum(a*b for a,b in zip(c[1:-1],r['features']))+c[-1]*r['features'][i]*r['features'][j]!=r['output']]
            if len(bad)==o['corrupt_rows']:
                res.append('%d,%d|'%(i,j)+','.join(map(str,c))+'|'+','.join(sorted(bad)));break
    assert len(res)==1,res;return res[0]
SOLVERS['Interaction Ghost']=interaction
