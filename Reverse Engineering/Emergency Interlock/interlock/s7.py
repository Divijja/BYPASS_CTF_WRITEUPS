exec(open('nx.py').read())
j=json.load(open('n7.json'))['evidence'][0]['json'];W=j['width'];M=(1<<W)-1
rot=lambda x,k:((x<<(k%W))|(x>>((W-k)%W)))&M
def F(x,rule):
    l=rot(x,1);r=rot(x,-1);o=0
    for n in range(8):
        if rule>>n&1:o|=(l if n&4 else ~l)&(x if n&2 else ~x)&(r if n&1 else ~r)
    return o&M
sols=[]
for rule in range(256):
    c0=[]
    for c in j['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']):a,b=b,a^F(b,rule)
        c0.append((a,b,c['exported']))
    for off in range(W):
        if all([rot(a,off),rot(b,off)]==e for a,b,e in c0):sols.append((rule,off))
print(sols)
for rule,off in sols:
    for shown in (off,(W-off)%W):
        a,b=[rot(v,-off) for v in j['exported_terminal']]
        for _ in range(j['main_steps']):a,b=b^F(a,rule),a
        ans=f'{rule},{shown},{a},{b}'
        try:submit(8,ans);break
        except Exception as e:print('no',ans,e)
