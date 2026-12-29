import sys;sys.path.insert(0,'.')
from lib import *
d=load(36)[1][2]['parallel-corpus.json']
def parse(w):
    if w[:2] in('qu','za') and w[-2:] in('il','or'): return ('subj' if w[:2]=='qu' else 'obj',w[2:-2],'one' if w[-2:]=='il' else 'many')
    t={'ak':'past','um':'present','es':'future'}.get(w[-2:])
    return ('verb',w[:-2],t)
V=collections.defaultdict(collections.Counter);bad=0
for e in d['examples']:
    g=e['gloss'];slot={'subj':(g[0],g[1]),'obj':(g[3],g[4]),'verb':(g[2],g[5])}
    seen=[]
    for w in e['utterance'].split():
        r,s,f=parse(w);seen.append(r);lex,feat=slot[r]
        if f!=feat: bad+=1
        if lex!='?': V[('V',s) if r=='verb' else ('N',s,f)][lex]+=1
    if sorted(seen)!=['obj','subj','verb']: bad+=1
print('bad',bad,'ambig',{k:dict(v) for k,v in V.items() if len(v)>1})
print(sorted((k,v.most_common(1)[0][0]) for k,v in V.items()))
out=[];miss=[]
for q in d['queries']:
    sl={}
    for w in q.split():
        r,s,f=parse(w);k=('V',s) if r=='verb' else ('N',s,f)
        if k not in V: miss.append((w,k));sl[r]=('?',f)
        else: sl[r]=(V[k].most_common(1)[0][0],f)
    out.append('-'.join((sl['subj'][0],sl['subj'][1],sl['verb'][0],sl['obj'][0],sl['obj'][1],sl['verb'][1])))
print('miss',miss)
open('a36_2.txt','w').write('|'.join(out))
