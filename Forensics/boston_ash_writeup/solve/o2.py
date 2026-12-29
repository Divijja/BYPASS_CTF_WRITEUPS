import sys,json;sys.path.append('.');import L
for k,(h,F) in enumerate(L.load(int(sys.argv[1]))):
    if k<int(sys.argv[2]):continue
    print('=== part',k,h.pop('record',None));print(h.pop('specification',None));print('extra',str(h)[:600]);print(len(F),'files')
    for n,b in list(F.items())[:4]:
        try:
            j=json.loads(b);print(n,len(b),{k:str(v)[:150] for k,v in j.items()} if isinstance(j,dict) else str(j)[:400])
        except Exception:print(n,len(b),b[:80])
