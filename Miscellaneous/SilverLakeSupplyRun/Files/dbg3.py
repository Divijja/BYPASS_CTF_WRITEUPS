import json,hashlib,struct,zlib,base64,itertools
L=open('archive.txt',encoding='utf-8').read().split('\n')
P="-150,-13,26,-38,1,5,-402|12,40,44,76,84,96"
R="C00:J05>J09|C01:J08>J12|C02:J01>J06|C03:J04>J02|C04:J00>J03|C05:J13>J10|C06:J07>J11|10143"
Ps=[P,P.replace('|12','|'+'12'), P.split('|')[0]+'|'+P.split('|')[1], "-150,-13,26,-38,1,5,-402|13,41,45,77,85,97"]
def t(prev,seq=6):
    ct=base64.b85decode(L[seq].split('|',1)[1])
    ks=hashlib.shake_256(b'WS'+struct.pack('>I',seq)+prev.encode()).digest(len(ct))
    try: zlib.decompress(bytes(x^y for x,y in zip(ct,ks)));return True
    except Exception: return False
for a in Ps:
    for x,y in ((a,R),(R,a)):
        if t(x+"\n"+y): print("OK",repr(x),repr(y))
print([l.split('|')[0] for l in L[1:]])
