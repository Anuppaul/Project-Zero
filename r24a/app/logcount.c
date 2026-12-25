/* Conventional comparator for frozen v1/v2 app brief. */
#include <stdint.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#ifndef V2
#define V2 0
#endif
static uint64_t counts[5];
static int line(const unsigned char *b,unsigned n){
 unsigned k=4;if(n>=5&&!memcmp(b,"INFO ",5))k=0;else if(n>=5&&!memcmp(b,"WARN ",5))k=1;else if(n>=6&&!memcmp(b,"ERROR ",6))k=2;else if(V2&&n>=6&&!memcmp(b,"DEBUG ",6))k=3;
 if(counts[k]==UINT64_MAX)return -1;
 counts[k]++;return 0;
}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 unsigned char buf[4096],prefix[6];unsigned len=0;
 for(;;){ssize_t n=read(0,buf,sizeof buf);if(n<0&&errno==EINTR)continue;if(n<0)return 1;if(!n)break;
  for(ssize_t i=0;i<n;i++){if(buf[i]=='\n'){if(line(prefix,len))return 1;len=0;}else if(len<sizeof prefix)prefix[len++]=buf[i];}}
 if(len&&line(prefix,len))return 1;
 char out[160];int n;if(V2)n=snprintf(out,sizeof out,"info=%llu\nwarn=%llu\nerror=%llu\ndebug=%llu\nother=%llu\n",(unsigned long long)counts[0],(unsigned long long)counts[1],(unsigned long long)counts[2],(unsigned long long)counts[3],(unsigned long long)counts[4]);
 else n=snprintf(out,sizeof out,"info=%llu\nwarn=%llu\nerror=%llu\nother=%llu\n",(unsigned long long)counts[0],(unsigned long long)counts[1],(unsigned long long)counts[2],(unsigned long long)counts[4]);
 if(n<0||n>=(int)sizeof out)return 1;
 size_t done=0;while(done<(size_t)n){ssize_t k=write(1,out+done,(size_t)n-done);if(k<0&&errno==EINTR)continue;if(k<=0)return 1;done+=(size_t)k;}return 0;
}
