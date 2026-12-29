from chain import *; from util import *
import collections
A=load(27)['cryptograms'][0];v=obs(A)['parallel-corpus.json']
def parse(u):
    out={}
    for w in u.split():
        end=w[-2:]
        if end in('um','ak','es'): out['V']=(w[:-2],{'um':'present','ak':'past','es':'future'}[end])
        else:
            assert w[:2] in('qu','za') and end in('il','or'),w
            out['S' if w[:2]=='qu' else 'O']=(w[2:],'one' if end=='il' else 'many')
    assert len(out)==3,u
    return out
N=collections.defaultdict(collections.Counter);V=collections.defaultdict(collections.Counter)
for e in v['examples']:
    p=parse(e['utterance']);s,sn,vb,ob,on,t=e['gloss']
    assert (p['S'][1],p['O'][1],p['V'][1])==(sn,on,t)
    for k,g in (('S',s),('O',ob)):
        if g!='?': N[p[k][0]][g]+=1
    if vb!='?': V[p['V'][0]][vb]+=1
print([k for k,c in list(N.items())+list(V.items()) if len(c)>1])
print(sorted((max(c),k) for k,c in N.items()))
out=[]
for q in v['queries']:
    p=parse(q)
    for k in 'SO':
        if p[k][0] not in N: print('missing',k,p[k],q)
    if all(p[k][0] in N for k in 'SO') and p['V'][0] in V:
        out.append('-'.join([max(N[p['S'][0]]),p['S'][1],max(V[p['V'][0]]),max(N[p['O'][0]]),p['O'][1],p['V'][1]]).lower())
    else: print('unknown',q,p)
print(len(out))
if len(out)==32:
    a1='|'.join(out);print(a1[:200])
    submit(27,[a1,open('a27b').read()])
