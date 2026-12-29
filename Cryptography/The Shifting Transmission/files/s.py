# plate: 5 rows; second value = notch corner as displayed
P={'G9':("Z..W. .E... G...C ..... .B...",'BL'),'M1':("..B.. .R... C.... I...H .....",None),
'W2':("..... ....N ..... ....L ..XVK",None),'Q3':("...O. ...T. .X.V. .P... L....",'BL'),
'H5':("..B.. ...A. C..G. .T..M ...Z.",None),'K6':("...N. ..... ...C. .E... ..ZF.",None),
'F2':(".Z... ..... ...QP ...D. ...B.",'BL'),'B7':("..... M..I. ..... S.... ..B.V",None),
'C3':("O.... .E... Z.... ...V. ...YN",None),'D8':("....Z ....U .V... S.... ....F",'TL')}
def rot(g): return [''.join(r) for r in zip(*g[::-1])]  # clockwise
turns={'TL':0,'BL':1,'BR':2,'TR':3}
O={}
for n,(s,m) in P.items():
    g=s.split(); R=[g]
    for i in range(3): R.append(rot(R[-1]))
    O[n]=[(k,R[k]) for k in (range(4) if m is None else [turns[m]])]
perm=list(range(5));states=[perm[:]]
for i in [0,1,2,3,0,1,2]:
    perm[i],perm[i+1]=perm[i+1],perm[i];states.append(perm[:])
# states[s][row] = master row shown at that row
sols=[]
def go(s,used,pos,inv,ch):
    if s==8: sols.append((ch,dict(pos)));return
    for n in P:
        if n in used: continue
        for k,g in O[n]:
            p=dict(pos);q=dict(inv);ok=True
            for r in range(5):
                for c in range(5):
                    l=g[r][c]
                    if l=='.':continue
                    m=(states[s][r],c)
                    if p.setdefault(l,m)!=m or q.setdefault(m,l)!=l: ok=False
            if ok: go(s+1,used|{n},p,q,ch+[(n,k)])
go(0,set(),{},{},[])
ct="QYUOY XOFOF ROXOG FXPSK NFYFO IFWCN KEUFU OVAKN".replace(' ','')
print(len(sols))
seen=set()
for ch,pos in sols:
    inv={v:k for k,v in pos.items()}
    out=''
    for i,l in enumerate(ct):
        st=states[(i//5)%8]
        if l not in pos: out+='?';continue
        mr,c=pos[l];r=st.index(mr)
        out+=inv.get((st[(r-1)%5],(c-1)%5),'?')
    words=[];j=0
    for w in [5,8,5,8,7,3,4]: words.append(out[j:j+w]);j+=w
    res='_'.join(words).lower()
    grid=[''.join(inv.get((r,c),'?') for c in range(5)) for r in range(5)]
    if (res,str(grid)) not in seen:
        seen.add((res,str(grid)));print(ch,grid,res)
