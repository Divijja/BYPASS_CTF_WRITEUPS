import sys,itertools;sys.path.append('.');import L
a=open(L.S+'/a1.txt').read();D=L.prevfor(1);tok=open(L.S+'/dispatch.bin').read()
ph,ids=a.split('|')
for name,v in {'ans':a,'lf':a+'\n','d+a':D+'\n'+a,'t+a':tok+'\n'+a,'two':ph+'\n'+ids,'d':D}.items():
    for seq in (2,):
        try:L.rec(seq,v);print('OK',name)
        except Exception as e:print(name,'no')
print(sorted(L.A), {s:{p:len(v) for p,v in d.items()} for s,d in list(L.A.items())[:4]})
h,F=L.load(1);print(h,list(F))
