#include <bits/stdc++.h>
using namespace std;
int n;long long S_[32][32],D[32][32],F[32][32],I[32][32];long long best=LLONG_MAX;int nb=0;int a[32],ba[32];
void go(int i,int used,long long c){ if(c>best)return; if(i==n){ if(c<best){best=c;nb=1;memcpy(ba,a,sizeof a);} else nb++; return;}
 for(int s=0;s<n;s++){if(used>>s&1||F[i][s]<0)continue;long long d=c+F[i][s];for(int j=0;j<i;j++)d+=I[i][j]*D[s][a[j]];a[i]=s;go(i+1,used|1<<s,d);}}
int main(){cin>>n;for(int i=0;i<n;i++)for(int j=0;j<n;j++)cin>>D[i][j];for(int i=0;i<n;i++)for(int j=0;j<n;j++)cin>>F[i][j];for(int i=0;i<n;i++)for(int j=0;j<n;j++)cin>>I[i][j];
 go(0,0,0);for(int i=0;i<n;i++)printf("%d%s",ba[i],i+1<n?",":"");printf("|%lld %d\n",best,nb);}
