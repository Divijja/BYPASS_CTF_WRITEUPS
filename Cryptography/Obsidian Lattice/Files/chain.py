from lib import *
import sys,os
sys.stdout.reconfigure(encoding="utf-8")
def load(n): return json.load(open(f'f{n}.json'))
def submit(n,answers):
    """store answers for folio n, decrypt folio n+1 and print it"""
    a='\n'.join(answers).encode(); open(f'a{n}','wb').write(a)
    g=dec(n+1,a); json.dump(g,open(f'f{n+1}.json','w')); show(n+1)
def show(n,lim=500):
    g=load(n)
    if 'cryptograms' not in g: print(str(g)[:3000]); return
    print('FOLIO',n,[k for k in g if k!='cryptograms'])
    for c in g['cryptograms']:
        print('=====',c['record']); print(c['specification'])
        for k in c:
            if k not in('record','specification','observations'): print('  extra',k,str(c[k])[:300])
        for o in c['observations']:
            v=o.get('json',o)
            if isinstance(v,dict):
                for k,x in v.items(): print(' ',o['name'],k,len(x) if hasattr(x,'__len__') else '',str(x)[:lim])
            else: print(o['name'],str(v)[:lim])
