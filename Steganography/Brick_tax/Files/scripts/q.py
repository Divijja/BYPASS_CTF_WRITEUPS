exec(open('m.py').read().split("Dist=np.array")[0])
import json
sols=json.load(open('../sols.json'))
good=[]
for i,g in enumerate(sols):
    data=b''.join(S[n][2][10:] for n in g); L=int.from_bytes(data[:2],'big'); t=data[2:2+L]
    try:
        j=json.loads(t.decode('utf-8')); good.append(i); print('sol',i,'valid JSON'); open(f'../receipt{i}.json','wb').write(t)
    except Exception as e: print(i,str(e)[:80], t[910:935])
if good:
    print(open(f'../receipt{good[0]}.json',encoding='utf-8').read())
    diffs=[[p for p in range(100) if sols[good[0]][p]!=sols[k][p]] for k in good]; print(good,diffs)
