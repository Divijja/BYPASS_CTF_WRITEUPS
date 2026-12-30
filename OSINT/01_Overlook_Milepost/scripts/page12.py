from lib import *
e=json.load(open('n12.txt'))['evidence'][0]['json'];n=e['vertices'];C=e['diagonal_cost']
d={(i,i+1):(0,()) for i in range(n-1)}
for L in range(2,n):
    for i in range(n-L):
        j=i+L;b=None
        for k in range(i+1,j):
            x,y=d[i,k],d[k,j]
            if b is None or x[0]+y[0]<=b[0]:
                z=(x[0]+y[0],tuple(sorted(x[1]+y[1])));b=z if b is None else min(b,z)
        if L<n-1:b=(b[0]+C[i][j],tuple(sorted(b[1]+((i,j),))))
        d[i,j]=b
c,s=d[0,n-1];assert len(s)==n-3
a=f'{c}|'+','.join(f'{i}-{j}' for i,j in s);print(a);t=unlock(13,a)
if t: open('a12','w').write(a);show(t,24000)
