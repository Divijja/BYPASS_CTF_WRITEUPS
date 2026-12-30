import sys;sys.path.insert(0,'.')
from lib import *
import pickle,os
ans={}
def prev(i):  # key material for record i
    if i==1:return open('out/dispatch.bin','rb').read()
    return open(f'out/a{i-1}.txt','rb').read()
def rec(i):return open_rec(i,prev(i))
def save(i,l):
    open(f'out/a{i}.txt','wb').write('\n'.join(l).encode())
