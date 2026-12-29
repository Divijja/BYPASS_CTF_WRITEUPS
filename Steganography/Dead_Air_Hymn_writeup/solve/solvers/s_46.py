import ast,random,zlib,collections
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def network(j):
    d=j['observations'][0]['json'];nodes=L(d['nodes']);n=len(nodes);lab=L(d['label_calibration']);tests=L(d['probe_tests']);F=int(d['max_corrupt_per_channel'])
    perm=[]
    for k in range(n):
        c=max((sum(e[k]==cn[i] for cn,e in lab),i) for i in range(n));perm.append(c[1])
    assert len(set(perm))==n,perm
    P=2**31-1;rng=random.Random(1);adj={}
    for k in range(n):
        v=perm[k];others=[i for i in range(n) if i!=v]
        for it in range(20000):
            q=rng.sample(tests,n-1)
            s=solve_mod([[t['probe'][i] for i in others] for t in q],[t['measured'][k] for t in q],P)
            if s and all(x in(0,1) for x in s):
                nb={others[i] for i,x in enumerate(s) if x}
                if sum(sum(t['probe'][i] for i in nb)!=t['measured'][k] for t in tests)<=F: break
        else: raise Exception('fail')
        adj[v]=nb
    assert all(a in adj[b] for a in adj for b in adj[a])
    E=sorted(f"{nodes[a]}>{nodes[b]}" for a in adj for b in adj[a] if a<b)
    return ','.join(E)+'|'+','.join(map(str,perm))
def sheared(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['capture.json'];k=o['codebook-calibration.json']
    def enc(v):
        d=[v>>i&1 for i in (3,2,1,0)];w=[0,0,d[0],0,d[1],d[2],d[3]]
        for p in (1,2,4): w[p-1]=sum(w[q-1] for q in range(1,8) if q&p)&1
        return w
    tr=L(k['training']);perm=[];pol=[]
    for o_ in range(7):
        s,i,p=max((sum(enc(v)[i]^p==ob[o_] for v,ob in tr),i,p) for i in range(7) for p in (0,1));perm.append(i);pol.append(p)
    assert len(set(perm))==7
    tags={t['tag']:t['actual_plane'] for t in L(k['plane_tags'])};planes=L(c['planes']);N=int(c['word_count']);bits=c['bits'];pl={}
    for q,t in enumerate(planes): pl[tags[t]]=bits[q*N:(q+1)*N]
    nib=[]
    for w in range(N):
        cw=[0]*7
        for o_ in range(7): cw[perm[o_]]=int(pl[o_][w])^pol[o_]
        syn=0
        for p,v in enumerate(cw,1):
            if v: syn^=p
        if syn: cw[syn-1]^=1
        nib.append(cw[2]*8+cw[4]*4+cw[5]*2+cw[6])
    by=bytes(a*16+b for a,b in zip(nib[::2],nib[1::2]))
    assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
    return f"{by[:-4].decode()}|{','.join(map(str,perm))}|{''.join(map(str,pol))}"
SOLVERS={'Network Projection':network,'Sheared Codebook':sheared}
