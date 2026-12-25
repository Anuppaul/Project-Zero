/* External C comparison: exact same bounded native wire, no execution. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
#include <sys/stat.h>
#define LIMIT 1048576u
#define WIRE (3u*LIMIT)
static unsigned char input[WIRE+1],output[LIMIT];
static size_t pos,end,used,size;
static void fail(int rc){_exit(rc);}
static void need(int b){if(!b)fail(2);}
static unsigned num(void){
 need(pos<end&&input[pos]>='1'&&input[pos]<='9');
 unsigned n=0;while(pos<end&&input[pos]>='0'&&input[pos]<='9'){n=n*10+input[pos++]-'0';need(n<=LIMIT);}return n;
}
static unsigned nib(void){need(pos<end);unsigned x=input[pos++];if(x>='0'&&x<='9')return x-'0';need(x>='a'&&x<='f');return x-'a'+10;}
static void lf(void){need(pos<end&&input[pos++]=='\n');}
static uint64_t u64(const unsigned char *p){uint64_t n;memcpy(&n,p,8);return n;}
static uint32_t u32(const unsigned char *p){uint32_t n;memcpy(&n,p,4);return n;}
static uint16_t u16(const unsigned char *p){uint16_t n;memcpy(&n,p,2);return n;}
static void inspect(void){
 need(!memcmp(output,"\177ELF\2\1\1",7)&&u16(output+16)==2&&u16(output+18)==62&&u32(output+20)==1&&u16(output+52)==64&&u16(output+54)==56);
 uint64_t ph=u64(output+32),entry=u64(output+24);unsigned n=u16(output+56);need(ph>=64&&ph<=size&&n&&n<=128&&56u*n<=size-ph);
 int mapped=0;for(unsigned i=0;i<n;i++){
  const unsigned char *p=output+ph+56*i;if(u32(p)!=1)continue;
  uint64_t off=u64(p+8),va=u64(p+16),fs=u64(p+32),ms=u64(p+40),a=u64(p+48);
  need(fs<=ms&&off<=size&&fs<=size-off&&(ms<=UINT64_MAX-va||va+ms==0));
  need(a<=1||(!(a&(a-1))&&!((va-off)&(a-1))));
  mapped|=(u32(p+4)&1)&&entry>=va&&entry-va<fs;
 }need(mapped);
}
int main(int argc,char **argv){
 if(argc!=2)return 1;
 sigset_t ss;sigemptyset(&ss);sigaddset(&ss,SIGXFSZ);if(sigprocmask(SIG_BLOCK,&ss,0))return 3;
 for(;;){if(end==sizeof input)return 2;ssize_t k=read(0,input+end,sizeof input-end);if(k<0&&errno==EINTR)continue;if(k<0)return 3;if(!k)break;end+=(size_t)k;}
 static const char prefix[]="PZ-BGF/1 linux-x86_64-elf\n";need(end>=sizeof prefix-1&&!memcmp(input,prefix,sizeof prefix-1));pos=sizeof prefix-1;size=num();need(size>=64);lf();
 unsigned count=0;
 while(pos<end){need(++count<=8192);unsigned op=input[pos++];
  if(op=='h'){need(pos<end&&input[pos]!='\n');while(pos<end&&input[pos]!='\n'){unsigned a=nib(),b=nib();need(used<size);output[used++]=(unsigned char)(a*16+b);}}
  else if(op=='z'){unsigned n=num();need(n<=size-used);memset(output+used,0,n);used+=n;}
  else if(op=='c'){unsigned d=num();need(d<=used&&pos<end&&input[pos++]==',');unsigned n=num();need(n<=size-used);while(n--){output[used]=output[used-d];used++;}}
  else return 2;
  lf();
 }need(count&&used==size);inspect();
 int f=open(argv[1],O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);if(f<0)return 3;
 int good=fchmod(f,0600)==0;size_t written=0;while(good&&written<size){ssize_t n=write(f,output+written,size-written);if(n<0&&errno==EINTR)continue;if(n<=0){good=0;break;}written+=(size_t)n;}
 if(close(f))good=0;
 if(!good)return unlink(argv[1])?4:3;
 return 0;
}
