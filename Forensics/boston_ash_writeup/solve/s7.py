import sys,json,hashlib;sys.path.append('.');import L,lib
P=L.load(7);F=P[0][1];j=json.loads(F['card.json']);c=F['capture.bin']
s,a,b=max((sum((a*x+b)&255==y for x,y in j['calibration']),a,b) for a in range(1,256,2) for b in range(256))
print(s,len(j['calibration']));ai=pow(a,-1,256);prev=int(j['initial_feedback']);o=bytearray()
for y in c:o.append((ai*(y-b)&255)^prev);prev=y
o=bytes(o);assert hashlib.sha256(o).hexdigest()==j['archive_sha256'];a0=o[256:304].decode()
j=json.loads(P[1][1]['observations.json']);pr=j['probes'];n=len(pr[0][0])
rows=[lib.ransac([x+[1,y[i]] for x,y in pr],n+1,257,5) for i in range(n)]
out=[]
for t in j['target']:
    out+=lib.solve_mod([r[:n]+[(t[i]-r[n])%257] for i,r in enumerate(rows)],n,257)
while out and out[-1]==0:out.pop()
m=bytes(out).decode();assert hashlib.sha256(m.encode()).hexdigest()==j['answer_sha256']
L.save(7,a0+'\n'+m)
