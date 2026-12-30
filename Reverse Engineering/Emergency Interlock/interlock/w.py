import json,base64,wave,io
import numpy as np
d=json.load(open('n19.json',encoding='utf-8'))
for e in d['evidence']:
    print(e['name'],list(e.keys()))
    if 'json' in e:print(e['json'])
    if 'base64' in e:
        b=base64.b64decode(e['base64']);open(e['name'],'wb').write(b)
        w=wave.open(io.BytesIO(b));sr=w.getframerate();x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float);print(sr,len(x)/sr,w.getnchannels())
        hop=40;env=np.array([np.abs(x[i:i+hop]).mean() for i in range(0,len(x),hop)])
        on=env>env.max()*0.08;segs=[];i=0
        while i<len(on):
            j=i
            while j<len(on) and on[j]==on[i]:j+=1
            segs.append((int(on[i]),round(i*hop/sr,3),round((j-i)*hop/sr,3)));i=j
        print(len(segs),segs[:30]);print(segs[60:80])
