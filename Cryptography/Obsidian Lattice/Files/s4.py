from chain import *; from util import *
import struct,zlib,collections
A,B=load(4)['cryptograms']
o=obs(A)['sensor.json'];u=o['impulses'];R=[(r['tick'],r['sensor']) for r in o['readings']]
n=len(u)
def rng(b): return range(b[0],b[1]+1)
found=[]
for d in rng(o['divisors']):
    for x0 in rng(o['initial_x_bounds']):
        for v0 in rng(o['initial_v_bounds']):
            x,v=x0,v0
            for imp in u:
                v+=imp-x//d; x+=v
            if x==o['final_position'] and o['final_velocity_bounds'][0]<=v<=o['final_velocity_bounds'][1]:
                xs=[x0];x,w=x0,v0
                for imp in u: w+=imp-x//d;x+=w;xs.append(x)
                for k in rng(o['clock_shifts']):
                    for g in o['gain_options']:
                        C=collections.Counter(s-g*xs[t+k+1] for t,s in R if 0<=t+k<n)
                        b,c=C.most_common(1)[0]
                        if c==len(R)-o['corrupt_count'] and o['bias_bounds'][0]<=b<=o['bias_bounds'][1]:
                            bad=sorted(t for t,s in R if not(0<=t+k<n and g*xs[t+k+1]+b==s))
                            found.append(f"{x0},{v0},{d},{v},{k},{g},{b}|"+','.join(map(str,bad)))
print(found); a1=found[0]
ob=obs(B);card=ob['rack-card.json'];p=card['field']
G=collections.defaultdict(list)
for k,v in ob.items():
    if k.startswith('shards/'):
        b=base64.b64decode(v); G[b[:10]].append((b[10],struct.unpack('>20H',b[11:51]),k[7:-4]))
chunks={};badids=[]
for tag,L in G.items():
    res=[bw([(x,vals[c]) for x,vals,_ in L],7,2,p) for c in range(20)]
    by=bytes(res[c][0][r] for r in range(8) for c in range(20))
    idx,l=by[0],by[1];assert zlib.crc32(by[:2+l])==int.from_bytes(by[2+l:6+l],'big')
    chunks[idx]=by[2:2+l].decode()
    badids+= [L[i][2] for i in set(j for r in res for j in r[1])]
    print(tag,len(L),len(set(j for r in res for j in r[1])))
a2=''.join(chunks[i] for i in range(len(chunks)))+'|'+','.join(sorted(badids))
print(a2)
submit(4,[a1,a2])
