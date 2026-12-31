// refpack, greedy with lazy step; output for sizes < 16 MB
#include <stdlib.h>
#include <string.h>
#define HB 16
static unsigned h3(const unsigned char*p){return ((p[0]<<16|p[1]<<8|p[2])*2654435761u)>>(32-HB);}
int rp_pack(const unsigned char*s,int n,unsigned char*o){
  int*head=malloc(sizeof(int)<<HB),*prev=malloc(sizeof(int)*(n+1)); memset(head,-1,sizeof(int)<<HB);
  unsigned char*b=o; *o++=0x10;*o++=0xfb;*o++=n>>16;*o++=n>>8;*o++=n; int i=0,lit=0;
  #define INS(k) if((k)+3<=n){unsigned h=h3(s+(k));prev[k]=head[h];head[h]=(k);}
  while(i<n){ int bl=0,bd=0,bg=0;
    if(i+3<=n){ int c=head[h3(s+i)],t=64; while(c>=0&&t--&&i-c<=131072){ int m=n-i<1028?n-i:1028,l=0; while(l<m&&s[c+l]==s[i+l])l++; int d=i-c,cost=d<=1024&&l<=10?2:d<=16384&&l<=67?3:4; int ml=cost==2?3:cost==3?4:5; if(l>=ml&&l-cost>bg){bg=l-cost;bl=l;bd=d;} c=prev[c]; } }
    if(!bl){INS(i);i++;lit++;continue;}
    while(lit>3){int p=lit>112?112:lit&~3;*o++=0xe0|((p>>2)-1);memcpy(o,s+i-lit,p);o+=p;lit-=p;}
    int d=bd-1,p=lit;
    if(bd<=1024&&bl<=10){*o++=((d>>8)<<5)|((bl-3)<<2)|p;*o++=d;}
    else if(bd<=16384&&bl<=67){*o++=0x80|(bl-4);*o++=(p<<6)|(d>>8);*o++=d;}
    else{*o++=0xc0|((d>>16)<<4)|(((bl-5)>>8)<<2)|p;*o++=d>>8;*o++=d;*o++=bl-5;}
    memcpy(o,s+i-lit,p);o+=p;lit=0; for(int k=0;k<bl;k++)INS(i+k); i+=bl; }
  while(lit>3){int p=lit>112?112:lit&~3;*o++=0xe0|((p>>2)-1);memcpy(o,s+i-lit,p);o+=p;lit-=p;}
  *o++=0xfc|lit;memcpy(o,s+i-lit,lit);o+=lit; free(head);free(prev);return o-b;}
