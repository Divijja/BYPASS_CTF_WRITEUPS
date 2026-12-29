import numpy as np
def load():
    d=open('Dead_Air_Hymn.wav','rb').read()
    i=12;ch={}
    while i+8<=len(d):
        n=int.from_bytes(d[i+4:i+8],'little');ch[d[i:i+4]]=d[i+8:i+8+n];i+=8+n+(n&1)
    return np.frombuffer(ch[b'data'],'<i2').astype(float),ch
