import sys,json
exec(open('notes.py').read())
def submit(n,ans):
    open(f'a{n-1}.txt','w').write(ans)
    t=dec(n,ans);open(f'n{n}.json','w').write(t);print(t[:6000]);print('LEN',len(t))
