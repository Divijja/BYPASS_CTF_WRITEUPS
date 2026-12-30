import itertools,base64,collections
exec(open('nx.py').read())
ev={e['name']:e for e in json.load(open('n8.json'))['evidence']}
FX=ev['assembler-fixtures.json']['json'];CT=ev['compound-traces.json']['json']
prog=base64.b64decode(ev['program.bin']['base64']);term=bytes.fromhex(ev['terminal.json']['json']['exported']);n=CT['registers']
packs=[]
for order in itertools.permutations(range(3)):
    cnt=[collections.Counter(bytes.fromhex(f['packed'])[i]^f['logical'][order[i]] for f in FX['fixtures']) for i in range(3)]
    mask=[c.most_common(1)[0][0] for c in cnt]
    ok=sum(all(bytes.fromhex(f['packed'])[i]^mask[i]==f['logical'][order[i]] for i in range(3)) for f in FX['fixtures'])
    if ok>=len(FX['fixtures'])-FX['faults']:packs.append((order,mask,ok))
print(packs)
order,mask,_=packs[0]
def unpack(b):
    r=[]
    for k in range(0,len(b),3):
        v=[0]*3
        for i in range(3):v[order[i]]=b[k+i]^mask[i]
        r.append(v)
    return r
T=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in CT['traces']]
codes=sorted({i[0] for t in T for i in t[1]});print(codes)
NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def run(s,o,a,b):
    if o=='XOR':s[a]^=b
    elif o=='ADD':s[a]=(s[a]+b)%256
    elif o=='ROL':s[a]=((s[a]<<(b%8))|(s[a]>>(8-b%8)))&255
    elif o=='SWAP':s[a],s[b]=s[b],s[a]
    elif o=='MIX':s[a]=(s[a]+s[b])%256
    elif o=='MUL':s[a]=s[a]*(b|1)%256
    else:s[a]^=s[b]
for p in itertools.permutations(NAMES):
    M=dict(zip(codes,p))
    if any(M[c] in('SWAP','MIX','XORMIX') and (b>=n or a==b) for t in T for c,a,b in t[1]):continue
    cand=[set(range(n)) for _ in range(n)]
    for before,ins,out in T:
        s=list(before)
        for c,a,b in ins:run(s,M[c],a,b)
        for i in range(n):cand[i]={j for j in cand[i] if s[j]==out[i]}
        if not all(cand):break
    else:
        for perm in itertools.product(*cand):
            if len(set(perm))!=n:continue
            s=[0]*n
            for i,v in enumerate(term):s[perm[i]]=v
            for c,a,b in reversed(unpack(prog)):
                o=M[c]
                if o=='ADD':run(s,o,a,-b)
                elif o=='ROL':run(s,o,a,(-b)%8)
                elif o=='MUL':s[a]=s[a]*pow(b|1,-1,256)%256
                elif o=='MIX':s[a]=(s[a]-s[b])%256
                else:run(s,o,a,b)
            j=lambda x:','.join(map(str,x))
            ans=f'{bytes(s).hex()}|{j(order)}|{j(mask)}|{j(perm)}|'+j(f'{c}:{M[c]}' for c in codes)
            print(ans);submit(9,ans)
