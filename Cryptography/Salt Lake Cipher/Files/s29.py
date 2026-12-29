from h import *; from itertools import permutations
o=get(29)['observations'];p=o['p'];A,B=o['A'],o['B'];n=7
for s in permutations(range(n)):
    if any(B[i][i]!=A[s[i]][s[i]] for i in range(n)): continue
    w=[1]+[B[i][0]*pow(A[s[i]][s[0]],-1,p)%p if A[s[i]][s[0]] else 0 for i in range(1,n)]
    if all(w) and all(B[i][j]*w[j]%p==w[i]*A[s[i]][s[j]]%p for i in range(n) for j in range(n)):
        print(s,w);submit(29,[list(s),w]);break
