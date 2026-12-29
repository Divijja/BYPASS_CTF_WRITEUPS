import ast,hashlib
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def chirp(j):
    d=j['observations'][0]['json'];al=d['alphabet'];p=np.array(L(d['pilot']),float);x=np.array(L(d['recording']),float)
    N=len(p)//32;assert N*32==len(p),(len(p),len(x))
    n=np.arange(N)
    def sl(w):
        def res(s):
            ph=2*np.pi*(14*n+s*n*n/(2*N))/N;A=np.column_stack([np.cos(ph),np.sin(ph)]);c=np.linalg.lstsq(A,w,rcond=None)[0]
            return ((A@c-w)**2).sum()
        return min(range(-16,17),key=res)
    m={sl(w):a for w,a in zip(p.reshape(32,N),al)};assert len(m)==32
    out=''.join(m[sl(w)] for w in x.reshape(-1,N))
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256'],out
    return out
def latent(j):
    d=j['observations'][0]['json'];T=L(d['transition_cost']);E=L(d['emission_cost']);s=d['states'];K=len(T)
    term=int(d['terminal']);ob=L(d['observations']);F={term:(0,'')}
    # backward DP: F[j] = best cost/suffix after state j
    for o in reversed(ob[1:]):
        F2={}
        for i in range(K):
            F2[i]=min((T[i][k]+E[k][o]+c,s[k]+suf) for k,(c,suf) in F.items())
        F=F2
    st=int(d['start']);c,path=min((T[st][k]+E[k][ob[0]]+c,s[k]+suf) for k,(c,suf) in F.items())
    return f'{c}|{path}'
SOLVERS={'Chirp Alphabet':chirp,'Latent Channel':latent}
