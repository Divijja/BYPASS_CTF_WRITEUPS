import itertools,collections,hashlib
exec(open('nx.py').read())
e=json.load(open('n15.json',encoding='utf-8'))['evidence'][0]['json'];A=e['assembly']
for order in itertools.permutations(range(4)):
    mask=[collections.Counter(ph[i]^lg[order[i]] for lg,ph in A).most_common(1)[0][0] for i in range(4)]
    ok=sum(all(ph[i]^mask[i]==lg[order[i]] for i in range(4)) for lg,ph in A)
    if ok>=len(A)-7:break
print(order,mask,ok)
def un(ph):
    v=[0]*4
    for i in range(4):v[order[i]]=ph[i]^mask[i]
    return v
def run(s,o,a,b,c,inv=False):
    if o=='X':s[a]^=s[b]^s[c]
    elif o=='A':s[a]=(s[a]+(-1 if inv else 1)*(s[b]-s[c]))%256
    elif o=='R':
        k=s[b]&7
        if inv:k=(8-k)&7
        s[a]=((s[a]<<k)|(s[a]>>(8-k)))&255
    else:s[a],s[b]=s[b],s[a]
codes=sorted({lg[0] for lg,ph in A});print(codes)
for p in itertools.permutations('XARS'):
    M=dict(zip(codes,p));good=True
    for before,ins,after in e['traces']:
        s=list(before)
        for q in ins:
            o,a,b,c=un(q);run(s,M[o],a,b,c)
        if s!=after:good=False;break
    if not good:continue
    s=list(e['terminal'])
    for q in reversed(e['program']):
        o,a,b,c=un(q);run(s,M[o],a,b,c,True)
    ans=bytes(s).hex();print(M,ans,hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256']);submit(16,ans)
