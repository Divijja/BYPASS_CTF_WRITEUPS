from lib import *
x=load(13)['data'];M=int(x['modulus']);K=int(x['kernel'])
def pm(a,m):
    while a.bit_length()>=m.bit_length():a^=m<<(a.bit_length()-m.bit_length())
    return a
def mul(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1;b>>=1
    return pm(r,M)
def inv(a):
    r0,r1,s0,s1=M,a,0,1
    while r1!=1:
        sh=r0.bit_length()-r1.bit_length()
        if sh<0:r0,r1,s0,s1=r1,r0,s1,s0;continue
        r0^=r1<<sh;s0^=s1<<sh
    return pm(s1,M)
ki=inv(K);assert mul(K,ki)==1
submit(13,[mul(o,ki) for o in x['outputs']])
