from lib import *
import subprocess
e=json.load(open('n9.txt'))['evidence'][0]['json'];f=lambda m:' '.join(str(-1 if x is None else x) for r in m for x in r)
S=e['sites'];assert all(e['distance'][i][j]==abs(S[i][0]-S[j][0])+abs(S[i][1]-S[j][1]) for i in range(11) for j in range(11))
open('q.cpp','w').write('''#include<cstdio>
#include<initializer_list>
int D[11][11],P[11][11],I[11][11],s[11],b[11],best=1<<30,cnt;
void r(int k,int u,int c){if(c>best)return;if(k==11){if(c<best){best=c;cnt=0;}cnt++;for(int i=0;i<11;i++)b[i]=s[i];return;}
for(int j=0;j<11;j++)if(!(u>>j&1)&&P[k][j]>=0){int d=c+P[k][j];for(int i=0;i<k;i++)d+=I[i][k]*D[s[i]][j];s[k]=j;r(k+1,u|1<<j,d);}}
int main(){for(auto M:{D,P,I})for(int i=0;i<121;i++)scanf("%d",&M[i/11][i%11]);r(0,0,0);for(int i=0;i<11;i++)printf("%d%c",b[i],i<10?',':'|');printf("%d %d",best,cnt);}''')
subprocess.run('g++ -O3 q.cpp -o q',shell=True,check=True)
a,c=subprocess.run('./q',input=' '.join(f(e[k]) for k in('distance','placement','interaction')),text=True,capture_output=True).stdout.split();print(a,c)
t=unlock(10,a)
if t: open('a9','w').write(a);show(t,16000)
