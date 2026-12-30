import itertools
exec(open('nx.py').read())
ev={e['name']:e['json'] for e in json.load(open('n4.json'))['evidence']}
T=ev['calibration.json']['compound_traces'];P=ev['program.json']
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
codes=sorted({i[0] for t in T for i in t['instructions']})
rol=lambda x,k:((x<<k)|(x>>(8-k)))&255
def run(s,o,a,b):
    if o=='XOR':s[a]^=b
    elif o=='ADD':s[a]=(s[a]+b)%256
    elif o=='ROL':s[a]=rol(s[a],b%8)
    elif o=='SWAP':s[a],s[b]=s[b],s[a]
    elif o=='MIX':s[a]=(s[a]+s[b])%256
    elif o=='MUL':s[a]=s[a]*(b|1)%256
    else:s[a]^=s[b]
sols=[]
for p in itertools.permutations(NAMES):
    M=dict(zip(codes,p))
    if any(M[c] in('SWAP','MIX','XORMIX') and (b>=20 or a==b) for t in T for c,a,b in t['instructions']):continue
    cand=[set(range(20)) for _ in range(20)]
    for t in T:
        s=list(bytes.fromhex(t['before']))
        for c,a,b in t['instructions']:run(s,M[c],a,b)
        out=bytes.fromhex(t['exported_after'])
        for i in range(20):cand[i]={j for j in cand[i] if s[j]==out[i]}
        if not all(cand):break
    else:
        for perm in itertools.product(*cand):
            if len(set(perm))==20: sols.append((M,perm))
print(codes,len(sols))
for M,perm in sols:
    s=[0]*20
    for i,v in enumerate(bytes.fromhex(P['exported_terminal'])):s[perm[i]]=v
    for c,a,b in reversed(P['instructions']):
        o=M[c]
        if o=='ADD':run(s,o,a,-b)
        elif o=='ROL':run(s,o,a,(-b)%8)
        elif o=='MUL':s[a]=s[a]*pow(b|1,-1,256)%256
        elif o=='MIX':s[a]=(s[a]-s[b])%256
        else:run(s,o,a,b)
    ans=bytes(s).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{c}:{M[c]}' for c in codes)
    print(ans,bytes(s))
    submit(5,ans)
