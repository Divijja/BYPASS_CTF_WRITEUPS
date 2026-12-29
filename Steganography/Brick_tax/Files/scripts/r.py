exec(open('m.py').read().split("Dist=np.array")[0])
import json,hashlib
sols=json.load(open('../sols.json'))
want='840feb2a6af94f47c2e1bcda6377076ee481ea5faf593ebea76935498427f587'
for i,g in enumerate(sols):
    ser=[int.from_bytes(S[n][2][:2],'big') for n in g]
    h=hashlib.sha256(json.dumps(ser,separators=(',',':')).encode()).hexdigest()
    print(i,h==want,len(set(ser)),ser[:6])
    if h==want:
        data=b''.join(S[n][2][10:] for n in g); L=int.from_bytes(data[:2],'big')
        open('../receipt.json','wb').write(data[2:2+L])
        json.dump({'serial':ser,'costs':[[int.from_bytes(S[n][2][2+2*k:4+2*k],'big') for k in range(4)] for n in g],
            'edges':[[int(S[n][1][e].argmin()) for e in range(4)] for n in g],
            'ties':[[int((S[n][1][e]==S[n][1][e].min()).sum()) for e in range(4)] for n in g]},open('../wall.json','w'))
        print(data[2:700])
