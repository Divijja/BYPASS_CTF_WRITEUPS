from chain import *
B=rec(13)
j=B[0]['observations'][0]['json'];al=j['alphabet'];pairs=[]
for a,b in j['probes']:pairs+=[(a[i:i+7],b[i:i+7]) for i in range(0,len(a),7)]
def ext(perm,m,j_):
    if j_==7:yield perm,m;return
    for i in range(7):
        if i in perm:continue
        mm=dict(m);rv={v:k for k,v in mm.items()};ok=True
        for p,c in pairs:
            a,b=p[i],c[j_]
            if mm.get(a,b)!=b or rv.get(b,a)!=a:ok=False;break
            mm[a]=b;rv[b]=a
        if ok:yield from ext(perm+[i],mm,j_+1)
perm,m=next(ext([],{},0));rv={v:k for k,v in m.items()}
rest=set(al)-set(m);print(perm,len(m))
if len(rest)==1:rv[(set(al)-set(m.values())).pop()]=rest.pop()
ct=[v for k,v in j.items() if k not in('alphabet','probes')];print([k for k in j],str(ct)[:200])
s=j['target'];out=''
for q in range(0,len(s),7):
    b=[None]*7
    for jj in range(7):b[perm[jj]]=rv[s[q+jj]]
    out+=''.join(b)
a1=out;print(out)
if 'answer_sha256' in j:
    h=j['answer_sha256']
    for cand in (out,out.rstrip('A'),out.rstrip(al[0])):
        if hashlib.sha256(cand.encode()).hexdigest()==h:a1=cand;print('sha ok',len(cand));break
    else:
        for L in range(len(out),0,-1):
            if hashlib.sha256(out[:L].encode()).hexdigest()==h:a1=out[:L];print('sha ok prefix',L);break
        else:print('SHA FAIL')
j=B[1]['observations'][0]['json'];al=j['alphabet'];L=j['original_length']
def ed(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]
        for k,y in enumerate(b,1):cur.append(min(prev[k]+1,cur[-1]+1,prev[k-1]+(x!=y)))
        prev=cur
    return prev[-1]
res={}
for r in j['records']:
    found=set()
    for cp in r['copies']:
        bases=[cp[:i]+cp[i+1:] for i in range(len(cp))] if len(cp)==L+1 else [cp[:i]+ch+cp[i:] for i in range(len(cp)+1) for ch in al]
        for b in bases:
            for i in range(L):
                for ch in al:
                    s=b[:i]+ch+b[i+1:]
                    if zlib.crc32(s.encode())==r['crc32'] and all(ed(s,c)<=2 for c in r['copies']):found.add(s)
        if found:break
    assert len(found)==1,(r['index'],found);res[r['index']]=found.pop()
a2=''.join(res[i] for i in sorted(res));print(sorted(res),a2)
save(13,[a1,a2]);show(rec(14),700)
