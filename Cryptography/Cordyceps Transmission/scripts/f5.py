from lib import *
c=load(5);d=ob(c[0]);p=65537
L={pow(3,e,p):e for e in range(65536)}
es=[L[y] for _,y in d['calibration']]
a=bytes(pow(t,pow(es[j%8],-1,65536),p) for j,t in enumerate(d['target'])).decode()
s=ob(c[1]);pr=s['probes'];print(list(s))
m=[min((sum((x>>j&1)^k!=(y>>pb&1) for x,y in pr),j,k) for j in range(32) for k in (0,1)) for pb in range(32)]
assert len({j for _,j,k in m})==32
tk=[k for k in s if k not in('probes','answer_sha256')][0]
o=b''.join(struct.pack('<I',sum(((y>>pb&1)^k)<<j for pb,(_,j,k) in enumerate(m))) for y in s[tk])
print(a,o);nxt(5,a,o.rstrip(b'\0').decode())
