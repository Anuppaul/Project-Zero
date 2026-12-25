#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
#include <unistd.h>
#include <errno.h>
#ifndef V2
#define V2 0
#endif
int main(int argc,char **argv){
 (void)argv; if(argc!=1)return 1;
 uint64_t n=0,lf=0,nul=0,high=0,cr=0; unsigned char b[4096];
 for(;;){ssize_t k=read(0,b,sizeof b);if(k<0){if(errno==EINTR)continue;return 1;}if(!k)break;
 if(UINT64_MAX-n<(uint64_t)k)return 1;
 n+=(uint64_t)k;
 for(ssize_t i=0;i<k;i++){lf+=b[i]==10;nul+=b[i]==0;high+=b[i]>=128;if(V2)cr+=b[i]==13;}}
 if(printf("bytes=%" PRIu64 "\nlf=%" PRIu64 "\nnul=%" PRIu64 "\nhigh=%" PRIu64 "\n",n,lf,nul,high)<0)return 1;
 if(V2&&printf("cr=%" PRIu64 "\n",cr)<0)return 1;
 return fflush(stdout)==EOF;
}
