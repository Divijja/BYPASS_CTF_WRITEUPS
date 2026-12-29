from h import *
d=get(2);P=d['observations']['P'];Q=d['observations']['Q'];n=len(P[0]);out=[]
for s0 in range(n):
    S={0:s0};st=[0];ok=True
    while st and ok:
        x=st.pop()
        for p,q in zip(P,Q):
            y=p[x];v=q[S[x]]
            if y in S: ok&=S[y]==v
            else:S[y]=v;st.append(y)
    if ok and len(S)==n and len(set(S.values()))==n: out.append([S[i] for i in range(n)])
print(len(out))
submit(2,out[0])
