import pickle,struct,zlib,collections,hashlib
U=pickle.load(open('u.pkl','rb'));R=collections.defaultdict(dict);badc=0
for t,sp,dp,b in U:
    if b[:4] not in(b'LDP3',b'LDA3') or len(b)<16:continue
    sq,pt,tot,ln=struct.unpack('>HHHH',b[4:12]);pl=b[12:12+ln];c=b[12+ln:16+ln]
    if len(c)<4 or zlib.crc32(b[:12+ln])!=int.from_bytes(c,'big'):badc+=1;continue
    R[(b[:4],sq)].setdefault(pt,set()).add((tot,pl))
print(badc,len(R))
A={}
for k,v in sorted(R.items()):
    tots={x[0] for s in v.values() for x in s};multi=[p for p,s in v.items() if len(s)>1]
    miss=[p for p in range(max(tots)) if p not in v] if len(tots)==1 else 'tots?'
    if multi or miss or len(tots)>1:print(k,tots,'multi',multi,'miss',miss)
    if len(tots)==1 and not miss and not multi:A[k]=b''.join(next(iter(v[p]))[1] for p in range(max(tots)))
print(sorted((k[0],k[1],len(v)) for k,v in A.items())[:60])
pickle.dump(A,open('a.pkl','wb'))
