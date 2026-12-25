#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>
#include <errno.h>
#include <stdio.h>
#ifndef V2
#define V2 0
#endif
static int num(const char*s,uint64_t*v){
 uint64_t n=0;if(*s<'1'||*s>'9')return 0;
 for(;*s;s++){unsigned d=(unsigned char)*s-'0';if(d>9||n>(UINT64_MAX-d)/10)return 0;n=n*10+d;}*v=n;return 1;
}
static void put64(unsigned char*p,uint64_t v){memcpy(p,&v,8);}
static void put32(unsigned char*p,uint32_t v){memcpy(p,&v,4);}
static uint32_t crc(const unsigned char*p){uint32_t c=~0u;for(size_t i=0;i<4092;i++){c^=p[i];for(int b=0;b<8;b++)c=(c>>1)^((c&1)?0x82f63b78u:0);}return ~c;}
int main(int argc,char **argv){
 if(argc<4||argv[1][0]!='/'||strlen(argv[1])>4000)return 1;
 const char *cmd=argv[3],*suffix=NULL;unsigned char r[4096]={0};size_t n=0;uint64_t gen,id;
 if(!strcmp(cmd,"put")||(V2&&!strcmp(cmd,"delete"))){
 int del=!strcmp(cmd,"delete");if(argc!=(del?6:7)||!num(argv[4],&gen)||gen>256||!num(argv[5],&id))return 1;
 size_t len=del?0:strlen(argv[6]);if(len>240)return 1;
 put64(r,gen);put32(r+8,1);memcpy(r+12,"PZT1",4);put64(r+16,id);put32(r+24,del?UINT32_MAX:(uint32_t)len);if(!del)memcpy(r+32,argv[6],len);put32(r+4092,crc(r));n=4096;suffix="/store-commit";
 }else if(!strcmp(cmd,"get")){
 if(argc!=6||!num(argv[5],&id))return 1;
 if(!strcmp(argv[4],"latest"))gen=UINT64_MAX;else if(!num(argv[4],&gen)||gen>256)return 1;
 put64(r,gen);put64(r+8,id);n=16;suffix="/store-get";
 }else if(!strcmp(cmd,"check")&&argc==4)suffix="/store-check";
 else if(!strcmp(cmd,"recover")&&argc==4)suffix="/store-recover";
 else return 1;
 char path[4096];int l=snprintf(path,sizeof path,"%s%s",argv[1],suffix);if(l<0||(size_t)l>=sizeof path)return 1;
 if(n){int fd=memfd_create("memname",0);if(fd<0)return 1;size_t off=0;while(off<n){ssize_t k=write(fd,r+off,n-off);if(k<0&&errno==EINTR)continue;if(k<=0)return 1;off+=(size_t)k;}if(lseek(fd,0,SEEK_SET)<0)return 1;if(fd!=0&&(dup2(fd,0)<0||close(fd)<0))return 1;}
 char *args[]={path,argv[2],NULL};char *env[]={NULL};execve(path,args,env);return 1;
}
