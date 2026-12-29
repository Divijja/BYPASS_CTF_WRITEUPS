import sys;sys.path.insert(0,'.')
from lib import *
P=load(43)
D=P[0][2];b=D['balances.json'];c=D['clearing.json'];m=D['merchant.json']
off={t:collections.Counter(x['raw']-x['trusted'] for x in c['clock_calibration'] if x['terminal']==t).most_common(1)[0][0] for t in {x['terminal'] for x in c['clock_calibration']}}
def dedup(L):
    d={}
    for x in L: assert d.setdefault(x['id'],x)==x
    return list(d.values())
pay=dedup(m['events']);cr=dedup(c['credits']);ref=dedup(m['refunds']);R=c['rates']
conv=lambda r,a:(2*R[r][0]*a+R[r][1])//(2*R[r][1])
gp=collections.defaultdict(list);gc=collections.defaultdict(list)
for x in pay: gp[x['terminal'],x['auth'],x['rate'],conv(x['rate'],x['minor'])].append(x)
for x in cr: gc[x['terminal'],x['auth'],x['rate'],x['settled_minor']].append(x)
match={}
for k,l in gp.items():
    l.sort(key=lambda x:x['time']);q=sorted(gc[k],key=lambda x:x['raw_time'])
    assert len(l)==len(q)
    for p,x in zip(l,q):
        assert x['raw_time']-off[k[0]]-p['time'] in(0,1);match[p['id']]=x
bal=dict(b['opening']);P_={x['id']:x for x in pay}
for p in pay:
    x=match[p['id']];bal[p['source']]-=p['minor'];bal[x['destination']]+=x['settled_minor']
for r in ref:
    p=P_[r['payment']];bal[p['source']]+=r['minor'];bal[match[p['id']]['destination']]-=conv(p['rate'],r['minor'])
diff={a:b['reported_close'][a]-bal[a] for a in bal if b['reported_close'][a]!=bal[a]};assert len(diff)==11,len(diff)
a1=','.join('%s:%d'%(a,diff[a]) for a in sorted(diff))
D=P[1][2];card=D['card.json'];recs=D['records.json'];std='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
mp={}
for e in card['examples']:
    s=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=');assert len(s)==len(e['encoded'])
    for x,y in zip(e['encoded'],s): assert mp.setdefault(x,y)==y
assert len(mp)==32
good={r['order']:r['content'] for r in recs if zlib.crc32(r['content'].encode())==r['crc32']}
t=''.join(mp[ch] for i in sorted(good) for ch in good[i]);t+='='*(-len(t)%8);z=base64.b32decode(t)
assert hashlib.sha256(z).hexdigest()==card['archive_sha256']
open('a43.txt','w').write(a1+'\n'+z[256:304].decode());print(a1)
