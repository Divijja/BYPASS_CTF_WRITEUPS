import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(21);e=A['observations'][0]['json'];V=defaultdict(list)
for a,b,h in e['replicates']:V[tuple(sorted((a,b)))].append(h)
D={k:Counter(v).most_common(1)[0] for k,v in V.items()};print(min(x[1] for x in D.values()))
D={k:v[0] for k,v in D.items()};par={l:l for l in e['leaves']}
def f(x):
    while par[x]!=x:x=par[x]
    return x
out=[];mem={l:{l} for l in e['leaves']}
for h in sorted(set(D.values())):
    pr=[k for k,v in D.items() if v==h];roots=set()
    for a,b in pr:
        ra,rb=f(a),f(b)
        if ra!=rb:par[rb]=ra;mem[ra]|=mem.pop(rb);roots.add(ra)
    assert len(roots)==1,(h,roots)
    out.append(f"{h}:"+','.join(sorted(mem[f(pr[0][0])])))
a1=';'.join(out);assert len(out)==len(e['leaves'])-1
e=B['observations'][0]['json'];G=defaultdict(dict)
for p in e['pages']:
    b=bytes.fromhex(p)
    if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'little'):continue
    fid,ix,cnt=struct.unpack('<IBB',b[:6]);G[fid].setdefault(ix,set()).add((cnt,b[6:-4]))
Fr=[]
for fid,v in G.items():
    cnts={c for s in v.values() for c,_ in s}
    for cnt in cnts:
        if not all(any(c==cnt for c,_ in v.get(i,())) for i in range(cnt)):continue
        for combo in itertools.product(*[[d for c,d in v[i] if c==cnt] for i in range(cnt)]):
            f_=b''.join(combo)
            if len(f_)!=38 or zlib.crc32(f_[:-4])!=int.from_bytes(f_[-4:],'little'):continue
            if hashlib.blake2s(f_[:22],digest_size=12).digest()!=f_[22:34]:continue
            Fr.append(f_)
print(len(Fr))
by=defaultdict(list)
for f_ in Fr:by[f_[2:14]].append(f_)
def chain(par,seq,acc):
    if par.hex()==e['terminal']:yield acc
    for f_ in by.get(par,[]):
        if struct.unpack('<H',f_[:2])[0]==seq:yield from chain(f_[22:34],seq+1,acc+f_[14:22])
for s0 in(0,1):
    for m in chain(bytes(12),s0,b''):
        if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a2=m.decode()
print(a1[:200],a2);fin(21,a1,a2)
