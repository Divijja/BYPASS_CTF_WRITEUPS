#include <cstdio>
#include <cmath>
#include <random>
#include <vector>
#include <cstdlib>
#include <algorithm>
int main(){int W,H,mx,M,F;if(scanf("%d %d %d %d %d",&W,&H,&mx,&M,&F)!=5)return 1;int N=W*H;
std::vector<int>R(H),C(W),rd(M);std::vector<std::vector<int>>A(M,std::vector<int>(N));
for(int&v:R)scanf("%d",&v);for(int&v:C)scanf("%d",&v);
for(int m=0;m<M;m++){for(int&v:A[m])scanf("%d",&v);scanf("%d",&rd[m]);}
std::mt19937 g(1);
for(int rs=0;rs<20000;rs++){std::vector<int>x(N,0),r=R,c=C;
 for(int tr=0;tr<10000;tr++){x.assign(N,0);r=R;c=C;for(int un=0;un<200;un++){std::vector<int>e;for(int k=0;k<N;k++)if(x[k]<mx&&r[k/W]>0&&c[k%W]>0)e.push_back(k);if(e.empty())break;int k=e[g()%e.size()];x[k]++;r[k/W]--;c[k%W]--;}bool z=1;for(int v:r)if(v)z=0;if(z)break;}
 bool ok=1;for(int v:r)if(v)ok=0;if(!ok){puts("init fail");return 1;}
 std::vector<int>d(M);for(int m=0;m<M;m++){d[m]=-rd[m];for(int k=0;k<N;k++)d[m]+=A[m][k]*x[k];}
 auto cost=[&](int v){return v==0?0.0:1.0+0.15*std::min(std::abs(v),6);};
 double E=0;for(int v:d)E+=cost(v);double T=1.5;
 std::vector<int>nd(M);
 for(int it=0;it<600000;it++){if(it%1000==0)T=std::max(0.12,T*0.995);
  int a=g()%H,b=g()%H,p=g()%W,q=g()%W;if(a==b||p==q)continue;
  int s=(g()&1)?1:-1;int k[4]={a*W+p,a*W+q,b*W+p,b*W+q},z[4]={s,-s,-s,s};
  bool v=1;for(int t=0;t<4;t++){int n=x[k[t]]+z[t];if(n<0||n>mx)v=0;}if(!v)continue;
  double e=0;for(int m=0;m<M;m++){nd[m]=d[m]+A[m][k[0]]*z[0]+A[m][k[1]]*z[1]+A[m][k[2]]*z[2]+A[m][k[3]]*z[3];e+=cost(nd[m]);}
  if(e<E||g()/4294967296.0<exp((E-e)/T)){E=e;d=nd;for(int t=0;t<4;t++)x[k[t]]+=z[t];
   int bad=0;for(int y:d)bad+=y!=0;if(bad<=F){for(int y:x)printf("%d",y);puts("");for(int m=0;m<M;m++)if(d[m])printf("%d ",m);puts("");return 0;}}
 }
}}
